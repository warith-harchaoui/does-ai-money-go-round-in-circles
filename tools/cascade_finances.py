"""Yearly revenue, operating cash flow and cash of the sellers that file with the SEC, for the default cascade.

Run from the repository root: ``python tools/cascade_finances.py``. Reads the XBRL company facts saved in data/sec/
(https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json, fetched on 3, 9 and 10 December 2026) and writes
data/cascade/finances.csv, one row per filer.

Three figures, in billions of US dollars, from the last four filed quarters (the last fiscal year when fewer than
four quarters are filed, as for Nebius, which files a 20-F):

- ``revenue_bn``: total revenue over the period;
- ``ocf_bn``: net cash from operating activities over the period, so after the cash costs of running the business,
  the interest paid and the taxes, before capital spending; a quarter is the filed three-month amount when there is
  one, else the year-to-date amount minus the one of the quarter before (the cash-flow statement of a 10-Q is
  cumulative from the start of the fiscal year);
- ``cash_bn``: cash and cash equivalents at the last balance-sheet date (restricted cash left out);
- ``liquidity_bn``: the same plus short-term investments or current marketable securities on that date, when filed
  (the largest groups hold most of their cushion in them).

Author
------
Warith HARCHAOUI <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith HARCHAOUI"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import csv
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "sec"
OUT = ROOT / "data" / "cascade" / "finances.csv"
# node of the study -> (file in data/sec, CIK)
FILERS = {"nvidia": ("nvidia", 1045810), "amd": ("amd", 2488), "broadcom": ("broadcom", 1730168),
          "microsoft": ("microsoft", 789019), "amazon": ("amazon", 1018724), "google": ("alphabet", 1652044),
          "meta": ("meta", 1326801), "oracle": ("oracle", 1341439), "coreweave": ("coreweave", 1769628),
          "applied_digital": ("applied_digital", 1144879), "core_scientific": ("core_scientific", 1839341),
          "terawulf": ("terawulf", 1083301), "cipher": ("cipher", 1819989), "iren": ("iren", 1878848),
          "nebius": ("nebius", 1513845)}
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]
OCF = ["NetCashProvidedByUsedInOperatingActivities"]
CASH = ["CashAndCashEquivalentsAtCarryingValue"]
SHORT = ["CashCashEquivalentsAndShortTermInvestments"]
SECURITIES = ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
              "AvailableForSaleSecuritiesDebtSecurities"]
SINCE = "2024-06-01"


def day(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def facts(g: dict, keys: list[str]) -> dict:
    """Duration facts by (start, end), the last filed one winning; the first concept present wins over later ones."""
    out: dict = {}
    for k in keys:
        for x in g.get(k, {}).get("units", {}).get("USD", []):
            if "start" not in x or x["end"] < SINCE:
                continue
            key = (x["start"], x["end"])
            if key in out and out[key]["concept"] != k:
                continue
            if key not in out or x["filed"] > out[key]["filed"]:
                out[key] = dict(x, concept=k)
    return out


def quarterly(f: dict) -> dict:
    """Three-month amounts by end date: filed as such, or year-to-date minus the year-to-date before."""
    q = {}
    for (s, e), x in f.items():
        if 80 <= (day(e) - day(s)).days <= 100:
            q[e] = (x["val"], x)
    for (s, e), x in f.items():
        if e in q:
            continue
        prev = [k for k in f if k[0] == s and 80 <= (day(e) - day(k[1])).days <= 100]
        if prev:
            q[e] = (x["val"] - f[prev[0]]["val"], x)
    return q


def yearly(f: dict) -> tuple[float, dict, str]:
    """The sum of the last four quarters when they are consecutive, else the last fiscal year."""
    q = quarterly(f)
    ends = sorted(q)[-4:]
    if len(ends) == 4 and (day(ends[-1]) - day(ends[0])).days <= 290:
        return sum(q[e][0] for e in ends), q[ends[-1]][1], "last four quarters"
    years = [(k, x) for k, x in f.items() if 350 <= (day(k[1]) - day(k[0])).days <= 380]
    k, x = max(years, key=lambda kx: kx[0][1])
    return x["val"], x, "last fiscal year"


def total_revenue(g: dict) -> tuple[float, dict, str]:
    """Total revenue: of the revenue concepts, the one with the larger latest year."""
    best = None
    for k in REVENUE:
        f = facts(g, [k])
        if not f:
            continue
        v = yearly(f)
        if best is None or (v[1]["end"], v[0]) > (best[1]["end"], best[0]):
            best = v
    return best


def main() -> None:
    rows = []
    for node, (fname, cik) in FILERS.items():
        g = json.loads((RAW / f"{fname}.json").read_text())["facts"]["us-gaap"]
        rev, xr, span = total_revenue(g)
        ocf, xo, span_o = yearly(facts(g, OCF))
        cash = max((x for x in g[CASH[0]]["units"]["USD"] if "start" not in x), key=lambda x: (x["end"], x["filed"]))
        liq = cash["val"]
        for k in SHORT:
            xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] == cash["end"]]
            if xs:
                liq = max(liq, max(xs, key=lambda x: x["filed"])["val"])
        for k in SECURITIES:
            xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] == cash["end"]]
            if xs:
                liq = max(liq, cash["val"] + max(xs, key=lambda x: x["filed"])["val"])
                break
        accn = xo["accn"]
        rows.append({"company": node, "filer": fname, "period_end": xo["end"], "span": span_o,
                     "revenue_bn": round(rev / 1e9, 3), "ocf_bn": round(ocf / 1e9, 3),
                     "cash_bn": round(cash["val"] / 1e9, 3), "liquidity_bn": round(liq / 1e9, 3), "cash_date": cash["end"], "form": xo["form"],
                     "accession": accn,
                     "source_url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["company"], r["period_end"], r["span"], r["revenue_bn"], r["ocf_bn"], r["cash_bn"], r["liquidity_bn"])


if __name__ == "__main__":
    main()
