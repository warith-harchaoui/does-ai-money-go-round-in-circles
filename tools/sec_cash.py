"""Quarterly operating cash flow and capital spending of five cloud giants, read from their SEC filings.

Run from the repository root: ``python tools/sec_cash.py``. Reads the XBRL company facts saved in data/sec/
(https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json, fetched on 3 December 2026) and writes
data/hyperscaler_cash.csv, one row per company and fiscal quarter from 2024 on.

The cash-flow statement of a 10-Q is cumulative from the start of the fiscal year: a quarter is the filed
three-month amount when there is one, else the year-to-date amount minus the one of the quarter before. Capital
spending is the gross purchase of property and equipment as filed (Amazon nets nothing here; its own free cash
flow subtracts proceeds from sales and incentives, so it reads a few billion higher). Finance leases are left out.
``form`` and ``accession`` name the last filing that reports the quarter (a later 10-Q or 10-K repeats it as a
comparison); ``source_url`` is that filing's folder on EDGAR.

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
OUT = ROOT / "data" / "hyperscaler_cash.csv"
CIK = {"alphabet": 1652044, "amazon": 1018724, "microsoft": 789019, "meta": 1326801, "oracle": 1341439}
NODE = {"alphabet": "google"}           # the node of the study that stands for the filer
CONCEPTS = {"ocf": ["NetCashProvidedByUsedInOperatingActivities"],
            "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]}
SINCE = "2024-01-01"


def day(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def facts(g: dict, keys: list[str]) -> dict:
    """Duration facts by (start, end), the last filed one winning; the first concept present wins over later ones."""
    out: dict = {}
    for k in keys:
        for x in g.get(k, {}).get("units", {}).get("USD", []):
            if "start" not in x:
                continue
            key = (x["start"], x["end"])
            if key in out and out[key]["concept"] != k:
                continue
            if key not in out or x["filed"] > out[key]["filed"]:
                out[key] = dict(x, concept=k)
    return out


def quarterly(f: dict) -> dict:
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


def main() -> None:
    rows = []
    for co, cik in CIK.items():
        g = json.loads((RAW / f"{co}.json").read_text())["facts"]["us-gaap"]
        q = {m: quarterly(facts(g, keys)) for m, keys in CONCEPTS.items()}
        for end in sorted(set(q["ocf"]) & set(q["capex"])):
            if end < SINCE:
                continue
            (ocf, xo), (cap, xc) = q["ocf"][end], q["capex"][end]
            accn = xo["accn"]
            rows.append({"company": NODE.get(co, co), "filer": co, "period_end": end,
                         "ocf_bn": round(ocf / 1e9, 3), "capex_bn": round(cap / 1e9, 3),
                         "fcf_bn": round((ocf - cap) / 1e9, 3), "capex_concept": xc["concept"], "form": xo["form"],
                         "accession": accn,
                         "source_url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"})
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} quarters")


if __name__ == "__main__":
    main()
