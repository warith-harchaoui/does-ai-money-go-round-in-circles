"""The dependence ratio, in time, for every current purchase relation of the dataset, in both directions.

Run ``python -m csai.dependence`` (or ``make dependence``). Writes ``results/dependence/*.csv`` and
``results/dependence.json``.

Conventions, stated once and used everywhere:

- the dependence ratio of a dependant on a holder is ``T_recovery / T_survival``, two durations in days counted on
  the dependant's side: ``T_recovery`` is the time to restore the service by its own means (another seller, its own
  capacity, or giving the service up), without counting on the holder's return; ``T_survival`` is the time it keeps
  operating once the cut is decided (stock, installed base, notice, contracts in force); one day is the resolution,
  so ``T_survival`` is never below one day;
- the two durations come from the supply-chain literature: time to recover (Simchi-Levi, Schmidt and Wei, HBR 2014),
  time to survive and the stress test comparing them (D. and E. Simchi-Levi, HBR 2020), recovery time objective and
  maximum tolerable period of disruption (ISO 22301:2019);
- the ratio is an indicator without a threshold, read by its order of magnitude (``log10``); the lower, the better;
- a purchase relation is read in two directions: the buyer's dependence on its seller, and the seller's dependence
  on its client (``T_survival``: the seller keeps operating on its other clients and contracts in force;
  ``T_recovery``: the time to replace the lost demand or to reduce its capacity);
- a seller's ``T_survival`` is read vendor by vendor when its SEC filings allow it (``vendor_survival.csv``, written
  by ``tools/vendor_survival.py``): low bound, its cash in months of expenses; high bound, that cash plus the
  backlog its other clients hold, in months of production, capped at ``BACKLOG_CAP_MONTHS``; the lost client's
  share of the backlog comes from ``backlog_allocation.csv`` (its contract, else its published share of revenue,
  else an equal share of the rest, flagged by ``allocation_rule``); other sellers keep the class of their client
  count (V01 to V03);
- no indicator, aggregate or ranking here is expressed or weighted in dollars: the amounts of the dataset only
  select the current relations; aggregates count relations or summarize durations;
- this is not the concentration risk (the share of a seller's revenue or commitments held by few clients), which
  ``csai.measures`` measures in money and which this module neither recomputes nor replaces.

Notes
-----
Each duration is drawn ``N_DRAWS`` times (triangular law for ``T_recovery`` on low/mid/high, log-uniform law for
``T_survival`` between low and high); each relation and direction draws from its own generator, seeded by
``RNG_SEED`` and its key, so two runs write the same files and a change to one relation leaves the others' draws as
they were.

See Also
--------
csai.measures : the money measures, concentration of sellers included.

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

import json
import logging
import zlib
from pathlib import Path

import numpy as np
import os_helper as osh
import pandas as pd

from .conventions import init_logging

logger = logging.getLogger(__name__)

# repository root: this file is src/csai/dependence.py, two levels below it
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DEP = DATA / "dependence"
OUT = ROOT / "results" / "dependence"
# fixed seed (a date, 9 December 2026), so two runs write the same draws
RNG_SEED = 20261209
# Monte Carlo draws of each duration, for each relation and direction
N_DRAWS = 2000
# average month in days (365.25 days a year over 12 months), to turn months of cash or backlog into days
DAYS_PER_MONTH = 365.25 / 12
BACKLOG_CAP_MONTHS = 120  # beyond ten years a backlog is future revenue, not production that carries the seller

# buyer-side survival mechanism by the seller's stage (rows of survival_factors.csv)
BUYER_SURVIVAL = {"model": "S01", "cloud": "S03", "datacenter_host": "S04", "systems": "S05", "chip_design": "S06",
                  "memory": "S07", "foundry": "S08", "lithography": "S09", "data_services": "S10",
                  "application": "S11", "equipment": "S16", "power_cooling": "S17", "materials": "S18"}
# row of recovery_times.csv used when the buyer already buys from another seller of the same stage: it shifts volume to
# that seller
SHIFT = "R11"
# the four scenarios of the stress test, by key, with the description written to the results
SCENARIOS = {
    "openai_default": "OpenAI stops paying: every seller of OpenAI loses it",
    "tsmc_halt": "TSMC stops: every buyer of TSMC loses it",
    "asml_refused": "ASML license refused: every buyer of ASML loses it",
    "us_cloud_cut_eu": "US cloud cut for European clients",
}


def load() -> dict[str, pd.DataFrame]:
    """Read the dataset's nodes and flows and the tables of ``data/dependence``.

    Returns
    -------
    dict[str, pandas.DataFrame]
        The tables by key: ``nodes`` (``data/nodes.csv``), ``flows`` (``data/flows_companies.csv``), and from
        ``data/dependence/``: ``stages`` (``stages.csv``, the stage of each node), ``rec`` (``recovery_times.csv``,
        buyer-side recovery times in days), ``srec`` (``seller_recovery_times.csv``, seller-side recovery times in
        days), ``surv`` (``survival_factors.csv``, survival times in days), ``vend`` (``vendor_survival.csv``, the
        survival read from SEC filings, in months) and ``alloc`` (``backlog_allocation.csv``, each client's share of a
        seller's backlog, in billions of US dollars).
    """
    return {
        "nodes": pd.read_csv(DATA / "nodes.csv"),
        "flows": pd.read_csv(DATA / "flows_companies.csv"),
        "stages": pd.read_csv(DEP / "stages.csv"),
        "rec": pd.read_csv(DEP / "recovery_times.csv"),
        "srec": pd.read_csv(DEP / "seller_recovery_times.csv"),
        "surv": pd.read_csv(DEP / "survival_factors.csv"),
        "vend": pd.read_csv(DEP / "vendor_survival.csv"),
        "alloc": pd.read_csv(DEP / "backlog_allocation.csv"),
    }


def relations(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """List the current purchase relations of the dataset, one row per (buyer, seller) pair.

    A pair is kept when at least one flow between the two companies is a purchase, is current, and links two different
    companies. Amounts are not kept: they only select the relations.

    Parameters
    ----------
    t : dict[str, pandas.DataFrame]
        The tables returned by ``load``; reads ``flows``, ``stages`` and ``nodes``.

    Returns
    -------
    pandas.DataFrame
        Columns ``buyer``, ``seller``, ``seller_stage``, ``buyer_stage``, ``buyer_region`` and ``seller_region``, sorted
        by buyer then seller, with a fresh index.
    """
    f = t["flows"]
    # keep current purchases between two different companies; ``current`` is compared as text so a boolean and the
    # string "True" read the same
    f = f[(f["kind"] == "purchase") & (f["current"].astype(str) == "True") & (f["source"] != f["target"])]
    # several flows between the same pair count as one relation; the source pays, so it is the buyer, and the target is
    # the seller
    r = f[["source", "target"]].drop_duplicates().rename(columns={"source": "buyer", "target": "seller"})
    # attach each side's stage (from stages.csv) and region (from nodes.csv)
    stage = t["stages"].set_index("node")["stage"]
    region = t["nodes"].set_index("id")["region"]
    r["seller_stage"] = r["seller"].map(stage)
    r["buyer_stage"] = r["buyer"].map(stage)
    r["buyer_region"] = r["buyer"].map(region)
    r["seller_region"] = r["seller"].map(region)
    return r.sort_values(["buyer", "seller"]).reset_index(drop=True)


def _tri(rng, lo, mid, hi, n):
    """Draw durations from a triangular law, or repeat the middle value when the range is empty.

    Parameters
    ----------
    rng : numpy.random.Generator
        The generator to draw from.
    lo : float
        Lowest duration, in days.
    mid : float
        Most likely duration (the mode of the law), in days.
    hi : float
        Highest duration, in days.
    n : int
        Number of draws.

    Returns
    -------
    numpy.ndarray
        ``n`` durations in days; all equal to ``mid`` when ``hi`` is not above ``lo``, and no number is taken from
        ``rng`` in that case.
    """
    # an empty range (hi not above lo) has no spread: every draw is the middle value, and the generator is left
    # untouched
    return rng.triangular(lo, mid, hi, n) if hi > lo else np.full(n, float(mid))


def _logu(rng, lo, hi, n):
    """Draw durations from a log-uniform law, or repeat the low value when the range is empty.

    The logarithm of the duration is uniform between ``log(lo)`` and ``log(hi)``, so every order of magnitude between
    the two bounds gets the same weight.

    Parameters
    ----------
    rng : numpy.random.Generator
        The generator to draw from.
    lo : float
        Lowest duration, in days; must be above zero.
    hi : float
        Highest duration, in days.
    n : int
        Number of draws.

    Returns
    -------
    numpy.ndarray
        ``n`` durations in days; all equal to ``lo`` when ``hi`` is not above ``lo``, and no number is taken from
        ``rng`` in that case.
    """
    # uniform on the logarithm: every order of magnitude between lo and hi weighs the same; an empty range repeats lo
    return np.exp(rng.uniform(np.log(lo), np.log(hi), n)) if hi > lo else np.full(n, float(lo))


def _rng(key: str) -> np.random.Generator:
    """Build the random generator of one relation and direction.

    The generator is seeded by ``RNG_SEED`` and the CRC-32 checksum of ``key``, so each relation and direction draws
    from its own stream: two runs give the same draws, and a change to one relation leaves the others' draws as they
    were.

    Parameters
    ----------
    key : str
        The key of the relation and direction, such as ``"buyer>seller|buyer"``.

    Returns
    -------
    numpy.random.Generator
        A generator seeded by ``[RNG_SEED, crc32(key)]``.
    """
    # crc32 turns the key into a stable integer (Python's hash() changes from one run to the next)
    return np.random.default_rng([RNG_SEED, zlib.crc32(key.encode())])


def draws(t: dict[str, pd.DataFrame], r: pd.DataFrame, cut: set[tuple[str, str]] | None = None,
          allocation: str = "hierarchy") -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """Draw the two durations and their ratio for both directions of every relation.

    For each relation, two rows are built. In the first (``buyer_on_seller``), the buyer depends on its seller: its
    recovery time comes from the seller's stage, or from the row ``SHIFT`` (shifting volume to another seller of the
    same stage already in use, never longer than the stage's own time) when such a seller exists; its survival time
    comes from the row of ``BUYER_SURVIVAL`` for that stage. In the second (``seller_on_client``), the seller depends on
    its client: its recovery time comes from ``seller_recovery_times.csv``; its survival time is read from its SEC
    filings when ``vendor_survival.csv`` covers it (low bound, its cash in months of expenses; high bound, that cash
    plus the backlog its other clients keep, capped at ``BACKLOG_CAP_MONTHS``), else from the class of its client count
    (``V01`` for no other client, ``V02`` for one or two, ``V03`` above). Every survival time is at least one day.
    Recovery times follow a triangular law on low/mid/high, survival times a log-uniform law between low and high,
    ``N_DRAWS`` draws each.

    Parameters
    ----------
    t : dict[str, pandas.DataFrame]
        The tables returned by ``load``.
    r : pandas.DataFrame
        The relations returned by ``relations``.
    cut : set[tuple[str, str]] or None, optional
        A set of (buyer, seller) pairs cut together. When given, only those relations are drawn, a seller cut at the
        same time no longer counts as an alternative for its buyers, and every client of a seller cut at the same time
        leaves with its share of the backlog. Default ``None``: every relation is drawn, one at a time.
    allocation : str, optional
        How the lost client's share of a covered seller's backlog is set: ``"hierarchy"`` (default) reads it from
        ``backlog_allocation.csv``; ``"equal"`` gives an equal share to each client of the dataset, the former
        assumption, kept for the sensitivity test.

    Returns
    -------
    d : pandas.DataFrame
        One row per relation and direction: ``dependant``, ``holder``, ``direction``, ``stage``, both regions,
        ``alternatives``, the rows of the input tables used (``recovery_row``, ``survival_row``), ``allocation_rule``,
        the raw draws in the private columns ``_tr`` and ``_ts`` (days), ``key``, the medians ``t_recovery_p50_days``
        and ``t_survival_p50_days``, the ratio's quantiles ``ratio_p10``, ``ratio_p50`` and ``ratio_p90``,
        ``order_of_magnitude`` (the floor of ``log10`` of the median ratio), ``deprivation_p50_days`` (median recovery
        minus median survival, at least zero) and ``share_draws_recovery_exceeds_survival``.
    ratios : dict[str, numpy.ndarray]
        The ``N_DRAWS`` draws of the ratio ``T_recovery / T_survival``, by key.
    """
    # relations still in place: all of them when nothing is cut, else those outside the cut
    live = r if cut is None else r[[(b, s) not in cut for b, s in zip(r["buyer"], r["seller"])]]
    # lookup tables: buyer-side recovery rows by id and by stage, seller-side recovery by stage, survival rows by id
    # (all in days), and the sellers whose survival is read from their SEC filings (in months)
    rec = t["rec"].set_index("id")
    rec_stage = t["rec"][t["rec"]["scope"] == "stage"].set_index("stage")
    srec = t["srec"].set_index("stage")
    surv = t["surv"].set_index("id")
    vend = t["vend"][t["vend"]["covered"] == "yes"].set_index("vendor")
    # alternatives: how many sellers of each stage a buyer still uses, and how many clients each seller still has
    sellers_by_buyer_stage = live.groupby(["buyer", "seller_stage"])["seller"].nunique()
    clients_by_seller = live.groupby("seller")["buyer"].nunique()
    # relations to draw: every one, or only the cut ones
    todo = r if cut is None else r[[(b, s) in cut for b, s in zip(r["buyer"], r["seller"])]]
    # backlog each (buyer, seller) pair takes away when cut, billions of US dollars, and the rule that set it
    lost = t["alloc"].set_index(["buyer", "seller"])["lost_backlog_bn"]
    rule = t["alloc"].set_index(["buyer", "seller"])["allocation_rule"]
    rows, ratios = [], {}
    for x in todo.itertuples(index=False):
        # buyer depends on its seller
        # recovery: the stage's own time to restore the service, in days (low, mid, high)
        st = rec_stage.loc[x.seller_stage]
        # without a cut, ``live`` still holds this relation, so the seller itself is taken out of the count; with a cut,
        # it is already gone from ``live``
        alt = int(sellers_by_buyer_stage.get((x.buyer, x.seller_stage), 0)) - (1 if cut is None else 0)
        if alt > 0:  # another seller of the same stage is already in use: shift volume, never longer than the stage
            sh = rec.loc[SHIFT]
            lo, mid, hi = (min(sh[c], st[c]) for c in
                           ("t_recovery_low_days", "t_recovery_mid_days", "t_recovery_high_days"))
            rkey = SHIFT
        else:
            lo, mid, hi = st["t_recovery_low_days"], st["t_recovery_mid_days"], st["t_recovery_high_days"]
            rkey = st["id"]
        # survival: how long the buyer keeps operating once the cut is decided, set by the seller's stage, in days
        skey = BUYER_SURVIVAL[x.seller_stage]
        s = surv.loc[skey]
        key = f"{x.buyer}>{x.seller}|buyer"
        rng = _rng(key)
        # one generator per relation and direction draws recovery first, then survival; survival is never below one day,
        # the resolution
        tr = _tri(rng, lo, mid, hi, N_DRAWS)
        ts = np.maximum(_logu(rng, s["t_survival_low_days"], s["t_survival_high_days"], N_DRAWS), 1.0)
        ratios[key] = tr / ts
        rows.append({"dependant": x.buyer, "holder": x.seller, "direction": "buyer_on_seller", "stage": x.seller_stage,
                         "dependant_region": x.buyer_region, "holder_region": x.seller_region, "alternatives": alt,
                         "recovery_row": rkey, "survival_row": skey, "allocation_rule": "", "_tr": tr, "_ts": ts, "key": key})
        # seller depends on its client
        # the seller's other clients: as for ``alt``, the relation itself is taken out only when nothing is cut
        others = int(clients_by_seller.get(x.seller, 0)) - (1 if cut is None else 0)
        q = srec.loc[x.seller_stage]
        key = f"{x.buyer}>{x.seller}|seller"
        rng = _rng(key)
        # recovery: time to replace the lost demand or to reduce capacity, in days, by the seller's stage
        tr = _tri(rng, q["t_recovery_low_days"], q["t_recovery_mid_days"], q["t_recovery_high_days"], N_DRAWS)
        # survival read from the seller's SEC filings: low bound, its cash in months of expenses; high bound, that cash
        # plus the backlog its other clients keep, in months of revenue
        if x.seller in vend.index:
            v = vend.loc[x.seller]
            skey = f"vendor:{x.seller}"
            # at least one day: a seller with no cash of its own in the filing (Galaxy's data-center segment) still runs
            # the day it is cut
            lo = max(v["cash_months"], 1 / DAYS_PER_MONTH)
            if allocation == "equal":
                # former assumption: each client of the dataset holds an equal share of the backlog, so the others keep
                # others / (others + 1) of it, in months
                kept = v["backlog_months"] * others / (others + 1)
                arule = "equal"
            else:  # every client of this seller cut at the same time leaves with its share
                gone = [(x.buyer, x.seller)] if cut is None else [(b, x.seller) for b, s in cut if s == x.seller]
                # backlog left once the clients cut take their share (billions of US dollars, never below zero), divided
                # by monthly revenue to get months
                kept = max(v["backlog_bn"] - sum(lost.get(g, 0.0) for g in gone), 0.0) / v["monthly_revenue_bn"]
                arule = rule.get((x.buyer, x.seller), "equal")
            # cap at ten years: beyond that, a backlog is future revenue rather than production that keeps the seller
            # running
            hi = min(lo + kept, BACKLOG_CAP_MONTHS)
            # months to days; max(hi, lo) keeps the range valid when the cap is below the cash alone; at least one day
            ts = np.maximum(_logu(rng, lo * DAYS_PER_MONTH, max(hi, lo) * DAYS_PER_MONTH, N_DRAWS), 1.0)
        else:
            # no filing read: the class of its client count sets the survival (V01 no other client, V02 one or two, V03
            # three or more)
            skey = "V01" if others == 0 else "V02" if others <= 2 else "V03"
            arule = ""
            s = surv.loc[skey]
            ts = np.maximum(_logu(rng, s["t_survival_low_days"], s["t_survival_high_days"], N_DRAWS), 1.0)
        ratios[key] = tr / ts
        rows.append({"dependant": x.seller, "holder": x.buyer, "direction": "seller_on_client", "stage": x.seller_stage,
                         "dependant_region": x.seller_region, "holder_region": x.buyer_region, "alternatives": others,
                         "recovery_row": f"seller:{x.seller_stage}", "survival_row": skey, "allocation_rule": arule,
                         "_tr": tr, "_ts": ts, "key": key})
    # statistics of each row's draws: medians in days, quantiles of the ratio, order of magnitude, deprivation, share of
    # draws exposed
    d = pd.DataFrame(rows)
    q = lambda col, p: d[col].map(lambda a: float(np.percentile(a, p)))
    d["t_recovery_p50_days"] = q("_tr", 50)
    d["t_survival_p50_days"] = q("_ts", 50)
    rr = d["key"].map(ratios)
    for p in (10, 50, 90):
        d[f"ratio_p{p}"] = rr.map(lambda a, p=p: float(np.percentile(a, p)))
    # order of magnitude: floor of log10, so 0 means a ratio between 1 and 10, -1 between 0.1 and 1
    d["order_of_magnitude"] = np.floor(np.log10(d["ratio_p50"])).astype(int)
    # deprivation: days without the service, median recovery minus median survival, zero when survival lasts longer
    d["deprivation_p50_days"] = np.maximum(d["_tr"].map(np.median) - d["_ts"].map(np.median), 0.0)
    # share of draws in which recovery takes longer than survival (the Simchi-Levi test, draw by draw)
    d["share_draws_recovery_exceeds_survival"] = d.apply(lambda z: float(np.mean(z["_tr"] > z["_ts"])), axis=1)
    return d, ratios


def stress(t: dict[str, pd.DataFrame], r: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    """Run the four scenarios of the stress test.

    Each scenario cuts its relations together and draws them again with the alternatives that remain, then reads them
    with the Simchi-Levi test: a dependant is exposed when its recovery takes longer than its survival. The relation by
    relation detail is written to ``results/dependence/stress_relations.csv``.

    Parameters
    ----------
    t : dict[str, pandas.DataFrame]
        The tables returned by ``load``.
    r : pandas.DataFrame
        The relations returned by ``relations``.
    d : pandas.DataFrame
        The draws of every relation, as returned by ``draws`` without a cut; selects the relations each scenario cuts.

    Returns
    -------
    pandas.DataFrame
        One row per scenario of ``SCENARIOS``: ``scenario``, ``description``, ``relations_cut``, ``dependants``,
        ``exposed_p50`` (median recovery above median survival), ``exposed_in_90pct_draws``, the median, minimum and
        maximum of the median ratio, and ``deprivation_p50_median_days``; the ratio columns are ``None`` when the
        scenario cuts no relation.
    """
    # rows of ``d`` each scenario cuts: OpenAI's sellers on their client, the buyers of TSMC and of ASML on their
    # seller, and European buyers on a US cloud
    pick = {
        "openai_default": (d["direction"] == "seller_on_client") & (d["holder"] == "openai"),
        "tsmc_halt": (d["direction"] == "buyer_on_seller") & (d["holder"] == "tsmc"),
        "asml_refused": (d["direction"] == "buyer_on_seller") & (d["holder"] == "asml"),
        "us_cloud_cut_eu": (d["direction"] == "buyer_on_seller") & (d["stage"] == "cloud")
                           & (d["holder_region"] == "usa") & (d["dependant_region"] == "europe"),
    }
    out, detail = [], []
    for name, m in pick.items():
        # keys read "buyer>seller|direction": recover the (buyer, seller) pairs cut together
        cut = {tuple(k.split("|")[0].split(">")) for k in d.loc[m, "key"]}
        # draw the cut relations again, with only the alternatives left once they are all gone, and keep the direction
        # the scenario reads
        s, _ = draws(t, r, cut)
        s = s[s["key"].isin(set(d.loc[m, "key"]))]
        detail.append(s.assign(scenario=name)[["scenario", "dependant", "holder", "direction", "stage",
                                                "alternatives", "t_survival_p50_days", "t_recovery_p50_days",
                                                "ratio_p50", "deprivation_p50_days"]])
        out.append({
            "scenario": name, "description": SCENARIOS[name], "relations_cut": len(s),
            "dependants": ", ".join(sorted(s["dependant"].unique())),
            # exposed: median recovery longer than median survival; the stricter count asks for at least 90 % of the
            # draws
            "exposed_p50": int((s["t_recovery_p50_days"] > s["t_survival_p50_days"]).sum()),
            "exposed_in_90pct_draws": int((s["share_draws_recovery_exceeds_survival"] >= 0.9).sum()),
            "ratio_p50_median": float(s["ratio_p50"].median()) if len(s) else None,
            "ratio_p50_min": float(s["ratio_p50"].min()) if len(s) else None,
            "ratio_p50_max": float(s["ratio_p50"].max()) if len(s) else None,
            "deprivation_p50_median_days": float(s["deprivation_p50_days"].median()) if len(s) else None,
        })
    # relation by relation detail, read by the stress figure and by csai.cascade
    pd.concat(detail).round(3).to_csv(OUT / "stress_relations.csv", index=False, float_format="%.12g")
    return pd.DataFrame(out)


def sensitivity(t: dict[str, pd.DataFrame], r: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    """Compare the two ways of sharing a lost client's backlog, seller by seller.

    The seller-side relations of the sellers covered by ``vendor_survival.csv`` are drawn again with the former equal
    share. For each seller, the table gives the relations whose median ratio is above 1 and the median ratio under both
    allocations.

    Parameters
    ----------
    t : dict[str, pandas.DataFrame]
        The tables returned by ``load``.
    r : pandas.DataFrame
        The relations returned by ``relations``.
    d : pandas.DataFrame
        The draws of every relation under the ``"hierarchy"`` allocation, as returned by ``draws``.

    Returns
    -------
    pandas.DataFrame
        One row per covered seller: ``seller``, ``relations``, then for each allocation (suffix ``_hierarchy`` or
        ``_equal``) ``above_1``, ``ratio_p50_median`` and ``t_survival_p50_median_days`` (days), and the number of its
        relations under each allocation rule (``rule_contract``, ``rule_revenue_share``, ``rule_equal``); rounded to
        three decimals.
    """
    # the same draws under the former equal share of the backlog
    e, _ = draws(t, r, allocation="equal")
    # only the sellers covered by vendor_survival.csv have a backlog to share
    cov = set(t["vend"].loc[t["vend"]["covered"] == "yes", "vendor"])
    out = []
    for name, x in (("hierarchy", d), ("equal", e)):
        x = x[(x["direction"] == "seller_on_client") & x["dependant"].isin(cov)]
        out.append(x.assign(allocation=name))
    x = pd.concat(out)
    # per seller and allocation: relations, relations whose median ratio is above 1, median ratio, median survival in
    # days
    g = (x.groupby(["dependant", "allocation"])
         .agg(relations=("ratio_p50", "size"), above_1=("ratio_p50", lambda a: int((a > 1).sum())),
              ratio_p50_median=("ratio_p50", "median"), t_survival_p50_median_days=("t_survival_p50_days", "median"))
         .unstack("allocation"))
    # flatten the two-level columns into names such as above_1_hierarchy; the relation count is the same under both
    # allocations, so one copy is kept
    g.columns = [f"{a}_{b}" for a, b in g.columns]
    g = g.drop(columns="relations_equal").rename(columns={"relations_hierarchy": "relations"}).reset_index()
    # how many of each seller's relations each allocation rule set
    rules = (d[d["direction"] == "seller_on_client"].groupby(["dependant", "allocation_rule"]).size()
             .unstack(fill_value=0))
    g = g.merge(rules.reindex(columns=["contract", "revenue_share", "equal"], fill_value=0).reset_index(), how="left",
                on="dependant").rename(columns={"dependant": "seller", "contract": "rule_contract",
                                                "revenue_share": "rule_revenue_share", "equal": "rule_equal"})
    return g.round(3)


def main() -> None:
    """Compute every dependence ratio and write the results.

    Writes ``results/dependence/ratios_by_relation.csv``, ``relations_by_order_of_magnitude.csv``,
    ``ratios_by_stage.csv``, ``european_dependants.csv``, ``stress_test.csv``, ``stress_relations.csv`` (through
    ``stress``) and ``allocation_sensitivity.csv``, then the summary ``results/dependence.json`` (durations in days, no
    aggregate in dollars), and prints the headline counts, the sensitivity table and the stress test.
    """
    t = load()
    r = relations(t)
    # every relation, both directions, each drawn alone (nothing cut)
    d, _ = draws(t, r)
    osh.make_directory(OUT)
    # leave out the raw draws (columns starting with _) and the internal key
    keep = [c for c in d.columns if not c.startswith("_") and c != "key"]
    d[keep].round(3).to_csv(OUT / "ratios_by_relation.csv", index=False, float_format="%.12g")
    # relations by order of magnitude of their median ratio; every order between the lowest and the highest is a column,
    # empty ones at 0
    mag = (d.groupby(["direction", "order_of_magnitude"]).size().unstack(fill_value=0)
           .reindex(columns=range(int(d["order_of_magnitude"].min()), int(d["order_of_magnitude"].max()) + 1),
                    fill_value=0))
    mag.to_csv(OUT / "relations_by_order_of_magnitude.csv", float_format="%.12g")
    # by stage: a relation counts as exposed when recovery exceeds survival in at least half of its draws
    by_stage = (d.groupby(["direction", "stage"])
                .agg(relations=("ratio_p50", "size"), ratio_p50_median=("ratio_p50", "median"),
                     t_recovery_p50_median_days=("t_recovery_p50_days", "median"),
                     t_survival_p50_median_days=("t_survival_p50_days", "median"),
                     exposed=("share_draws_recovery_exceeds_survival", lambda a: int((a >= 0.5).sum())))
                .reset_index().round(3))
    by_stage.to_csv(OUT / "ratios_by_stage.csv", index=False, float_format="%.12g")
    # European dependants, by the region of the company they depend on
    eu = d[(d["dependant_region"] == "europe")]
    by_eu = (eu.groupby(["direction", "holder_region"])
             .agg(relations=("ratio_p50", "size"), ratio_p50_median=("ratio_p50", "median"))
             .reset_index().round(3))
    by_eu.to_csv(OUT / "european_dependants.csv", index=False, float_format="%.12g")
    st = stress(t, r, d)
    st.round(3).to_csv(OUT / "stress_test.csv", index=False, float_format="%.12g")
    sens = sensitivity(t, r, d)
    sens.to_csv(OUT / "allocation_sensitivity.csv", index=False, float_format="%.12g")
    # headline counts of results/dependence.json; exposed means median recovery longer than median survival
    summary = {
        "relations": len(r),
        "rows_both_directions": len(d),
        "exposed_buyers_on_sellers": int(((d["direction"] == "buyer_on_seller")
                                       & (d["t_recovery_p50_days"] > d["t_survival_p50_days"])).sum()),
        "exposed_sellers_on_clients": int(((d["direction"] == "seller_on_client")
                                        & (d["t_recovery_p50_days"] > d["t_survival_p50_days"])).sum()),
        "orders_of_magnitude": {k: {str(c): int(v) for c, v in row.items()} for k, row in mag.iterrows()},
        "stress_test": json.loads(st.to_json(orient="records")),
        "backlog_allocation": {k: int(v) for k, v in t["alloc"]["allocation_rule"].value_counts().items()},
        "allocation_sensitivity": {
            "seller_relations": int(sens["relations"].sum()),
            "above_1_hierarchy": int(sens["above_1_hierarchy"].sum()), "above_1_equal": int(sens["above_1_equal"].sum())},
        "seed": RNG_SEED, "draws": N_DRAWS,
        "unit_note": "durations in days; no aggregate in dollars",
    }
    (ROOT / "results" / "dependence.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8")
    logger.info(json.dumps({k: summary[k] for k in ("relations", "rows_both_directions", "exposed_buyers_on_sellers",
                                                 "exposed_sellers_on_clients", "orders_of_magnitude")}, indent=1))
    logger.info(sens.to_string())
    logger.info(st[["scenario", "relations_cut", "exposed_p50", "ratio_p50_median", "ratio_p50_min", "ratio_p50_max",
                 "deprivation_p50_median_days"]].to_string())


if __name__ == "__main__":
    init_logging()
    main()
