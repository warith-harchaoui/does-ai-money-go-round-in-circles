"""Yearly revenue, operating cash flow and cash of the sellers that file with the SEC, for the default cascade.

Run from the repository root: ``python tools/cascade_finances.py``. Reads the XBRL company facts saved in data/sec/
(https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json, fetched on 3, 9 and 10 December 2026, Galaxy on 13 December) and writes
data/cascade/finances.csv, one row per filer. The sellers that file
elsewhere (Tadawul, the Indian exchanges, EDINET), or whose quarters XBRL does not hold (Nebius, whose 6-K
carry no XBRL), are read from data/cascade/finances_filed.csv, written by hand from
their filed accounts (amounts in millions of the filing's currency, with the document and a quote) and converted to
US dollars at the ECB reference rate of the period end (``csai.debt.usd_per_unit``, the dollar peg for the riyal).

Four figures, in billions of US dollars, from the last four filed quarters (the last fiscal year when fewer than
four quarters are filed):

- ``revenue_bn``: total revenue over the period;
- ``ocf_bn``: net cash from operating activities over the period, so after the cash costs of running the business,
  the interest paid and the taxes, before capital spending; a quarter is the filed three-month amount when there is
  one, else the year-to-date amount minus the one of the quarter before (the cash-flow statement of a 10-Q is
  cumulative from the start of the fiscal year);
- ``cash_bn``: cash and cash equivalents at the last balance-sheet date (restricted cash left out);
- ``liquidity_bn``: the same plus short-term investments or current marketable securities on that date, when filed
  (the largest groups hold most of their cushion in them); both less, for the companies of ``REFUNDS``, the customer
  prepayments they must refund within a year (Oracle, after a US rule of November 2026);
  less, for the companies of ``PREPAID_OUT``, the four-quarter increase of their contract liabilities (customer
  prepayments for compute not yet delivered, which are not a recurring flow, decision 67, as for Datasection);
- ``prepay_next_bn``: customer prepayments and deposits the company announced for the coming quarter, when it
  announced an amount (``PREPAY``, with its source in ``prepay_source_url``); empty otherwise.

Author
------
Warith Harchaoui <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith Harchaoui"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import csv
import datetime as dt
import json
from pathlib import Path

import os_helper as osh

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "sec"
OUT = ROOT / "data" / "cascade" / "finances.csv"
# accounts filed outside the SEC, entered by hand from the filing, millions of the filing's currency
FILED = ROOT / "data" / "cascade" / "finances_filed.csv"
# node of the study -> (file in data/sec, CIK)
FILERS = {"nvidia": ("nvidia", 1045810), "amd": ("amd", 2488), "broadcom": ("broadcom", 1730168),
          "microsoft": ("microsoft", 789019), "amazon": ("amazon", 1018724), "google": ("alphabet", 1652044),
          "meta": ("meta", 1326801), "oracle": ("oracle", 1341439), "coreweave": ("coreweave", 1769628),
          "applied_digital": ("applied_digital", 1144879), "core_scientific": ("core_scientific", 1839341),
          "terawulf": ("terawulf", 1083301), "cipher": ("cipher", 1819989), "iren": ("iren", 1878848),
          "galaxy": ("galaxy", 1859392)}
# customer prepayments a company must refund within a year, taken out of its cash and liquidity (decision 85):
# node -> (billions of US dollars, source)
REFUNDS = {"oracle": (6.5, "https://www.sec.gov/Archives/edgar/data/1341439/000119312526497485/orcl-20261130.htm")}
# customer prepayments announced for the coming quarter: node -> (billions of US dollars, source)
PREPAY = {"coreweave": (9.0, "https://www.sec.gov/Archives/edgar/data/1769628/000176962826000461/coreweave3q26earningspress.htm")}
# companies whose customer prepayments make most of their operating cash flow: the increase of their contract
# liabilities over the same four quarters is taken out of ``ocf_bn`` (decision 67; IREN's Microsoft prepayment)
PREPAID_OUT = {"iren"}
CONTRACT = ["IncreaseDecreaseInContractWithCustomerLiability"]
# XBRL concepts read, by priority: revenue, operating cash flow, cash, cash plus short-term investments, and the
# securities added to cash
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]
OCF = ["NetCashProvidedByUsedInOperatingActivities"]
CASH = ["CashAndCashEquivalentsAtCarryingValue"]
SHORT = ["CashCashEquivalentsAndShortTermInvestments"]
SECURITIES = ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
              "AvailableForSaleSecuritiesDebtSecurities"]
# facts ending before this date are ignored: they are older than the last four quarters
SINCE = "2024-06-01"


def day(s: str) -> dt.date:
    """Parse an ISO date.

    Parameters
    ----------
    s : str
        A date written ``YYYY-MM-DD``.

    Returns
    -------
    datetime.date
        The date.
    """
    return dt.date.fromisoformat(s)


def facts(g: dict, keys: list[str]) -> dict:
    """Collect the duration facts of some XBRL concepts, by (start, end), the last filed one winning.

    The first concept present for a period wins over later ones, so the order of ``keys`` sets the priority. Only facts
    ending on or after ``SINCE`` are kept.

    Parameters
    ----------
    g : dict
        The ``us-gaap`` facts of one company, from its XBRL company facts file.
    keys : list[str]
        The concept names, by priority.

    Returns
    -------
    dict
        Maps each (start, end) pair of ISO dates to the fact (a dict with ``val`` in US dollars, ``filed``, ``form``,
        ``accn``...), with the concept name added under ``concept``.
    """
    out: dict = {}
    for k in keys:
        for x in g.get(k, {}).get("units", {}).get("USD", []):
            # a duration fact has a start date; instants (balance-sheet amounts) are skipped
            if "start" not in x or x["end"] < SINCE:
                continue
            key = (x["start"], x["end"])
            # an earlier concept already fills this period: it wins
            if key in out and out[key]["concept"] != k:
                continue
            # the same period filed again (a later 10-Q or 10-K repeats it): the latest filing wins
            if key not in out or x["filed"] > out[key]["filed"]:
                out[key] = dict(x, concept=k)
    return out


def quarterly(f: dict) -> dict:
    """Compute three-month amounts by end date.

    A quarter is the filed three-month amount (a period of 80 to 100 days) when there is one, else the year-to-date
    amount minus the year-to-date amount that starts on the same day and ends 80 to 100 days earlier (the cash-flow
    statement of a 10-Q is cumulative from the start of the fiscal year).

    Parameters
    ----------
    f : dict
        The duration facts by (start, end), from ``facts``.

    Returns
    -------
    dict
        Maps each quarter's end date (ISO string) to a pair (amount in US dollars, the fact it was read from).
    """
    q = {}
    for (s, e), x in f.items():
        # filed three-month amounts: periods of 80 to 100 days
        if 80 <= (day(e) - day(s)).days <= 100:
            q[e] = (x["val"], x)
    for (s, e), x in f.items():
        if e in q:
            continue
        # year-to-date amount minus the year-to-date that starts on the same day and ends about a quarter (80 to 100
        # days) earlier
        prev = [k for k in f if k[0] == s and 80 <= (day(e) - day(k[1])).days <= 100]
        if prev:
            q[e] = (x["val"] - f[prev[0]]["val"], x)
    return q


def yearly(f: dict) -> tuple[float, dict, str]:
    """Sum the last four quarters when they are consecutive, else take the last fiscal year.

    Four quarters count as consecutive when the first and the last end at most 290 days apart; a fiscal year is a period
    of 350 to 380 days.

    Parameters
    ----------
    f : dict
        The duration facts by (start, end), from ``facts``.

    Returns
    -------
    value : float
        The yearly amount, US dollars.
    fact : dict
        The fact of the last quarter, or of the fiscal year.
    span : str
        ``"last four quarters"`` or ``"last fiscal year"``.

    Raises
    ------
    ValueError
        When fewer than four consecutive quarters and no fiscal year are filed.
    """
    q = quarterly(f)
    ends = sorted(q)[-4:]
    # four quarters ending within 290 days of each other are consecutive (three quarters apart, with some slack)
    if len(ends) == 4 and (day(ends[-1]) - day(ends[0])).days <= 290:
        return sum(q[e][0] for e in ends), q[ends[-1]][1], "last four quarters"
    # else the latest fiscal year (350 to 380 days)
    years = [(k, x) for k, x in f.items() if 350 <= (day(k[1]) - day(k[0])).days <= 380]
    if not years:
        raise ValueError("neither four consecutive quarters nor a fiscal year are filed")
    _, x = max(years, key=lambda kx: kx[0][1])
    return x["val"], x, "last fiscal year"


def total_revenue(g: dict) -> tuple[float, dict, str]:
    """Read total revenue: of the revenue concepts, the one with the latest period, then the larger amount.

    Parameters
    ----------
    g : dict
        The ``us-gaap`` facts of one company.

    Returns
    -------
    tuple[float, dict, str] or None
        The result of ``yearly`` for the chosen concept (amount in US dollars, last fact, span), or ``None`` when no
        revenue concept is filed.
    """
    best = None
    for k in REVENUE:
        f = facts(g, [k])
        if not f:
            continue
        v = yearly(f)
        # latest period first, then the larger amount
        if best is None or (v[1]["end"], v[0]) > (best[1]["end"], best[0]):
            best = v
    return best


def filed_elsewhere() -> list[dict]:
    """Read the accounts filed outside the SEC from ``FILED`` and convert them to billions of US dollars.

    Returns
    -------
    list[dict]
        One row per company in the columns of ``finances.csv``; ``accession`` stays empty, ``source_url`` is the filed
        document; an empty list when ``FILED`` does not exist.
    """
    if not osh.file_exists(FILED):
        return []
    # imported here: the SEC rows need neither pandas nor the ECB rates
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from csai import debt as dbt
    fx = dbt.fx_rates()
    rows = []
    with FILED.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            # US dollars per unit at the period end, then millions to billions
            k = dbt.usd_per_unit(fx, r["currency"], r["period_end"]) / 1e3
            bn = lambda col, r=r, k=k: round(float(r[col]) * k, 3)
            rows.append({"company": r["company"], "filer": r["filer"], "period_end": r["period_end"], "span": r["span"],
                         "revenue_bn": bn("revenue_m"), "ocf_bn": bn("ocf_m"), "cash_bn": bn("cash_m"),
                         "liquidity_bn": bn("liquidity_m") if r["liquidity_m"] else bn("cash_m"),
                         "cash_date": r["cash_date"], "form": r["form"], "accession": "",
                         # the main document; the earlier ones that close the four quarters stay in FILED
                         "source_url": r["source_url"].split()[0],
                         "prepay_next_bn": "", "prepay_source_url": ""})
    return rows


def main() -> None:
    """Read the revenue, operating cash flow, cash and liquidity of every filer and write ``data/cascade/finances.csv``.

    Amounts are written in billions of US dollars; ``period_end``, ``span``, ``form`` and ``accession`` are those of the
    operating cash flow. Prints one line per company.

    Raises
    ------
    ValueError
        When a filer's file lacks revenue, operating cash flow or balance-sheet cash; the message names the filer and
        the missing amount, so the dataset is never written with a company silently left out.
    """
    rows = []
    for node, (fname, cik) in FILERS.items():
        # us-gaap facts of the filer, saved from the SEC's company facts API
        g = json.loads((RAW / f"{fname}.json").read_text(encoding="utf-8"))["facts"]["us-gaap"]
        found = total_revenue(g)
        if found is None:
            raise ValueError(f"{fname}: no revenue concept filed ({', '.join(REVENUE)})")
        rev, _, _ = found
        # the revenue's span is not written: period_end and span come from the operating cash flow
        f_ocf = facts(g, OCF)
        if not f_ocf:
            raise ValueError(f"{fname}: no operating cash flow filed ({', '.join(OCF)})")
        try:
            ocf, xo, span_o = yearly(f_ocf)
        except ValueError as e:
            raise ValueError(f"{fname}: operating cash flow: {e}") from None
        if node in PREPAID_OUT:
            pre, xp, span_p = yearly(facts(g, CONTRACT))
            # the prepayments must cover the same four quarters as the cash flow they are taken out of
            if (xp["end"], span_p) != (xo["end"], span_o):
                raise ValueError(f"{fname}: contract liabilities end {xp['end']} ({span_p}), cash flow {xo['end']}")
            ocf -= pre
        # latest balance-sheet cash (an instant: no start date), the latest filing winning
        cash_facts = [x for x in g.get(CASH[0], {}).get("units", {}).get("USD", []) if "start" not in x]
        if not cash_facts:
            raise ValueError(f"{fname}: no balance-sheet cash filed ({CASH[0]})")
        cash = max(cash_facts, key=lambda x: (x["end"], x["filed"]))
        liq = cash["val"]
        # liquidity: the filed total of cash and short-term investments on the same date, when larger
        for k in SHORT:
            xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] == cash["end"]]
            if xs:
                liq = max(liq, max(xs, key=lambda x: x["filed"])["val"])
        # or cash plus the first securities concept filed on the same date, when larger
        for k in SECURITIES:
            xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] == cash["end"]]
            if xs:
                liq = max(liq, cash["val"] + max(xs, key=lambda x: x["filed"])["val"])
                break
        # prepayments to refund within a year leave the cushion
        refund = REFUNDS.get(node, (0.0, ""))[0] * 1e9
        cash = dict(cash, val=cash["val"] - refund)
        liq -= refund
        accn = xo["accn"]
        # amounts from US dollars to billions; source_url is the filing's folder on EDGAR
        rows.append({"company": node, "filer": fname, "period_end": xo["end"], "span": span_o,
                     "revenue_bn": round(rev / 1e9, 3), "ocf_bn": round(ocf / 1e9, 3),
                     "cash_bn": round(cash["val"] / 1e9, 3), "liquidity_bn": round(liq / 1e9, 3), "cash_date": cash["end"], "form": xo["form"],
                     "accession": accn,
                     "source_url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/",
                     "prepay_next_bn": PREPAY.get(node, ("", ""))[0], "prepay_source_url": PREPAY.get(node, ("", ""))[1]})
    rows += filed_elsewhere()
    osh.make_directory(OUT.parent)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        osh.info(" ".join(str(r[k]) for k in ("company", "period_end", "span", "revenue_bn", "ocf_bn", "cash_bn",
                                              "liquidity_bn")))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    main()
