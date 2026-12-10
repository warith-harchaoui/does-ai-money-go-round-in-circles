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
with the reason; so is a seller with no XBRL facts. Nebius files a 20-F: its year is divided by four.

No filing splits the backlog client by client. The script also writes data/dependence/backlog_allocation.csv, the
share of each covered seller's backlog that leaves with each client of the dataset, by the first rule that applies:

1. ``contract``: the client's contract with the seller is known (flows_companies.csv, or its total stated in the
   flow's calculation note): the part of it the filed backlog holds when the dates tell it (signed after the
   filing, or a lease not yet commenced, holds none), otherwise its whole amount, flagged ``whole_amount``;
2. ``revenue_share``: the filing names the client's share of the quarter's revenue, applied to the backlog, flagged;
3. ``equal``: otherwise, what the first two rules leave of the backlog, shared equally among the remaining clients.

Each share is bounded by the backlog, so a lost client never takes away more than the seller holds.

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
OUT = ROOT / "data" / "dependence" / "vendor_survival.csv"
ALLOC = ROOT / "data" / "dependence" / "backlog_allocation.csv"
FLOWS = ROOT / "data" / "flows_companies.csv"
CIK = {"coreweave": 1769628, "applied_digital": 1144879, "core_scientific": 1839341, "terawulf": 1083301,
       "cipher": 1819989, "iren": 1878848, "nebius": 1513845, "oracle": 1341439}
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"]
NOT_COVERED = {
    "galaxy": ("crypto trading fills revenue and expenses (8.1 bn of revenue and 8.3 bn of operating expenses in "
               "Q3 2026), so neither duration reads the data-center business",
               "les opérations sur crypto-actifs remplissent recettes et dépenses (8,1 Md de recettes et 8,3 Md de "
               "dépenses au troisième trimestre 2026) : aucune des deux "
               "durées ne lit l'activité de centre de données"),
    "hut8": ("Q3 2026 operating income (318 M) carries bitcoin gains larger than revenue (71 M), so monthly "
             "expenses cannot be read; no lease receivable is tagged",
             "le résultat d'exploitation du troisième trimestre 2026 (318 M) porte des gains en bitcoin supérieurs "
             "aux recettes (71 M) : les dépenses mensuelles ne se lisent pas ; aucun loyer à recevoir n'est balisé"),
    "nscale": ("no XBRL facts at the SEC as of 9 December 2026 (S-1/A only); not read by hand",
               "aucune donnée XBRL à la SEC au 9 décembre 2026 (S-1/A seulement) ; non lu à la main"),
}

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
    "C207": (4.5, 4.5, "multiyear agreement signed in April 2026, capacity online from late 2026 (C207)"),
    "C253": (15.0, 3.0, "firm part 3 + 12, the 15 option left out; only the 3 of November 2025 precede the "
                        "20-F's year end (C253)"),
}
NOT_A_CONTRACT = {"A77"}  # a stake bought from TeraWulf, not a service it delivers
# client's share of the seller's revenue in the last filed quarter, when the filing names it
REVENUE_SHARE = {("microsoft", "coreweave"): (0.24, "CoreWeave 10-Q, Q3 2026: Customer A (Microsoft) 24% of revenue")}


def day(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def last(g: dict, keys: list[str], instant: bool, since: str = "2025-01-01") -> dict | None:
    """The latest fact of the first concept that has one since ``since``: an instant, or a quarter (a year when
    no quarter is filed, flagged by its length)."""
    for k in keys:
        xs = [x for x in g.get(k, {}).get("units", {}).get("USD", []) if x["end"] >= since]
        xs = [x for x in xs if ("start" in x) != instant]
        if not instant:
            q = [x for x in xs if 80 <= (day(x["end"]) - day(x["start"])).days <= 100]
            xs = q or [x for x in xs if 350 <= (day(x["end"]) - day(x["start"])).days <= 380]
        if xs:
            return dict(max(xs, key=lambda x: (x["end"], x["filed"])), concept=k)
    return None


def months_in(x: dict) -> int:
    return 3 if (day(x["end"]) - day(x["start"])).days <= 100 else 12


def main() -> None:
    rows = []
    for co, cik in CIK.items():
        g = json.loads((RAW / f"{co}.json").read_text())["facts"]["us-gaap"]
        revs = [x for x in (last(g, [k], instant=False) for k in REVENUE) if x]
        rev = max(revs, key=lambda x: (months_in(x) == 3, x["end"]))  # latest quarter; on a tie, total revenue
        opi = [x for x in g["OperatingIncomeLoss"]["units"]["USD"]
               if x.get("start") == rev["start"] and x["end"] == rev["end"]]
        opi = max(opi, key=lambda x: x["filed"])
        n = months_in(rev)
        monthly_rev = rev["val"] / n
        monthly_exp = (rev["val"] - opi["val"]) / n
        cash = last(g, ["CashAndCashEquivalentsAtCarryingValue"], instant=True)
        rpo = last(g, ["RevenueRemainingPerformanceObligation"], instant=True)
        lease = last(g, ["LessorOperatingLeasePaymentsToBeReceived"], instant=True)
        back = max([b for b in (rpo, lease) if b], key=lambda b: b["val"])
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{rev['accn'].replace('-', '')}/"
        rows.append(dict(
            vendor=co, covered="yes", period_end=rev["end"], form=rev["form"], period_months=n,
            cash_months=round(cash["val"] / monthly_exp, 1), backlog_months=round(back["val"] / monthly_rev, 1),
            backlog_concept=back["concept"], cash_bn=round(cash["val"] / 1e9, 3),
            monthly_expenses_bn=round(monthly_exp / 1e9, 3), monthly_revenue_bn=round(monthly_rev / 1e9, 3),
            backlog_bn=round(back["val"] / 1e9, 3), accession=rev["accn"], source_url=url,
            reason_en="", reason_fr=""))
    for co, (en, fr) in NOT_COVERED.items():
        rows.append(dict(vendor=co, covered="no", reason_en=en, reason_fr=fr))
    cols = list(rows[0])
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["vendor"], r["covered"], r.get("cash_months", ""), r.get("backlog_months", ""), r.get("form", ""))
    for a in allocate(rows):
        print(a["seller"], a["buyer"], a["allocation_rule"], a["lost_backlog_bn"])


def allocate(vend: list[dict]) -> list[dict]:
    """The share of each covered seller's backlog held by each of its clients of the dataset (see the module doc)."""
    backlog = {r["vendor"]: r["backlog_bn"] for r in vend if r["covered"] == "yes"}
    period = {r["vendor"]: r["period_end"] for r in vend if r["covered"] == "yes"}
    with FLOWS.open(encoding="utf-8") as fh:
        flows = [f for f in csv.DictReader(fh) if f["kind"] == "purchase" and f["current"] == "True"
                 and f["target"] in backlog and f["source"] != f["target"]]
    pairs: dict[tuple[str, str], list[dict]] = {}
    for f in flows:
        pairs.setdefault((f["source"], f["target"]), []).append(f)
    rows = []
    for seller, b in backlog.items():
        known, rest = [], []
        for (buyer, s), fs in sorted(pairs.items()):
            if s != seller:
                continue
            total, todo, src, ids = 0.0, 0.0, [], []
            whole = False
            for f in fs:
                if f["flow_id"] in NOT_A_CONTRACT:
                    continue
                if f["flow_id"] in CONTRACT:
                    c, left, note = CONTRACT[f["flow_id"]]
                elif f["stock_mid"] and float(f["stock_mid"]) > 0:
                    c, left, note = float(f["stock_mid"]), None, f"stock_mid of {f['flow_id']}"
                    if f["date"] > period[seller]:
                        left, note = 0.0, f"{note}, signed after the filing's period ({f['date']})"
                else:
                    continue
                total += c
                todo += c if left is None else left
                whole |= left is None
                src.append(note)
                ids.append(f["flow_id"])
            if ids:
                known.append(dict(buyer=buyer, seller=seller, allocation_rule="contract", contract_bn=round(total, 3),
                                  revenue_share="", lost_backlog_bn=round(min(todo, b), 3),
                                  whole_amount="yes" if whole else "no", allocation_source="; ".join(src)))
            elif (buyer, seller) in REVENUE_SHARE:
                sh, note = REVENUE_SHARE[(buyer, seller)]
                known.append(dict(buyer=buyer, seller=seller, allocation_rule="revenue_share", contract_bn="",
                                  revenue_share=sh, lost_backlog_bn=round(sh * b, 3), whole_amount="",
                                  allocation_source=note))
            else:
                rest.append(buyer)
        left = max(b - sum(k["lost_backlog_bn"] for k in known), 0.0)
        for buyer in rest:
            known.append(dict(buyer=buyer, seller=seller, allocation_rule="equal", contract_bn="", revenue_share="",
                              lost_backlog_bn=round(left / len(rest), 3), whole_amount="",
                              allocation_source=f"backlog left by the first two rules, shared among {len(rest)} "
                                                f"clients"))
        rows += known
    rows.sort(key=lambda r: (r["seller"], r["buyer"]))
    with ALLOC.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    main()
