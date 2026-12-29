"""Survival of a seller that loses a client, vendor by vendor, in months, read from its SEC filings.

Run from the repository root: ``python tools/vendor_survival.py``. Reads the XBRL company facts saved in data/sec/
(https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json, fetched on 3 and 9 December 2026) and writes
data/dependence/vendor_survival.csv, one row per seller of the dataset that files with the SEC.

Two durations, both from the last filed quarter:

- ``cash_months``: cash and cash equivalents (restricted cash left out) divided by monthly expenses, the
  quarter's revenue minus its operating income, divided by three; depreciation stays in, so the measure errs short;
- ``backlog_months``: contracted revenue still to be delivered, divided by the quarter's monthly revenue: the
  remaining performance obligations, or for a data-center host the lease payments still to be received, whichever
  is larger. The backlog holds the contracts in force; notice periods are not published contract by contract.

A filer whose quarter mixes another trade into these lines (crypto trading, bitcoin gains) is listed as not covered,
with the reason and the page it was read from (``source_url``). Three sellers are read by hand from a filing XBRL does
not cover (``BY_HAND``): Nebius (6-K of its third quarter 2026), Nscale (S-1/A, six months to 30 June 2026) and
Galaxy (its data-center segment, 10-Q note of the third quarter 2026). A seller that must refund customer
prepayments within a year has them taken out of its cash (``REFUNDS``, decision 85).

No filing splits the backlog client by client. The script also writes data/dependence/backlog_allocation.csv, the
share of each covered seller's backlog that leaves with each client of the dataset, by the first rule that applies:

1. ``contract``: the client's contract with the seller is known (flows_companies.csv, or its total stated in the
   flow's calculation note): the part of it the filed backlog holds when the dates tell it (signed after the
   filing, or a lease not yet commenced, holds none), otherwise its whole amount, flagged ``whole_amount``;
2. ``revenue_share``: the filing names the client's share of the quarter's revenue, applied to the backlog, flagged;
3. ``equal``: otherwise, what the first two rules leave of the backlog, shared equally among the remaining clients.

The shares of a seller never sum above its backlog, so the lost clients never take away more than the seller holds.
The published contracts and shares of revenue take the backlog first; the estimated yearly purchases share what they
leave. When the contracts of one of these two tiers ask for more than is left, each keeps its share of the tier,
scaled to what is left (written in ``allocation_source``). Shares are rounded down to a million dollars.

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
import math
from pathlib import Path

import os_helper as osh

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "sec"
OUT = ROOT / "data" / "dependence" / "vendor_survival.csv"
ALLOC = ROOT / "data" / "dependence" / "backlog_allocation.csv"
FLOWS = ROOT / "data" / "flows_companies.csv"
# sellers read from their SEC filings, with their CIK (the SEC's company number)
CIK = {"coreweave": 1769628, "applied_digital": 1144879, "core_scientific": 1839341, "terawulf": 1083301,
       "cipher": 1819989, "iren": 1878848, "oracle": 1341439}
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]
# sellers left out, with the reason in English and in French, and the page read for it (empty when none)
NOT_COVERED = {
    "hut8": (("Q3 2026 operating income (318 M) carries bitcoin gains larger than revenue (71 M), so monthly "
             "expenses cannot be read; no lease receivable is tagged; its AI leases (about 26.6 bn of base-term "
             "contract value) have not commenced, the first data hall at River Bend being due in Q2 2027"),
             ("le résultat d'exploitation du troisième trimestre 2026 (318 M) porte des gains en bitcoin supérieurs "
             "aux recettes (71 M) : les dépenses mensuelles ne se lisent pas ; aucun loyer à recevoir n'est balisé ; "
             "ses baux d'IA (environ 26,6 Md de valeur contractuelle sur la durée de base) n'ont pas commencé, la "
             "première salle de River Bend étant attendue au deuxième trimestre 2027"),
             "https://investingnews.com/hut-8-reports-third-quarter-2026-results/"),
}
# sellers read by hand from a filing, amounts in billions of US dollars over ``period_months`` (decision 85)
BY_HAND = {
    "nebius": {"period_end": "2026-09-30", "form": "6-K", "period_months": 3, "cash": 7.4256, "revenue": 0.9808,
                   "expenses": 0.9304, "backlog": 38.7, "backlog_concept": "RevenueRemainingPerformanceObligation",
                   "accession": "0001104659-26-126238",
                   "source_url": "https://www.sec.gov/Archives/edgar/data/1513845/000110465926126238/nbis-ex99d2.htm"},
    # six months to 30 June 2026; the unaudited cash estimated at 30 September (3.58 bn) is left out
    "nscale": {"period_end": "2026-06-30", "form": "S-1/A", "period_months": 6, "cash": 1.4784, "revenue": 0.1406,
                   "expenses": 0.1406 + 0.492, "backlog": 56.4, "backlog_concept": "RevenueRemainingPerformanceObligation",
                   "accession": "0001193125-26-458722",
                   "source_url": "https://www.sec.gov/Archives/edgar/data/2110365/000119312526458722/ck0002110365-20261112.htm"},
    # the data-center segment alone; it has no cash of its own in the filing, so its cash counts as zero (the
    # group's cash also serves trading), and 75.4 M of notes interest charged to the segment stays out of expenses,
    # as for every seller
    "galaxy": {"period_end": "2026-09-30", "form": "10-Q", "period_months": 3, "cash": 0.0, "revenue": 0.088995,
                   "expenses": 0.038359, "backlog": 4.684354, "backlog_concept": "LessorOperatingLeasePaymentsToBeReceived",
                   "accession": "0001859392-26-000112",
                   "source_url": "https://www.sec.gov/Archives/edgar/data/1859392/000185939226000112/glxy-20260930.htm"},
}
# customer prepayments a seller must refund within a year, taken out of its cash: bn USD, source
REFUNDS = {"oracle": (6.5, "https://www.sec.gov/Archives/edgar/data/1341439/000119312526497485/orcl-20261130.htm")}

# contract totals in bn USD, by flow: (total, part held in the filed backlog or None when the dates do not separate
# it, source). A lease host's filed backlog holds commenced leases only, so a lease not yet commenced holds none of
# it. A flow left out here uses its stock_mid when positive, and none of it when signed after the filing's period.
CONTRACT = {
    "A63": (9.3, 7.484, "CoreWeave is the only tenant whose leases have commenced: the whole filed backlog (A63)"),
    "A64": (10.0, 0.0, "AMD's direct share of the 530 MW leases, commencing in 2027 (A64)"),
    "A66": (9.7, None, "9.7 over five years, Horizon 1 accepted in August 2026 (A66)"),
    "A67": (3.4, None, "3.4 over five years (A67)"),
    "A72": (3.83, 0.0, "3.0 + 0.83 over ten years, commencing from Q4 2026 (A72)"),
    "A73": (7.5, None, "Black Pearl 5.5 + Stingray 2.0, delivery begun in August 2026 (A73)"),
    "A74": (19.0, 0.0, "19 over 20 years, first capacity in the second half of 2027 (A74)"),
    "A75": (0.9, None, "ten years of base rent at 0.09 a year, in service (A75)"),
    "A76": (6.7, None, "CB-3 to CB-5, 6.7 over ten years, one lease commenced (A76)"),
    "A80": (11.0, None, "400 MW at Polaris Forge 1 over 15 years (A80)"),
    "A81": (5.0, None, "200 MW at Polaris Forge 2 over 15 years (A81)"),
    "C1214": (7.5, None, "300 MW at Delta Forge 1, 7.5 over about 15 years, signed in April 2026 (C1214)"),
    "C207": (4.5, 4.5, "multiyear agreement signed in April 2026, capacity online from late 2026 (C207)"),
    "C253": (14.9, 2.9, ("firm part 2.9 + 12, the option up to 15 left out; only the 2.9 of November 2025 precede "
                        "the 20-F's year end (C253)")),
}
# horizon of a yearly purchase whose term is not published: the study's five years (DATA_DICTIONARY, horizon_source)
DEFAULT_YEARS = 5
NOT_A_CONTRACT = {"A77"}  # a stake bought from TeraWulf, not a service it delivers
# client's share of the seller's revenue in the last filed quarter, when the filing names it
REVENUE_SHARE = {("microsoft", "coreweave"): (0.24, "CoreWeave 10-Q, Q3 2026: Customer A (Microsoft) 24% of revenue")}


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


def last(g: dict, keys: list[str], instant: bool, since: str = "2025-01-01") -> dict | None:
    """Find the latest fact of the first concept that has one since ``since``.

    Parameters
    ----------
    g : dict
        The ``us-gaap`` facts of one company.
    keys : list[str]
        The concept names, by priority.
    instant : bool
        True for a balance-sheet amount at a date (a fact without ``start``); false for an amount over a period, then a
        quarter (80 to 100 days), or a year (350 to 380 days) when no quarter is filed, flagged by its length.
    since : str, optional
        The earliest end date kept, ISO format. Default ``"2025-01-01"``.

    Returns
    -------
    dict or None
        The fact with the latest end date (then the latest filing), with the concept name added under ``concept``, or
        ``None`` when no concept has one.
    """
    for k in keys:
        xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] >= since]
        # instants have no start date, durations have one
        xs = [x for x in xs if ("start" in x) != instant]
        if not instant:
            # a quarter (80 to 100 days), else a year (350 to 380 days)
            q = [x for x in xs if 80 <= (day(x["end"]) - day(x["start"])).days <= 100]
            xs = q or [x for x in xs if 350 <= (day(x["end"]) - day(x["start"])).days <= 380]
        if xs:
            return dict(max(xs, key=lambda x: (x["end"], x["filed"])), concept=k)
    return None


def months_in(x: dict) -> int:
    """Give the length of a reported period in months.

    Parameters
    ----------
    x : dict
        A duration fact, with ``start`` and ``end``.

    Returns
    -------
    int
        3 for a period of at most 100 days (a quarter), 12 otherwise (a year).
    """
    return 3 if (day(x["end"]) - day(x["start"])).days <= 100 else 12


def main() -> None:
    """Read the cash and backlog durations of every covered seller and write ``data/dependence/vendor_survival.csv``.

    For each seller of ``CIK``: monthly revenue and monthly expenses (revenue minus operating income) of the latest
    quarter, or of the year for a 20-F filer; ``cash_months``, cash over monthly expenses; ``backlog_months``, the
    larger of the remaining performance obligations and the lease payments still to be received, over monthly revenue.
    The sellers of ``NOT_COVERED`` are written with their reason in English and French. Then writes
    ``data/dependence/backlog_allocation.csv`` through ``allocate``, and prints both tables.

    Raises
    ------
    ValueError
        When a covered seller's file lacks revenue, operating income over the revenue's period, cash, or both kinds of
        backlog; the message names the seller and the missing amount.
    """
    rows = []
    for co, cik in CIK.items():
        # us-gaap facts of the filer, saved from the SEC's company facts API
        g = json.loads((RAW / f"{co}.json").read_text(encoding="utf-8"))["facts"]["us-gaap"]
        # latest revenue fact of each revenue concept
        revs = [x for x in (last(g, [k], instant=False) for k in REVENUE) if x]
        if not revs:
            raise ValueError(f"{co}: no revenue filed since 2025 ({', '.join(REVENUE)})")
        rev = max(revs, key=lambda x: (months_in(x) == 3, x["end"]))  # latest quarter; on a tie, total revenue
        # operating income over the same period as revenue, latest filing
        opi = [x for x in g.get("OperatingIncomeLoss", {}).get("units", {}).get("USD", [])
               if x.get("start") == rev["start"] and x["end"] == rev["end"]]
        if not opi:
            raise ValueError(f"{co}: no operating income filed for {rev['start']} to {rev['end']}")
        opi = max(opi, key=lambda x: x["filed"])
        # 3 for a quarter, 12 for a year (Nebius files a 20-F)
        n = months_in(rev)
        monthly_rev = rev["val"] / n
        # monthly expenses: revenue minus operating income; depreciation stays in, so cash_months errs short
        monthly_exp = (rev["val"] - opi["val"]) / n
        cash = last(g, ["CashAndCashEquivalentsAtCarryingValue"], instant=True)
        rpo = last(g, ["RevenueRemainingPerformanceObligation"], instant=True)
        lease = last(g, ["LessorOperatingLeasePaymentsToBeReceived"], instant=True)
        if cash is None:
            raise ValueError(f"{co}: no cash filed since 2025 (CashAndCashEquivalentsAtCarryingValue)")
        # prepayments to refund within a year leave the cash
        cash = dict(cash, val=cash["val"] - REFUNDS.get(co, (0.0, ""))[0] * 1e9)
        if rpo is None and lease is None:
            raise ValueError(f"{co}: neither remaining performance obligations nor lease payments filed since 2025")
        # backlog: remaining performance obligations or lease payments still to be received, whichever is larger
        back = max([b for b in (rpo, lease) if b], key=lambda b: b["val"])
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{rev['accn'].replace('-', '')}/"
        rows.append({
            # durations in months; amounts in billions of US dollars
            "vendor": co, "covered": "yes", "period_end": rev["end"], "form": rev["form"], "period_months": n,
            "cash_months": round(cash["val"] / monthly_exp, 1), "backlog_months": round(back["val"] / monthly_rev, 1),
            "backlog_concept": back["concept"], "cash_bn": round(cash["val"] / 1e9, 3),
            "monthly_expenses_bn": round(monthly_exp / 1e9, 3), "monthly_revenue_bn": round(monthly_rev / 1e9, 3),
            "backlog_bn": round(back["val"] / 1e9, 3), "accession": rev["accn"], "source_url": url,
            "reason_en": "", "reason_fr": ""})
    for co, h in BY_HAND.items():
        n = h["period_months"]
        rows.append({
            "vendor": co, "covered": "yes", "period_end": h["period_end"], "form": h["form"], "period_months": n,
            "cash_months": round(h["cash"] / (h["expenses"] / n), 1), "backlog_months": round(h["backlog"] / (h["revenue"] / n), 1),
            "backlog_concept": h["backlog_concept"], "cash_bn": round(h["cash"], 3),
            "monthly_expenses_bn": round(h["expenses"] / n, 3), "monthly_revenue_bn": round(h["revenue"] / n, 3),
            "backlog_bn": round(h["backlog"], 3), "accession": h["accession"], "source_url": h["source_url"],
            "reason_en": "", "reason_fr": ""})
    for co, (en, fr, url) in NOT_COVERED.items():
        rows.append({"vendor": co, "covered": "no", "source_url": url, "reason_en": en, "reason_fr": fr})
    cols = list(rows[0])
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        osh.info(" ".join(str(r.get(k, "")) for k in ("vendor", "covered", "cash_months", "backlog_months", "form")))
    # then split each backlog among the seller's clients, writing backlog_allocation.csv
    for a in allocate(rows):
        osh.info(" ".join(str(a[k]) for k in ("seller", "buyer", "allocation_rule", "lost_backlog_bn")))


def floor3(x: float) -> float:
    """Round ``x`` down to three decimals, so that shares rounded one by one never sum above the backlog."""
    return math.floor(x * 1000 + 1e-9) / 1000


def allocate(vend: list[dict]) -> list[dict]:
    """Share each covered seller's backlog among its clients of the dataset (see the module docstring).

    The first rule that applies sets a client's share: ``contract`` (``CONTRACT``, or the flow's ``stock_mid`` when
    positive, none of it when signed after the filing's period), ``revenue_share`` (``REVENUE_SHARE``), then ``equal``
    (what the first two rules leave, shared equally among the remaining clients). Each share is bounded by the backlog.
    Writes ``data/dependence/backlog_allocation.csv``.

    Parameters
    ----------
    vend : list[dict]
        The rows of ``vendor_survival.csv`` as built by ``main``; reads ``vendor``, ``covered``, ``backlog_bn`` and
        ``period_end``.

    Returns
    -------
    list[dict]
        One row per (buyer, seller) pair, sorted by seller then buyer: ``buyer``, ``seller``, ``allocation_rule``,
        ``contract_bn``, ``revenue_share``, ``lost_backlog_bn`` (billions of US dollars), ``whole_amount`` and
        ``allocation_source``.
    """
    # backlog (billions of US dollars) and period end of each covered seller
    backlog = {r["vendor"]: r["backlog_bn"] for r in vend if r["covered"] == "yes"}
    period = {r["vendor"]: r["period_end"] for r in vend if r["covered"] == "yes"}
    # current purchases of the dataset whose seller is covered, a company buying from itself left out
    with FLOWS.open(encoding="utf-8") as fh:
        flows = [f for f in csv.DictReader(fh) if f["kind"] == "purchase" and f["current"] == "True"
                 and f["target"] in backlog and f["source"] != f["target"]]
    # flows grouped by (buyer, seller)
    pairs: dict[tuple[str, str], list[dict]] = {}
    for f in flows:
        pairs.setdefault((f["source"], f["target"]), []).append(f)
    rows = []
    for seller, b in backlog.items():
        known, rest = [], []
        for (buyer, s), fs in sorted(pairs.items()):
            if s != seller:
                continue
            # rule 1, contract: total of the contracts, and the part of them the filed backlog holds (billions of US
            # dollars)
            total, todo, src, ids = 0.0, 0.0, [], []
            whole = False
            # tier 1: a contract amount published or read from a filing; tier 2: only estimated yearly purchases
            tier = 2
            for f in fs:
                if f["flow_id"] in NOT_A_CONTRACT:
                    continue
                # a contract known from CONTRACT, else the flow's one-off amount, none of it in the backlog when signed
                # after the filing's period
                if f["flow_id"] in CONTRACT:
                    c, left, note = CONTRACT[f["flow_id"]]
                    tier = 1
                elif f["stock_mid"] and float(f["stock_mid"]) > 0:
                    c, left, note = float(f["stock_mid"]), None, f"stock_mid of {f['flow_id']}"
                    tier = 1
                    if f["date"] > period[seller]:
                        left, note = 0.0, f"{note}, signed after the filing's period ({f['date']})"
                elif f["yearly_mid"] and float(f["yearly_mid"]) > 0 and (buyer, s) not in REVENUE_SHARE:
                    # an estimated yearly purchase with no published share of revenue: its yearly amount over the
                    # study's default horizon, flagged whole_amount, so a small client never inherits an equal share
                    # of a large backlog
                    c, left = float(f["yearly_mid"]) * DEFAULT_YEARS, None
                    note = f"yearly_mid of {f['flow_id']} × {DEFAULT_YEARS} years (default horizon)"
                else:
                    continue
                total += c
                # when the dates do not separate it, the whole amount counts (flagged whole_amount)
                todo += c if left is None else left
                whole |= left is None
                src.append(note)
                ids.append(f["flow_id"])
            if ids:
                known.append({"buyer": buyer, "seller": seller, "allocation_rule": "contract", "contract_bn": round(total, 3),
                                  "revenue_share": "", "lost_backlog_bn": todo, "tier": tier,
                                  "whole_amount": "yes" if whole else "no", "allocation_source": "; ".join(src)})
            # rule 2, revenue_share: the client's published share of revenue applied to the backlog
            elif (buyer, seller) in REVENUE_SHARE:
                sh, note = REVENUE_SHARE[(buyer, seller)]
                known.append({"buyer": buyer, "seller": seller, "allocation_rule": "revenue_share", "contract_bn": "",
                                  "revenue_share": sh, "lost_backlog_bn": sh * b, "tier": 1, "whole_amount": "",
                                  "allocation_source": note})
            else:
                rest.append(buyer)
        # the clients never take away more than the seller holds: the published contracts and shares (tier 1) take the
        # backlog first, the estimated yearly purchases (tier 2) what is left; when a tier asks for more than is left,
        # each of its clients keeps its share of the tier, scaled to what is left
        left = b
        tiers = [k.pop("tier") for k in known]
        for t in (1, 2):
            group = [k for k, kt in zip(known, tiers) if kt == t]
            want = sum(k["lost_backlog_bn"] for k in group)
            scale = min(1.0, left / want) if want > 0 else 1.0
            for k in group:
                if scale < 1.0 and k["lost_backlog_bn"] > 0:
                    k["allocation_source"] += (f"; scaled by {scale:.3f} to the {left:.3f} of backlog left" if scale > 0
                                               else "; nothing left of the backlog after the published contracts")
                k["lost_backlog_bn"] = floor3(k["lost_backlog_bn"] * scale)
            left = max(left - want * scale, 0.0)
        # rule 3, equal: what the first two rules leave, shared equally among the remaining clients
        for buyer in rest:
            known.append({"buyer": buyer, "seller": seller, "allocation_rule": "equal", "contract_bn": "", "revenue_share": "",
                              "lost_backlog_bn": floor3(left / len(rest)), "whole_amount": "",
                              "allocation_source": f"backlog left by the first two rules, shared among {len(rest)} "
                                                f"clients"})
        rows += known
    rows.sort(key=lambda r: (r["seller"], r["buyer"]))
    with ALLOC.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    main()
