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
OUT = ROOT / "data" / "hyperscaler_cash.csv"
CIK = {"alphabet": 1652044, "amazon": 1018724, "microsoft": 789019, "meta": 1326801, "oracle": 1341439}
NODE = {"alphabet": "google"}           # the node of the study that stands for the filer
# XBRL concepts, by priority: operating cash flow; capital spending (gross purchases of property and equipment)
CONCEPTS = {"ocf": ["NetCashProvidedByUsedInOperatingActivities"],
            "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]}
# quarters ending before 2024 are not written
SINCE = "2024-01-01"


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

    The first concept present for a period wins over later ones, so the order of ``keys`` sets the priority.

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
            if "start" not in x:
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


def main() -> None:
    """Read each filer's quarterly operating cash flow and capital spending, and write ``data/hyperscaler_cash.csv``.

    One row per company and quarter ending on or after ``SINCE`` with both amounts filed, in billions of US dollars,
    with the free cash flow (operating cash flow minus capital spending). Prints the number of quarters written.

    Raises
    ------
    ValueError
        When no quarter has both amounts filed.
    """
    rows = []
    for co, cik in CIK.items():
        # us-gaap facts of the filer, saved from the SEC's company facts API
        g = json.loads((RAW / f"{co}.json").read_text(encoding="utf-8"))["facts"]["us-gaap"]
        # quarterly amounts of each measure, by end date
        q = {m: quarterly(facts(g, keys)) for m, keys in CONCEPTS.items()}
        # only the quarters where both amounts are known
        for end in sorted(set(q["ocf"]) & set(q["capex"])):
            if end < SINCE:
                continue
            (ocf, xo), (cap, xc) = q["ocf"][end], q["capex"][end]
            accn = xo["accn"]
            # billions of US dollars; free cash flow is operating cash flow minus capital spending; form and accession
            # come from the operating cash flow's filing
            rows.append({"company": NODE.get(co, co), "filer": co, "period_end": end,
                         "ocf_bn": round(ocf / 1e9, 3), "capex_bn": round(cap / 1e9, 3),
                         "fcf_bn": round((ocf - cap) / 1e9, 3), "capex_concept": xc["concept"], "form": xo["form"],
                         "accession": accn,
                         "source_url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"})
    # nothing to write is an error, not an empty file: DictWriter needs the first row for its header
    if not rows:
        raise ValueError(f"no quarter since {SINCE} has both operating cash flow and capital spending filed")
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    osh.info(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} quarters")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    main()
