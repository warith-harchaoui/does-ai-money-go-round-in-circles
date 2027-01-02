"""The default cascade: what happens, in dollars, when an AI lab stops paying the promises it signed.

Steve Eisman's reading of the chain, written as a simulation. A lab stops paying (or pays half); each seller loses the
yearly part of that lab's promises; a seller whose cash and operating cash flow no longer cover its own commitments
over the horizon fails, stops paying its own suppliers, and its debt defaults; its suppliers are then tested in turn,
until no new failure appears. This is a measure of concentration and debt, in money; it is a different notion from the
dependence ratio of ``csai.dependence``, which compares two durations, and reads none of its tables except, for a side
by side table, its stress test.

Run ``python -m csai.cascade`` from the repository root (``make cascade``). Reads ``data/flows_companies.csv``,
``data/nodes.csv``, ``data/debt/`` (through ``csai.debt``), ``data/cascade/finances.csv`` and
``data/dependence/backlog_allocation.csv``; writes ``results/cascade/`` and ``results/cascade.json``.

The test, for a seller ``v`` over a horizon of ``h`` years (1 or 2), every amount in billions of US dollars:

    cover = liquidity + h * k * OCF                  # what it holds and what its current business brings in
            - h * m * current_lost_net               # the cash margin of the sales it loses today
            - h * s * firm_purchases * (1 - cancel)  # the purchases it promised its suppliers for those promises
            - due(h) * (1 - refi)                    # the principal falling due that the market does not roll over
            - guarantees                             # what it pays under a guarantee of a failed borrower
            + raise * value * refi                   # new money the market still lends it or buys from it
            + prepay * (1 - share)                   # prepayments announced for the coming quarter, by the buyers still paying

``lost`` is the yearly value of the promises of the failed or half-paying buyers: a one-off promise spread over its
published duration or up to its published end date (``csai.nature``), five years otherwise (a draw between three and seven), plus its yearly amount. Most of it is future
revenue, which the current cash flow does not hold: losing it hurts through the purchases already promised to serve it
and through the market's refusal to roll the debt over, both counted below, not through today's cash. ``current_lost``
is the part of today's revenue that leaves with the failed buyers: for a seller whose filed backlog is split client by
client (``data/dependence/backlog_allocation.csv``, read the same way as by ``csai.dependence``), their share of the
backlog applied to its revenue; for the other sellers, a share of ``lost`` (a draw between 0 and 50 %), bounded by the
revenue. ``current_lost_net`` takes away the part let again to someone else after a delay. ``m`` is the seller's cash
margin, operating cash flow over revenue (bounded between 10 and 90 %): a lost dollar of sales takes away its margin,
the costs of delivering it go with it. ``s`` is the share of the seller's yearly promises received that the failed
buyers held: the part of its own firm purchases (status ``active``) made to serve them is left stranded. ``value`` is
its market value or last valuation (``nodes.csv``) and ``raise`` the share of it the market would lend or buy in new
shares within the horizon when open (a draw between 0 and 20 %), scaled by the same roll-over lever: an open market
lends to a large group whose cushion falls short for a year, a closed one does not. ``prepay`` is the amount of customer prepayments the company announced for the coming quarter (``finances.csv``, CoreWeave only), kept for the buyers that still pay. ``v`` fails when ``cover < 0``; the
failure is counted as caused by the shock only when the same draw, without the shock and with every maturity rolled
over, does not fail. Companies with published accounts (``finances.csv``: filed with the SEC, or elsewhere for Al
Moammar, Larsen & Toubro and Datasection) take that test. The compute companies without published accounts (``DATASET_ONLY``) fail when the failed buyers hold at least half of the yearly promises they receive
(a draw between 40 and 60 %): a rule on concentration, stated as such. Every other company (large groups whose
accounts are not in ``finances.csv``, users) loses revenue and is not tested.

Assumptions without a source, each drawn in a range and each also run at its ends (``sensitivity.csv``): the duration of
a promise whose duration is not published, the share of a lost promise already in today's revenue (sellers without a
split backlog), the share of lost revenue re-let and its delay, the part of the operating cash flow that recurs
(customer prepayments inflate it), the cancellable part of stranded purchases, the payout of a guarantee within the
horizon, the new money an open market provides, the maturity of an instrument whose maturity is not published, the
useful life of a GPU taken as collateral. The roll-over of maturities is not drawn: it is the scenario's lever, at
100 %, 50 % and 0 %.

Broadcom's residual value guarantees of the racks leased to Anthropic are called, per its 10-K (Note 14), when the
lessee defaults, for the gap between part of the lease still owed and what the racks fetch. The central reading
(``started``) counts only the leases already commenced at the study date: a lessee that stops paying is delivered no
further racks, so no new lease commences. The drawn share ``payout`` of the exposure paid within the horizon (0 to
100 %) stands for the resale value the gap takes away, since no resale price of the racks is published. Three variants
rerun the scenarios where Anthropic stops paying, with the same draws: the exposure raised to the study date along the
filed schedule (``to_date``), what the guarantees expose at the end of the horizon if every scheduled rack is delivered
(``filed``, the high case), then no call within the horizon (``none``), written to ``guarantee_variants.csv`` and
``guarantee_variants_scenarios.csv``.

The debt in default counts the companies the shock brings down, the labs of the shock left out. The debt of the
vehicles backed by those labs is given apart, then added for a total: the off-balance project companies that no one
but a lab that stops paying repays. ``data/debt/vehicle_rents.csv`` gives the share of each loan that counts, under the
same deliveries as the guarantees: nothing where a company still standing pays the rent in the lab's place (Google for
the Hubbard campus), only the money already released where the lenders release it as the racks arrive, nothing for racks
not yet delivered. The campuses Oracle leases for OpenAI stay out: Oracle owes their rent, whether OpenAI pays or not.
When Oracle fails, its own debt in default holds them.

No threshold on the results, no verdict: every output is a share of draws or a quantile.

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
from collections import Counter
from pathlib import Path

import numpy as np
import os_helper as osh
import pandas as pd

from . import debt as dbt
from . import nature
from .conventions import STUDY_DATE, init_logging

logger = logging.getLogger(__name__)

# repository root: this file is src/csai/cascade.py, two levels below it
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "results" / "cascade"
# fixed seed (a date, 10 December 2026), so two runs write the same files
RNG_SEED = 20261210
# Monte Carlo draws for each scenario, horizon and roll-over level
N_DRAWS = 1000
# the study date as a decimal year, the convention of the maturity schedules below
T0 = pd.Timestamp(STUDY_DATE).year + pd.Timestamp(STUDY_DATE).dayofyear / 365.25
# horizons of the test, in years from T0
HORIZONS = (1, 2)
REFI = (1.0, 0.5, 0.0)       # share of the principal falling due that the market rolls over, once hit
# the two labs whose default the scenarios simulate
LABS = ("openai", "anthropic")
# scenario -> {lab: share of its promises it stops paying}; in openai_half, OpenAI pays half and does not fail
SCENARIOS = {"openai": {"openai": 1.0}, "anthropic": {"anthropic": 1.0},
             "both": {"openai": 1.0, "anthropic": 1.0}, "openai_half": {"openai": 0.5}}
CHIPMAKERS = ("nvidia", "amd", "broadcom")   # the chip designers that file with the SEC
# compute companies without published accounts: tested by the concentration rule (``theta``), not by their cash
DATASET_ONLY = ("nscale", "fluidstack", "lambda", "crusoe", "tensorwave", "vultr", "together", "hut8", "cerebras",
                "volta", "start_campus", "yotta")
# the layers of the dataset, with their French and English labels; the finance layer has no group, since a fund sells
# nothing and so loses no revenue in a cascade
GROUPS = {"hardware": "matériel / hardware", "compute": "calcul / compute", "models": "modèles / models",
          "uses": "usages / uses"}
# ranges of the assumptions without a source: (low, central, high)
ASSUME = {
    "years": (3.0, 5.0, 7.0),        # duration of a one-off promise whose duration is not published
    "relet": (0.0, 0.25, 0.5),       # share of the lost revenue let again to someone else
    "delay": (0.5, 1.0, 1.5),        # years before the re-let capacity pays
    "k": (0.5, 0.75, 1.0),           # share of the operating cash flow that recurs
    "cancel": (0.0, 0.25, 0.5),      # share of firm purchases the seller cancels
    "current": (0.0, 0.25, 0.5),     # share of a lost promise already in today's revenue, sellers without allocation
    "payout": (0.0, 0.5, 1.0),       # share of a guarantee paid within the horizon
    "raise": (0.0, 0.1, 0.2),        # share of its value an open market lends or buys in new shares
    "theta": (0.4, 0.5, 0.6),        # share of promises held by failed buyers that sinks a company without accounts
    "life": (3.0, 4.5, 6.0),         # useful life of a GPU taken as collateral, years
}
# The instrument of data/debt/instruments.csv that the guarantee variants move: Broadcom's residual value guarantees
# (RVG) of the racks leased to Anthropic (D148, D362). Its 10-K (Note 14) calls them on a lease default, for 72.5 % or
# 85 % of the lease still owed less what the racks fetch on re-lease or sale, not at the end of the lease.
RVG = "residual_value_guarantee"
# Readings of the residual value guarantees, the central one first: "started" freezes what each exposes at the exposure
# filed before the study date (reading "started" of guarantee_exposure.csv: only the leases already commenced, the lessee
# defaulting at once and no rack deployed after); "to_date" raises that exposure to the study date along the filed
# schedule; "filed", the high case, counts what each exposes at the end of the horizon, every scheduled rack delivered to
# a lessee that no longer pays; "none" calls none within the horizon (Broadcom assumes the lease, re-lets or resells the
# racks first). The debt of the vehicles that buy the racks follows the same deliveries (data/debt/vehicle_rents.csv).
RVG_READINGS = ("started", "to_date", "filed", "none")
# the scenarios and roll-over levels the variants run: those where Anthropic, the lessee, stops paying, with the
# market open and closed
RVG_SCENARIOS = ("anthropic", "both")
RVG_REFI = (1.0, 0.0)


# --------------------------------------------------------------------------- inputs
def load() -> dict:
    """Read the tables the cascade uses and prepare the promises, the accounts and the debt of every company.

    Returns
    -------
    dict
        ``p`` (pandas.DataFrame): the current purchase promises between two different companies, from
        ``flows_companies.csv``, with ``years_published`` (the published horizon of ``csai.nature``, NaN when none is
        published) and ``firm`` (true when the status is ``active``);
        ``nodes`` (pandas.DataFrame): ``nodes.csv`` indexed by company id;
        ``fin`` (pandas.DataFrame): ``data/cascade/finances.csv`` indexed by company, amounts in billions of US dollars;
        ``ins`` (pandas.DataFrame): the debt instruments of ``csai.debt``, converted to US dollars;
        ``readings`` (pandas.DataFrame): the low, mid and high debt of each borrower, from ``csai.debt``;
        ``sched`` (pandas.DataFrame): ``data/debt/maturities.csv``, the filed maturity schedules;
        ``lenders`` (pandas.DataFrame): ``data/debt/lenders.csv`` indexed by lender id;
        ``alloc`` (dict[tuple[str, str], float]): the backlog each (buyer, seller) pair takes away, billions of US
        dollars, from ``backlog_allocation.csv``;
        ``backlog`` (pandas.Series): the filed backlog of each seller covered by ``vendor_survival.csv``, billions of US
        dollars;
        ``gexp`` (dict): what a guarantee exposes, billions of US dollars, by (debt id, horizon in years), horizon 0 for
        the exposure filed before the study date, and by (debt id, ``"to_date"``) for the exposure at the study date;
        ``rents`` (pandas.DataFrame): ``data/debt/vehicle_rents.csv`` indexed by debt id.

    Raises
    ------
    ValueError
        When a vehicle leased to a lab has no row in ``vehicle_rents.csv``, or a row there has no such vehicle.
    """
    fc = pd.read_csv(DATA / "flows_companies.csv")
    nodes = pd.read_csv(DATA / "nodes.csv").set_index("id")
    fin = pd.read_csv(DATA / "cascade" / "finances.csv").set_index("company")
    # current purchase promises between two different companies: the source (buyer) pays the target (seller)
    p = fc[(fc["kind"] == "purchase") & fc["current"] & (fc["source"] != fc["target"])].copy()
    # duration of a one-off promise when its note publishes it, in years, read once by csai.nature (horizon_years of a
    # published horizon); NaN otherwise
    p["years_published"] = p["flow_id"].map(nature.cascade_years(nature.table(fc))).to_numpy(float)
    # firm promises (status active) are the purchases a supplier of a failed buyer stays bound to
    p["firm"] = p["status"].eq("active")
    p = p.reset_index(drop=True)
    # debt: every instrument in US dollars, the low/mid/high reading of each borrower, the filed maturity schedules and
    # the lenders
    instruments = dbt.load_instruments(dbt.fx_rates())
    readings = dbt.readings(instruments)
    # every vehicle leased to a lab says which share of its loan the lab alone repays, or the table has gone stale
    rents = pd.read_csv(DATA / "debt" / "vehicle_rents.csv").set_index("debt_id")
    leased = set(lab_vehicles(instruments, set(LABS))["debt_id"])
    if leased != set(rents.index):
        raise ValueError(f"data/debt/vehicle_rents.csv and the vehicles leased to the labs differ: {sorted(leased ^ set(rents.index))}")
    sched = pd.read_csv(DATA / "debt" / "maturities.csv")
    lenders = pd.read_csv(DATA / "debt" / "lenders.csv").set_index("lender_id")
    # split of each covered seller's filed backlog among its clients, the same one csai.dependence reads
    alloc = pd.read_csv(DATA / "dependence" / "backlog_allocation.csv")
    vend = pd.read_csv(DATA / "dependence" / "vendor_survival.csv")
    backlog = vend[vend["covered"] == "yes"].set_index("vendor")["backlog_bn"].astype(float)
    # (buyer, seller) -> backlog that leaves with the buyer, billions of US dollars
    alloc = {(b, s): float(x) for b, s, x in zip(alloc["buyer"], alloc["seller"], alloc["lost_backlog_bn"])}
    # what a guarantee exposes at the end of each horizon when the filings give less than its cap (racks not yet
    # delivered, leases not yet commenced): (debt_id, horizon in years) -> billions of US dollars
    gexp = pd.read_csv(DATA / "debt" / "guarantee_exposure.csv")
    gexp = {(d, r if r == "to_date" else int(h)): float(x)
            for d, r, h, x in zip(gexp["debt_id"], gexp["reading"], gexp["horizon_years"], gexp["exposure_bn_usd"])}
    return {"p": p, "nodes": nodes, "fin": fin, "ins": instruments, "readings": readings, "sched": sched, "lenders": lenders,
                "alloc": alloc, "backlog": backlog, "gexp": gexp, "rents": rents}


def principal_due(t: dict, company: str, h: float, unknown_years: float = 5.0) -> float:
    """Compute the principal a company owes between T0 and T0 + h.

    The schedule filed by the company is used when the dataset holds one: each period's principal is spread evenly over
    the period, and the part falling inside the horizon is kept; the open-ended remainder ("thereafter") is spread over
    ``unknown_years`` from the end of the last dated period. Otherwise the counted instruments of ``csai.debt`` are used, each spread evenly between its first maturity and
    one year after its last, or over ``unknown_years`` from T0 when no maturity is known.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``; reads ``sched`` and ``ins``.
    company : str
        The id of the borrower.
    h : float
        The horizon, in years from T0 (the study date, csai.conventions.STUDY_DATE).
    unknown_years : float, optional
        The span, in years from T0, over which an instrument without a known maturity falls due. Default 5.0.

    Returns
    -------
    float
        The principal falling due within the horizon, billions of US dollars.
    """
    # first source: the maturity schedule filed by the company, one row per period
    s = t["sched"][t["sched"]["borrower"] == company]
    if len(s):
        # periods follow each other: each starts where the previous one ended, the first at the schedule's date; dates
        # are decimal years, to compare with T0
        due = 0.0
        as_of = pd.Timestamp(s["as_of"].iloc[0])
        start = as_of.year + (as_of.dayofyear / 365.25)
        for x in s.itertuples():
            if pd.isna(x.period_end):
                # an open-ended period ("thereafter") has no end date: its principal is spread over unknown_years from
                # where the dated periods stop, like an instrument without a known maturity
                end = start + unknown_years
            else:
                e = pd.Timestamp(x.period_end)
                end = e.year + e.dayofyear / 365.25
            # overlap of the period with the horizon; the period's principal is spread evenly over its length
            lo, hi = max(start, T0), min(end, T0 + h)
            if hi > lo and end > start:
                due += x.principal_bn_usd * (hi - lo) / (end - start)
            start = end
        return due
    # fallback: the counted instruments of the company, from csai.debt
    c = t["ins"][t["ins"]["counted"] & (t["ins"]["final_borrower"] == company)]
    due = 0.0
    for x in c.itertuples():
        # mid amount, billions of US dollars; an instrument without an amount counts zero
        amt = x.bn_mid if not np.isnan(x.bn_mid) else 0.0
        first, last = x.maturity_first, x.maturity_last
        # no maturity known: spread over unknown_years from T0
        if np.isnan(last):
            a, b = T0, T0 + unknown_years
        else:
            a = (first if not np.isnan(first) else last)
            # known maturities: spread from the first maturity to the end of the year of the last one
            a, b = min(a, last), last + 1.0
        # part of the spread that falls inside the horizon
        lo, hi = max(a, T0), min(b, T0 + h)
        if hi > lo:
            due += amt * (hi - lo) / (b - a)
    return due


# --------------------------------------------------------------------------- one cascade
def promise_arrays(p: pd.DataFrame) -> dict:
    """Turn the columns of the promises that every valuation reads into arrays, with the donor pools of the undisclosed.

    Parameters
    ----------
    p : pandas.DataFrame
        The promises, ``load()["p"]``.

    Returns
    -------
    dict
        ``stock_low``, ``stock_mid``, ``stock_high`` (one-off amounts), ``yearly_low``, ``yearly_mid``, ``yearly_high``
        (yearly amounts), all in billions of US dollars, and ``years_published`` (years), as float arrays; ``est``, a
        boolean array true for the estimated promises; ``pools``, a list of (undisclosed indices, donor indices) pairs,
        one per pair of layers (seller's layer, buyer's layer) that holds undisclosed promises and at least three
        disclosed ones.
    """
    a = {k: p[k].to_numpy(float) for k in ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid",
                                             "yearly_high", "years_published")}
    # estimated promises (marked ≈ in the dataset) get a wider draw in yearly_values
    a["est"] = (p["proof"] == "estimated").to_numpy()
    disc = p["disclosed"].to_numpy(bool)
    # donors: an undisclosed promise takes the value of a disclosed one between the same pair of layers (seller's layer,
    # buyer's layer), when at least three such donors exist
    pools = []
    for key, idx in p[~disc].groupby(["source_layer", "target_layer"]).groups.items():
        pool = p.index[disc & (p["source_layer"] == key[0]).to_numpy() & (p["target_layer"] == key[1]).to_numpy()]
        if len(pool) >= 3:
            pools.append((np.asarray(idx), np.asarray(pool)))
    a["pools"] = pools
    return a


def yearly_values(arr: dict, rng: np.random.Generator | None) -> np.ndarray:
    """Compute the yearly value of every promise: its one-off part over its duration plus its yearly part.

    With ``rng``, the value is drawn: uniform between the low and high readings (one uniform number per promise, shared
    by the one-off and the yearly part), a duration drawn between three and seven years when none is published, a
    log-normal factor on estimates (90 % of the draws within a factor of two), and each undisclosed promise takes the
    value of a disclosed one drawn from the same pair of layers. Without ``rng``, the central value: headline amount,
    five years when no duration is published, undisclosed promises at zero.

    Parameters
    ----------
    arr : dict
        The arrays returned by ``promise_arrays``.
    rng : numpy.random.Generator or None
        The generator of the draw, or ``None`` for the central value.

    Returns
    -------
    numpy.ndarray
        The yearly value of each promise, billions of US dollars per year, in the order of the rows of ``load()["p"]``.
    """
    lo, mid, hi = arr["stock_low"], arr["stock_mid"], arr["stock_high"]
    ylo, ymid, yhi, pub = arr["yearly_low"], arr["yearly_mid"], arr["yearly_high"], arr["years_published"]
    # central value: headline amount, five years when the duration is not published; nan_to_num sets a missing amount to
    # zero
    if rng is None:
        yrs = np.where(np.isnan(pub), ASSUME["years"][1], pub)
        return np.nan_to_num(mid) / yrs + np.nan_to_num(ymid)
    n = len(lo)
    # one uniform number per promise, shared by the one-off and the yearly part, so both move together between their low
    # and high readings
    u = rng.uniform(size=n)
    # unpublished duration: drawn between three and seven years
    yrs = np.where(np.isnan(pub), rng.uniform(ASSUME["years"][0], ASSUME["years"][2], n), pub)
    st = np.where(hi > lo, lo + u * (hi - lo), mid)
    yy = np.where(yhi > ylo, ylo + u * (yhi - ylo), ymid)
    v = np.nan_to_num(st) / yrs + np.nan_to_num(yy)
    # estimates: a log-normal factor whose 90 % range is a factor of two each way (1.645 is the 95th percentile of the
    # standard normal law)
    v = np.where(arr["est"], v * np.exp(rng.normal(0, np.log(2) / 1.645, n)), v)
    # undisclosed promises: each takes the value of a disclosed one drawn at random from its pool
    for idx, pool in arr["pools"]:
        v[idx] = v[rng.choice(pool, len(idx))]
    return v


def run(ctx: dict, val: np.ndarray, a: dict, shock: dict, h: float, refi: float) -> dict:
    """Run one cascade, round by round, until no new company fails.

    In each round, every seller loses the yearly value of the promises of the companies that no longer pay, times the
    share they no longer pay; each seller hit that has not failed and still pays is tested by ``ctx["test"]``. A company
    that fails stops paying all its promises, and the next round starts.

    Parameters
    ----------
    ctx : dict
        The context returned by ``make_context``; ``ctx["val"]`` must hold ``val``, which the test reads.
    val : numpy.ndarray
        The yearly value of each promise, billions of US dollars per year, from ``yearly_values``.
    a : dict
        One value of each assumption of ``ASSUME``, plus ``unk`` (years), from ``central`` or ``draw_assumptions``.
    shock : dict[str, float]
        Maps a lab to the share of its promises it stops paying (1.0 for all, 0.5 for half); empty for a run without
        shock.
    h : float
        The horizon, in years.
    refi : float
        The share of the principal falling due that the market rolls over, between 0 and 1.

    Returns
    -------
    dict
        ``failed`` (dict[str, tuple[int, str]]): each failed company with its round (0 for a lab that stops paying all)
        and its reason; ``lost`` (dict[str, float]): the yearly revenue lost by each company hit, in the last round,
        billions of US dollars per year; ``half`` (set[str]): the labs that pay part of their promises.
    """
    src, tgt = ctx["src"], ctx["tgt"]
    missing = {k: v for k, v in shock.items()}       # company -> share of its promises no longer paid
    # a lab that stops paying all fails at round 0; a lab paying half keeps paying the rest and is not counted as failed
    failed = {lab: (0, "initial shock") for lab, s in shock.items() if s >= 1.0}
    half = {lab for lab, s in shock.items() if s < 1.0}
    rnd = 0
    # rounds: sum what each seller loses from every company that no longer pays, test each seller hit, add the new
    # failures to the companies that no longer pay, and repeat until a round brings no new failure
    while True:
        rnd += 1
        # yearly value lost by each seller, recomputed from scratch each round, billions of US dollars per year
        lost = Counter()
        for i in np.flatnonzero(np.isin(src, list(missing))):
            lost[tgt[i]] += val[i] * missing[src[i]]
        new = {}
        for v, l in lost.items():
            # already failed, or a lab of the shock: not tested again
            if v in failed or v in missing:
                continue
            reason = ctx["test"](v, l, a, h, refi, missing)
            if reason:
                new[v] = (rnd, reason)
        # no new failure: the cascade has stopped
        if not new:
            return {"failed": failed, "lost": dict(lost), "half": half}
        failed.update(new)
        # a company that fails stops paying all its promises from the next round on
        for v in new:
            missing[v] = 1.0


def guarantee_exposure(t: dict, x, h: int, rvg: str = "started") -> float:
    """Give what one guarantee exposes at the end of a horizon, under one reading of the residual value guarantees.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``; reads ``gexp``.
    x : namedtuple
        A row of ``t["ins"]``, with ``debt_id`` and ``bn_high`` (and ``instrument`` when the table has it).
    h : int
        The horizon, in years.
    rvg : str, optional
        A reading of ``RVG_READINGS``. Default ``"started"``, the central one.

    Returns
    -------
    float
        Billions of US dollars: the row of ``guarantee_exposure.csv`` for the horizon, else the high amount; for a
        residual value guarantee, the exposure filed before the study date under ``"started"`` (the horizon's reading
        when there is none), the exposure at the study date under ``"to_date"`` (the one of ``"started"`` when there is
        none), zero under ``"none"``.
    """
    if rvg not in RVG_READINGS:
        raise ValueError(f"unknown reading of the residual value guarantees: {rvg!r}, expected one of {RVG_READINGS}")
    filed = t["gexp"].get((x.debt_id, h), x.bn_high)
    if getattr(x, "instrument", None) != RVG or rvg == "filed":
        return filed
    if rvg == "none":
        return 0.0
    started = t["gexp"].get((x.debt_id, 0), filed)
    return t["gexp"].get((x.debt_id, "to_date"), started) if rvg == "to_date" else started


def make_context(t: dict, rvg: str = "started") -> dict:
    """Precompute what every cascade reuses: the promise arrays, the accounts, the principal due, the guarantees.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    rvg : str, optional
        The reading of the residual value guarantees, one of ``RVG_READINGS`` (see ``guarantee_exposure``). Default
        ``"started"``, the central one.

    Returns
    -------
    dict
        ``src`` and ``tgt`` (numpy.ndarray): the buyer and the seller of each promise; ``due`` (dict[tuple[str, int,
        float], float]): the principal due by (company, horizon in years, years assumed when no maturity is known),
        billions of US dollars; ``guar`` (list[tuple[str, str, dict[int, float]]]): each active guarantee as (borrower,
        guarantor, amount exposed at the end of each horizon in billions of US dollars: the row of
        ``data/debt/guarantee_exposure.csv``, else the high amount); ``arr``: the arrays of ``promise_arrays``; ``test``: the failure test of
        one seller; ``rvg``: the reading. The caller sets ``ctx["val"]`` (the yearly values of the promises) before any cascade runs.
    """
    if rvg not in RVG_READINGS:
        raise ValueError(f"unknown reading of the residual value guarantees: {rvg!r}, expected one of {RVG_READINGS}")
    p, fin = t["p"], t["fin"]
    src, tgt = p["source"].to_numpy(), p["target"].to_numpy()
    # principal due for every company that is tested or a lab, at every horizon and for each maturity assumed for
    # undated instruments (3, 5 or 7 years), computed once; billions of US dollars
    due = {(c, h, u): principal_due(t, c, h, u) for c in set(fin.index) | set(DATASET_ONLY) | set(LABS)
           for h in HORIZONS for u in (3.0, 5.0, 7.0)}
    # active guarantees: (borrower, guarantor, amount exposed at the end of each horizon in billions of US dollars); the
    # exposure filed for a horizon when there is one, else the high amount; a company guaranteeing itself is left out
    g = t["ins"][(t["ins"]["layer"] == "contingent") & t["ins"]["status"].eq("active")]
    guar = [(x.final_borrower, x.guarantor, {h: guarantee_exposure(t, x, h, rvg) for h in HORIZONS})
            for x in g.itertuples()
            if isinstance(x.guarantor, str) and not np.isnan(x.bn_high) and x.final_borrower != x.guarantor]
    firm_mask = p["firm"].to_numpy()
    alloc, backlog = t["alloc"], t["backlog"]
    # market value or last valuation, billions of US dollars; zero when unknown
    value = t["nodes"]["value_bn_usd"].fillna(0.0).to_dict()
    fins = {c: r for c, r in fin.to_dict("index").items()}
    bl = backlog.to_dict()
    ctx = {"src": src, "tgt": tgt, "due": due, "guar": guar, "arr": promise_arrays(p), "rvg": rvg}

    def test(v, l, a, h, refi, missing):
        """Test whether seller ``v`` fails, and say why.

        A company with published accounts fails when its cover is below zero (see the module docstring for the formula);
        a compute company without published accounts (``DATASET_ONLY``) fails when the failed buyers hold at least
        ``theta`` of the yearly promises it receives; every other company is not tested.

        Parameters
        ----------
        v : str
            The id of the seller tested.
        l : float
            The yearly value of the promises it lost, billions of US dollars per year.
        a : dict
            One value of each assumption of ``ASSUME``, plus ``unk``.
        h : float
            The horizon, in years.
        refi : float
            The share of the principal falling due that the market rolls over, between 0 and 1.
        missing : dict[str, float]
            The companies that no longer pay, each with the share of its promises it no longer pays.

        Returns
        -------
        str or None
            The reason of the failure (the cover in billions of US dollars, or the share of promises the failed buyers
            hold), or ``None`` when the seller holds.
        """
        # yearly values of the current draw, set by the caller before the cascade runs
        val = ctx["val"]
        # share of the seller's yearly promises received that the failed buyers held, at most 1 (zero when it receives
        # none)
        inflow = val[tgt == v].sum()
        share = min(l / inflow, 1.0) if inflow > 0 else 0.0
        if v in fins:
            f = fins[v]
            # cash margin: operating cash flow over revenue, bounded between 10 and 90 %
            m = float(np.clip(f["ocf_bn"] / f["revenue_bn"], 0.1, 0.9))
            # revenue lost today: with a split backlog, the failed buyers' share of the backlog applied to revenue (a
            # lab paying half counts for half); else a drawn share of the promises lost
            if v in bl:
                cur = sum(s * alloc.get((b, v), 0.0) for b, s in missing.items()) / bl[v] * f["revenue_bn"]
            else:
                cur = a["current"] * l
            # never more than the promises lost, nor than the revenue itself
            cur = min(cur, l, f["revenue_bn"])
            # part let again to someone else, which earns only after the delay, over a horizon of h years
            cur_net = cur - a["relet"] * cur * max(0.0, h - a["delay"]) / h
            # the seller's own firm yearly purchases; the share ``share`` of them served the failed buyers
            firm = val[(src == v) & firm_mask].sum()
            # what it pays under its guarantees of borrowers that no longer pay
            paid = sum(b[h] * a["payout"] for fb, gu, b in guar if gu == v and fb in missing)
            # the cover of the module docstring, billions of US dollars: ``k`` is the recurring share of the operating
            # cash flow, ``unk`` the maturity assumed for undated debt
            cover = (f["liquidity_bn"] + h * a["k"] * f["ocf_bn"] - h * m * cur_net
                     - h * share * firm * (1 - a["cancel"]) - ctx["due"][(v, h, a["unk"])] * (1 - refi) - paid
                     + a["raise"] * value.get(v, 0.0) * refi
                     # customer prepayments the company announced for the coming quarter, minus the failed buyers' share
                     # (may overlap the recurring operating cash flow: counting both favours the seller)
                     + (0.0 if pd.isna(f.get("prepay_next_bn")) else float(f["prepay_next_bn"])) * (1 - share))
            if cover < 0:
                return f"cover {cover:.1f} bn < 0"
            return None
        # no published accounts: the concentration rule; any other company is not tested
        if v in DATASET_ONLY and share >= a["theta"]:
            return f"failed buyers hold {share:.0%} of its promises"
        return None

    ctx["test"] = test
    return ctx


# --------------------------------------------------------------------------- readings of a cascade
def debt_in_default(t: dict, failed: set) -> dict:
    """Sum the debt of the failed companies at the three readings of ``csai.debt``, with what is known of its holders.

    The result is kept in ``t["_debt_memo"]``, keyed by the set of companies, so a set already seen is not summed again.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    failed : set[str]
        The ids of the failed companies.

    Returns
    -------
    dict[str, float]
        The amounts returned by ``_debt_in_default``, billions of US dollars.
    """
    # memo keyed by the set of failed companies and kept in t: many draws fail the same set
    key = frozenset(failed)
    memo = t.setdefault("_debt_memo", {})
    if key not in memo:
        memo[key] = _debt_in_default(t, failed)
    return memo[key]


def _debt_in_default(t: dict, failed: set) -> dict:
    """Sum the debt of the failed companies, without the memo.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``; reads ``readings``, ``ins``, ``lenders`` and ``nodes``.
    failed : set[str]
        The ids of the failed companies.

    Returns
    -------
    dict[str, float]
        All in billions of US dollars: ``low``, ``mid`` and ``high``, their debt at the three readings;
        ``unpublished_holders_mid``, the part held by the bond market or by undisclosed lenders;
        ``european_lenders_mid``, the part lent by European lenders; ``european_borrowers_mid``, the debt of the failed
        companies based in Europe; ``off_balance_mid``, the part kept off the balance sheet. The holder breakdowns read
        the counted instruments linked to AI (``ai_link`` ``direct`` or ``ai_era``) at their mid amount.
    """
    # low/mid/high debt of each failed company; a company without debt counts zero
    r = t["readings"].reindex(sorted(failed)).fillna(0.0)
    ins = t["ins"]
    # instruments linked to AI (direct, or issued in the AI era), for the breakdown by holder
    c = ins[ins["counted"] & ins["final_borrower"].isin(failed) & ins["ai_link"].isin(["direct", "ai_era"])]
    # holders not published: the bond market and undisclosed lenders
    unpub = c[c["lender_type"].isin(["bond_market", "undisclosed"])
              | c["lender_id"].str.contains("undisclosed", na=False)]["bn_mid"].sum()
    eu_ids = t["lenders"].index[t["lenders"]["region"] == "europe"]
    eu = c[c["lender_id"].isin(eu_ids)]["bn_mid"].sum()
    off = c[c["off_balance"]]["bn_mid"].sum()
    # debt of the failed companies based in Europe
    eu_b = [b for b in failed if t["nodes"]["region"].get(b) == "europe"]
    eub = float(r.reindex(eu_b)["debt_mid"].sum()) if eu_b else 0.0
    return {"low": float(r["debt_low"].sum()), "mid": float(r["debt_mid"].sum()), "high": float(r["debt_high"].sum()),
                "unpublished_holders_mid": float(unpub), "european_lenders_mid": float(eu), "european_borrowers_mid": eub,
                "off_balance_mid": float(off)}


def lab_vehicles(ins: pd.DataFrame, labs: set) -> pd.DataFrame:
    """Select the loans of the vehicles leased to some labs.

    Parameters
    ----------
    ins : pandas.DataFrame
        The debt instruments of ``csai.debt``.
    labs : set[str]
        The ids of the labs.

    Returns
    -------
    pandas.DataFrame
        The counted rows linked to AI (``ai_link`` ``direct`` or ``ai_era``), off the balance sheet, borrowed by a named
        vehicle (``borrower_vehicle``) for one of the labs (``final_borrower``).
    """
    return ins[ins["counted"] & ins["ai_link"].isin(["direct", "ai_era"]) & ins["off_balance"].eq(True)
               & ins["borrower_vehicle"].notna() & ins["final_borrower"].isin(labs)]


def lab_vehicle_debt(t: dict, labs: set, h: int, rvg: str = "started") -> tuple[float, float]:
    """Sum the debt of the vehicles leased to the labs that stop paying, at the mid reading.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``; reads ``ins`` and ``rents``.
    labs : set[str]
        The labs that stop paying all their promises.
    h : int
        The horizon, in years; only the ``"filed"`` reading depends on it.
    rvg : str, optional
        A reading of ``RVG_READINGS``, which sets the racks delivered and so the money released. Default ``"started"``.
        ``"none"`` keeps the deliveries of ``"started"``.

    Returns
    -------
    tuple[float, float]
        Billions of US dollars: the part no one but those labs repays (each loan times its share in
        ``vehicle_rents.csv``), then the whole of the loans.
    """
    v = lab_vehicles(t["ins"], labs)
    if v.empty:
        return 0.0, 0.0
    col = f"share_filed_{h}" if rvg == "filed" else "share_to_date" if rvg == "to_date" else "share_started"
    share = v["debt_id"].map(t["rents"][col])
    return float((v["bn_mid"] * share).sum()), float(v["bn_mid"].sum())


def gpu_loss(t: dict, failed: set, life: float, h: float) -> tuple[float, float]:
    """Measure the GPU-secured debt of the failed companies, and the part the GPUs no longer cover.

    The GPUs are valued straight-line over ``life`` years from the issue date to the end of the horizon; an instrument
    without an issue year is taken as issued one year before T0. The selection of instruments is kept in
    ``t["_gpu_memo"]``, keyed by the set of companies.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    failed : set[str]
        The ids of the failed companies.
    life : float
        The useful life of a GPU taken as collateral, years.
    h : float
        The horizon, in years from T0.

    Returns
    -------
    total : float
        The GPU-secured debt of the failed companies, at its mid amount, billions of US dollars.
    uncovered : float
        The part of it the depreciated GPUs no longer cover, billions of US dollars.
    """
    # the selection of instruments depends only on the set of failed companies: memo kept in t
    key = frozenset(failed)
    memo = t.setdefault("_gpu_memo", {})
    if key not in memo:
        ins = t["ins"]
        memo[key] = ins[ins["counted"] & ins["final_borrower"].isin(failed)
                        & ins["collateral"].fillna("").str.contains("gpu", case=False)]
    g = memo[key]
    # age of the GPUs at the end of the horizon, years; an unknown issue year is taken as one year before T0
    age = (T0 + h) - g["issue_year"].fillna(T0 - 1)
    # share of the GPUs' value left under straight-line depreciation
    left = np.clip(1 - age / life, 0, 1)
    tot = float(g["bn_mid"].sum())
    return tot, float((g["bn_mid"] * (1 - left)).sum())


def layer_of(t: dict, c: str) -> str:
    """Give the layer of a company.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``; reads ``nodes``.
    c : str
        The id of the company.

    Returns
    -------
    str
        Its layer in ``nodes.csv`` (``hardware``, ``compute``, ``models``, ``uses`` or ``finance``), ``uses`` when the
        company is not in the table.
    """
    # a company missing from nodes.csv is counted among the uses
    return str(t["nodes"]["layer"].get(c, "uses"))


# --------------------------------------------------------------------------- experiments
def central(a_override: dict | None = None) -> dict:
    """Give the central value of every assumption, with some of them replaced.

    Parameters
    ----------
    a_override : dict or None, optional
        Values that replace the central ones, by assumption name. Default ``None``: no replacement.

    Returns
    -------
    dict
        The central value of each assumption of ``ASSUME``, plus ``unk`` (the years over which an instrument without a
        known maturity falls due) at 5.0, updated with ``a_override``.
    """
    a = {k: v[1] for k, v in ASSUME.items()}
    # years over which an instrument without a known maturity falls due, central value
    a["unk"] = 5.0
    a.update(a_override or {})
    return a


def draw_assumptions(rng: np.random.Generator) -> dict:
    """Draw one value of every assumption.

    Parameters
    ----------
    rng : numpy.random.Generator
        The generator of the draw.

    Returns
    -------
    dict
        Each assumption of ``ASSUME`` drawn uniformly between its low and high ends, plus ``unk`` drawn among 3, 5 and 7
        years.
    """
    a = {k: float(rng.uniform(lo, hi)) for k, (lo, _, hi) in ASSUME.items()}
    # undated maturity: one of 3, 5 or 7 years, the values precomputed in make_context
    a["unk"] = float(rng.choice([3.0, 5.0, 7.0]))
    return a


def simulate(t: dict, ctx: dict, name: str, h: float, refi: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run ``N_DRAWS`` cascades of one scenario.

    Each draw values the promises and the assumptions, runs the cascade once without the shock and with every maturity
    rolled over, then once with the shock; a failure counts as caused by the shock only when the run without it does not
    fail. The generator is seeded by ``RNG_SEED`` and the scenario, horizon and roll-over level.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    ctx : dict
        The context returned by ``make_context``; ``ctx["val"]`` is set at each draw.
    name : str
        The scenario, a key of ``SCENARIOS``.
    h : float
        The horizon, in years.
    refi : float
        The share of the principal falling due that the market rolls over, between 0 and 1.

    Returns
    -------
    draws : pandas.DataFrame
        One row per draw: ``n_failed`` (failures caused), ``rounds``, ``chipmaker_failed``, the debt in default of the
        failures caused (``debt_*``), the own debt of the labs that stop paying all, their vehicles taken out
        (``debt_of_failed_labs_mid``), the debt of the vehicles that they alone repay (``lab_vehicles_mid``, see
        ``lab_vehicle_debt``, under the reading of ``ctx``) and its sum with the debt in default
        (``debt_with_vehicles_mid``), the
        GPU-secured and uncovered debt, and the yearly revenue lost by each layer (``lost_*``), all in billions of US
        dollars.
    firms : pandas.DataFrame
        One row per company hit or failed: ``company``, ``layer``, ``region``, ``share_failed`` (share of draws in which
        the shock makes it fail), ``share_failed_without_shock``, ``lost_revenue_mean_bn_per_year`` and ``tested``
        (``accounts``, ``concentration rule`` or ``not tested``).
    """
    # one generator per scenario, horizon and roll-over level, so changing one leaves the others' draws as they were
    rng = np.random.default_rng([RNG_SEED, zlib.crc32(f"{name}|{h}|{refi}".encode())])
    shock = SCENARIOS[name]
    draws, firms = [], Counter()
    base_fail, lost_tot = Counter(), Counter()
    # the labs that stop paying all, their own debt and the debt of the vehicles they alone repay: the same in every draw
    labs = {k for k, x in shock.items() if x >= 1.0}
    veh, veh_all = lab_vehicle_debt(t, labs, h, ctx["rvg"])
    labs_own = debt_in_default(t, labs)["mid"] - veh_all
    # each draw: value the promises, draw the assumptions, run once without the shock and once with it
    for _ in range(N_DRAWS):
        ctx["val"] = yearly_values(ctx["arr"], rng)
        a = draw_assumptions(rng)
        base = run(ctx, ctx["val"], a, {}, h, 1.0)["failed"]  # no shock, every maturity rolled over
        # with the shock; a failure counts as caused only when the run without shock does not fail and the company is
        # not a lab of the shock
        res = run(ctx, ctx["val"], a, shock, h, refi)
        caused = {c for c in res["failed"] if c not in base and c not in shock}
        for c in base:
            base_fail[c] += 1
        for c in caused:
            firms[c] += 1
        for c, l in res["lost"].items():
            lost_tot[c] += l
        # debt in default of the failures caused
        dd = debt_in_default(t, caused)
        g_tot, g_loss = gpu_loss(t, caused, a["life"], h)
        lay = Counter()
        for c, l in res["lost"].items():
            lay[layer_of(t, c)] += l
        # number of rounds the cascade lasted (0 when nothing beyond the shock fails)
        rounds = max([r for r, _ in res["failed"].values()] + [0])
        draws.append(dict(n_failed=len(caused), rounds=rounds,
                          chipmaker_failed=int(any(c in CHIPMAKERS for c in caused)),
                          **{f"debt_{k}": v for k, v in dd.items()}, debt_of_failed_labs_mid=labs_own,
                          lab_vehicles_mid=veh, debt_with_vehicles_mid=dd["mid"] + veh,
                          gpu_secured=g_tot, gpu_uncovered=g_loss,
                          **{f"lost_{k}": lay.get(k, 0.0) for k in GROUPS}))
    d = pd.DataFrame(draws)
    f = pd.DataFrame([{"company": c, "layer": layer_of(t, c), "region": str(t["nodes"]["region"].get(c, "")),
                           "share_failed": firms[c] / N_DRAWS, "share_failed_without_shock": base_fail[c] / N_DRAWS,
                           "lost_revenue_mean_bn_per_year": lost_tot[c] / N_DRAWS,
                           "tested": ("accounts" if c in t["fin"].index else "concentration rule"
                                   if c in DATASET_ONLY else "not tested")}
                      for c in sorted(set(lost_tot) | set(firms))])
    return d, f


def central_path(t: dict, ctx: dict, name: str, h: float, refi: float, a: dict | None = None) -> pd.DataFrame:
    """Run the cascade at central values, round by round, with each company's lost revenue and reason.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    ctx : dict
        The context returned by ``make_context``; ``ctx["val"]`` is set to the central values.
    name : str
        The scenario, a key of ``SCENARIOS``.
    h : float
        The horizon, in years.
    refi : float
        The share of the principal falling due that the market rolls over, between 0 and 1.
    a : dict or None, optional
        The assumptions; default ``None`` uses ``central()``.

    Returns
    -------
    pandas.DataFrame
        One row per company hit, by decreasing lost revenue: ``company``, ``layer``, ``region``, ``lost_bn_per_year``
        (billions of US dollars per year), ``failed``, ``round``, ``reason`` and ``tested``; the failed companies that
        lose nothing (the labs of the shock) come first, with ``tested`` set to ``shock``.
    """
    ctx["val"] = yearly_values(ctx["arr"], None)
    a = a or central()
    res = run(ctx, ctx["val"], a, SCENARIOS[name], h, refi)
    rows = []
    for c, l in sorted(res["lost"].items(), key=lambda kv: -kv[1]):
        r, why = res["failed"].get(c, (None, ""))
        rows.append({"company": c, "layer": layer_of(t, c), "region": str(t["nodes"]["region"].get(c, "")),
                         "lost_bn_per_year": round(l, 3), "failed": c in res["failed"], "round": r, "reason": why,
                         "tested": ("accounts" if c in t["fin"].index else "concentration rule"
                                 if c in DATASET_ONLY else "not tested")})
    # failed companies that lose no revenue (the labs of the shock) go first
    for c, (r, why) in res["failed"].items():
        if c not in res["lost"]:
            rows.insert(0, {"company": c, "layer": layer_of(t, c), "region": str(t["nodes"]["region"].get(c, "")),
                                "lost_bn_per_year": 0.0, "failed": True, "round": r, "reason": why, "tested": "shock"})
    return pd.DataFrame(rows)


def summarize(d: pd.DataFrame) -> dict:
    """Summarize the draws of one scenario.

    Parameters
    ----------
    d : pandas.DataFrame
        The draws returned by ``simulate``.

    Returns
    -------
    dict
        The 5th, 50th and 95th percentiles of the failures caused, of the mid debt in default and of its sum with the
        debt of the vehicles the failed labs alone repay, that debt, the median number of rounds, the share of draws in
        which a chip maker fails, the own debt of the failed labs, the medians of the other debt readings, of the
        GPU-secured and uncovered debt (with their means) and of the yearly revenue lost by each layer; amounts in billions of US dollars, rounded to three decimals.
    """
    # 5th, 50th and 95th percentiles across the draws; the labs' own debt and that of their vehicles are the same in
    # every draw, so the first row gives them
    q = lambda s: [round(float(np.percentile(s, x)), 3) for x in (5, 50, 95)]
    return dict(n_failed_p5_p50_p95=q(d["n_failed"]), rounds_p50=float(np.median(d["rounds"])),
                share_draws_chipmaker_failed=round(float(d["chipmaker_failed"].mean()), 3),
                debt_of_failed_labs_mid=round(float(d["debt_of_failed_labs_mid"].iloc[0]), 3),
                debt_in_default_mid_p5_p50_p95=q(d["debt_mid"]),
                lab_vehicles_mid=round(float(d["lab_vehicles_mid"].iloc[0]), 3),
                debt_in_default_with_vehicles_mid_p5_p50_p95=q(d["debt_with_vehicles_mid"]),
                debt_in_default_low_p50=q(d["debt_low"])[1],
                debt_in_default_high_p50=q(d["debt_high"])[1],
                unpublished_holders_mid_p50=q(d["debt_unpublished_holders_mid"])[1],
                european_lenders_mid_p50=q(d["debt_european_lenders_mid"])[1],
                european_borrowers_mid_p50=q(d["debt_european_borrowers_mid"])[1],
                european_borrowers_mid_p95=q(d["debt_european_borrowers_mid"])[2],
                off_balance_mid_p50=q(d["debt_off_balance_mid"])[1],
                gpu_secured_p50=q(d["gpu_secured"])[1], gpu_uncovered_p50=q(d["gpu_uncovered"])[1],
                # a borrower that fails in about half the draws makes these two bimodal: their median jumps from one
                # mode to the other on a small change, their mean does not
                gpu_secured_mean=round(float(d["gpu_secured"].mean()), 3),
                gpu_uncovered_mean=round(float(d["gpu_uncovered"].mean()), 3),
                **{f"lost_{k}_bn_per_year_p50": q(d[f"lost_{k}"])[1] for k in GROUPS})


def sensitivity(t: dict, ctx: dict) -> pd.DataFrame:
    """Run the OpenAI scenario at central values, each assumption moved to its low and its high end in turn.

    Every roll-over level of ``REFI`` and every horizon of ``HORIZONS`` is run.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    ctx : dict
        The context returned by ``make_context``.

    Returns
    -------
    pandas.DataFrame
        One row per run: ``assumption`` (``central`` for the run at central values), ``value``, ``horizon``, ``refi``,
        ``failed`` (the companies the shock brings down, joined by ``;``) and ``n_failed``.
    """
    rows = []
    for refi in REFI:
        for h in HORIZONS:
            base = central_path(t, ctx, "openai", h, refi)
            rows.append({"assumption": "central", "value": "", "horizon": h, "refi": refi,
                             "failed": ";".join(sorted(base[base.failed & (base.tested != "shock")].company))})
            # move one assumption at a time to each end, the others at their central value
            for k, (lo, _, hi) in ASSUME.items():
                for v in (lo, hi):
                    pth = central_path(t, ctx, "openai", h, refi, central({k: v}))
                    rows.append({"assumption": k, "value": v, "horizon": h, "refi": refi,
                                     "failed": ";".join(sorted(pth[pth.failed & (pth.tested != "shock")].company))})
    s = pd.DataFrame(rows)
    s["n_failed"] = s["failed"].map(lambda x: len(x.split(";")) if x else 0)
    return s


def time_vs_money(firms: pd.DataFrame) -> pd.DataFrame:
    """Set the dependence ratio in time beside the failure in money, seller by seller, for OpenAI's default in one year.

    The ratio comes from ``csai.dependence`` (``results/dependence/stress_relations.csv``); the failure is the share of
    draws in which this module finds the seller failing, at each roll-over level. When the two readings part, the reason
    is given.

    Parameters
    ----------
    firms : pandas.DataFrame
        The per-company results of every scenario, horizon and roll-over level, as concatenated by ``main`` (columns
        ``scenario``, ``horizon_years``, ``refi``, ``company``, ``share_failed``, ``tested``).

    Returns
    -------
    pandas.DataFrame
        One row per company other than the labs: ``company``, ``ratio_time_p50`` (``None`` without a direct relation
        with OpenAI), ``exposed_in_time`` (ratio above 1), ``share_failed_refi_100``, ``share_failed_refi_50``,
        ``share_failed_refi_0``, ``tested_in_money``, ``diverge`` and ``reason``.
    """
    sr = pd.read_csv(ROOT / "results" / "dependence" / "stress_relations.csv")
    # OpenAI's default, one row per dependant (its first relation)
    sr = sr[sr["scenario"] == "openai_default"].drop_duplicates("dependant").set_index("dependant")
    # money reading over one year: share of draws failing at each roll-over level
    f = firms[(firms["scenario"] == "openai") & (firms["horizon_years"] == 1)]
    share = {r: f[f["refi"] == r].set_index("company")["share_failed"] for r in REFI}
    tested = f.drop_duplicates("company").set_index("company")["tested"]
    rows = []
    for c in sorted(set(sr.index) | set(f["company"])):
        if c in LABS:
            continue
        ratio = float(sr["ratio_p50"].get(c, np.nan))
        # exposed in time: median ratio above 1; None without a direct relation with OpenAI
        exposed = None if np.isnan(ratio) else bool(ratio > 1)
        s = {r: float(share[r].get(c, 0.0)) for r in REFI}
        how = tested.get(c, "not tested")
        # failing in money: in at least half of the draws, with the market open (refi 1.0) or closed (refi 0.0)
        open_fail, closed_fail = s[1.0] >= 0.5, s[0.0] >= 0.5
        if exposed is None:
            why = "no direct relation with OpenAI: reached in money only through another failed buyer"
        elif how == "not tested":
            why = "no accounts read and outside the concentration rule: the money reading does not test it"
        elif exposed and not closed_fail:
            why = ("finding another client takes longer than its cash and backlog last, yet its cash, cash flow "
                   "and access to the market cover what it loses and owes over the year")
        elif not exposed and closed_fail and not open_fail:
            why = ("its cash and backlog outlast the search for another client, but once the market stops rolling "
                   "its debt over, the principal falling due within the year exceeds what it holds")
        elif not exposed and open_fail:
            why = ("the time reading counts its other clients, the money reading the share of its promised "
                   "dollars that the failed buyer held: few dollars elsewhere, many clients by name")
        else:
            why = ""
        rows.append({"company": c, "ratio_time_p50": None if exposed is None else round(ratio, 3),
                         "exposed_in_time": exposed,
                         "share_failed_refi_100": round(s[1.0], 3), "share_failed_refi_50": round(s[0.5], 3),
                         "share_failed_refi_0": round(s[0.0], 3), "tested_in_money": how,
                         "diverge": bool(exposed is not None and how != "not tested"
                                      and (exposed != open_fail or exposed != closed_fail)),
                         "reason": why})
    return pd.DataFrame(rows)


def guarantee_variants(t: dict, firms: pd.DataFrame, flat: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the scenarios where Anthropic stops paying again, under each other reading of the residual value guarantees.

    The draws are those of the central runs (same seed per scenario, horizon and roll-over level): only what the
    residual value guarantees expose changes, so each difference with the central reading comes from them alone.

    Parameters
    ----------
    t : dict
        The tables returned by ``load``.
    firms : pandas.DataFrame
        The per-company results of the central runs, as concatenated by ``main``.
    flat : pandas.DataFrame
        The per-scenario summary of the central runs, one column per percentile, as written to ``scenarios.csv``.

    Returns
    -------
    firms_v : pandas.DataFrame
        One row per reading of ``RVG_READINGS``, scenario of ``RVG_SCENARIOS``, horizon, roll-over level of
        ``RVG_REFI`` and company that the shock brings down in at least one draw under one of the readings:
        ``rvg_reading``, ``scenario``, ``horizon_years``, ``refi``, ``company``, ``tested``, ``share_failed``.
    scen_v : pandas.DataFrame
        One row per reading, scenario, horizon and roll-over level: ``n_failed_p50``, ``debt_in_default_mid_p5``,
        ``debt_in_default_mid_p50``, ``debt_in_default_mid_p95``, ``lab_vehicles_mid`` (the debt of the vehicles the
        failed labs alone repay, under that reading), ``debt_in_default_with_vehicles_mid_p50``,
        ``debt_in_default_with_vehicles_mid_p95`` (the debt in default plus that of these vehicles; billions of US
        dollars) and ``share_draws_chipmaker_failed``.
    """
    keys = ["scenario", "horizon_years", "refi"]
    cols = ["n_failed_p50", "debt_in_default_mid_p5", "debt_in_default_mid_p50", "debt_in_default_mid_p95",
            "lab_vehicles_mid", "debt_in_default_with_vehicles_mid_p50", "debt_in_default_with_vehicles_mid_p95",
            "share_draws_chipmaker_failed"]
    sel = lambda d: d[d["scenario"].isin(RVG_SCENARIOS) & d["refi"].isin(RVG_REFI)]
    fr = [sel(firms)[keys + ["company", "tested", "share_failed"]].assign(rvg_reading=RVG_READINGS[0])]
    sc = [sel(flat)[keys + cols].assign(rvg_reading=RVG_READINGS[0])]
    for rvg in RVG_READINGS[1:]:
        ctx = make_context(t, rvg)
        for name in RVG_SCENARIOS:
            for h in HORIZONS:
                for refi in RVG_REFI:
                    d, f = simulate(t, ctx, name, h, refi)
                    s = summarize(d)
                    lo, mid, hi = s["debt_in_default_mid_p5_p50_p95"]
                    _, wmid, whi = s["debt_in_default_with_vehicles_mid_p5_p50_p95"]
                    sc.append(pd.DataFrame([{"scenario": name, "horizon_years": h, "refi": refi,
                                             "n_failed_p50": s["n_failed_p5_p50_p95"][1],
                                             "debt_in_default_mid_p5": lo, "debt_in_default_mid_p50": mid,
                                             "debt_in_default_mid_p95": hi,
                                             "lab_vehicles_mid": s["lab_vehicles_mid"],
                                             "debt_in_default_with_vehicles_mid_p50": wmid,
                                             "debt_in_default_with_vehicles_mid_p95": whi,
                                             "share_draws_chipmaker_failed": s["share_draws_chipmaker_failed"],
                                             "rvg_reading": rvg}]))
                    fr.append(f.assign(scenario=name, horizon_years=h, refi=refi, rvg_reading=rvg)[
                        keys + ["company", "tested", "share_failed", "rvg_reading"]])
    order = {r: i for i, r in enumerate(RVG_READINGS)}
    firms_v = pd.concat(fr, ignore_index=True)
    firms_v["share_failed"] = firms_v["share_failed"].round(3)
    # keep the companies brought down in at least one draw under one reading, for that scenario, horizon and level
    hit = firms_v[firms_v["share_failed"] > 0].groupby(keys)["company"].agg(set).to_dict()
    firms_v = firms_v[[c in hit.get(k, set()) for c, k in zip(firms_v["company"],
                                                               zip(*(firms_v[x] for x in keys)))]]
    lead = ["rvg_reading"] + keys
    firms_v = (firms_v.assign(_o=firms_v["rvg_reading"].map(order))
               .sort_values(["_o", "scenario", "horizon_years", "refi", "company"], ascending=[True, True, True, False, True],
                            kind="stable")
               .drop(columns="_o")[lead + ["company", "tested", "share_failed"]].reset_index(drop=True))
    scen_v = pd.concat(sc, ignore_index=True)
    scen_v = (scen_v.assign(_o=scen_v["rvg_reading"].map(order))
              .sort_values(["_o", "scenario", "horizon_years", "refi"], ascending=[True, True, True, False], kind="stable")
              .drop(columns="_o")[lead + cols].reset_index(drop=True))
    return firms_v, scen_v


def main() -> None:
    """Run every scenario, horizon and roll-over level, and write the results.

    Writes ``results/cascade/scenarios.csv``, ``firms.csv``, ``central_paths.csv``, ``sensitivity.csv``,
    ``time_vs_money_openai.csv``, ``guarantee_variants.csv`` and ``guarantee_variants_scenarios.csv``, then
    ``results/cascade.json`` (amounts in billions of US dollars), and prints the headline columns of every scenario.
    """
    t = load()
    ctx = make_context(t)
    osh.make_directory(OUT)
    summ, allf = [], []
    # Monte Carlo runs: every scenario, horizon and roll-over level
    for name in SCENARIOS:
        for h in HORIZONS:
            for refi in REFI:
                d, f = simulate(t, ctx, name, h, refi)
                s = dict(scenario=name, horizon_years=h, refi=refi, **summarize(d))
                summ.append(s)
                f.insert(0, "refi", refi)
                f.insert(0, "horizon_years", h)
                f.insert(0, "scenario", name)
                allf.append(f)
    summary = pd.DataFrame(summ)
    firms = pd.concat(allf, ignore_index=True).round(3)
    # split each list column (5th, 50th, 95th percentiles) into one column per percentile for the CSV
    flat = summary.copy()
    for col in [c for c in flat.columns if flat[c].map(lambda x: isinstance(x, list)).any()]:
        for i, p in enumerate(("p5", "p50", "p95")):
            flat[col.replace("_p5_p50_p95", "") + "_" + p] = flat[col].map(lambda x, i=i: x[i])
        flat = flat.drop(columns=col)
    flat.to_csv(OUT / "scenarios.csv", index=False, float_format="%.12g")
    firms.to_csv(OUT / "firms.csv", index=False, float_format="%.12g")
    paths = []
    # central paths: the same grid at central values, round by round
    for name in SCENARIOS:
        for h in HORIZONS:
            for refi in REFI:
                pth = central_path(t, ctx, name, h, refi)
                pth.insert(0, "refi", refi)
                pth.insert(0, "horizon_years", h)
                pth.insert(0, "scenario", name)
                paths.append(pth)
    pd.concat(paths, ignore_index=True).to_csv(OUT / "central_paths.csv", index=False, float_format="%.12g")
    sens = sensitivity(t, ctx)
    sens.to_csv(OUT / "sensitivity.csv", index=False, float_format="%.12g")
    # the same draws without the announced customer prepayments, to show what the result owes them (one year, market
    # closed, the two scenarios where it matters)
    t0 = dict(t, fin=t["fin"].assign(prepay_next_bn=np.nan))
    ctx0 = make_context(t0)
    without = []
    for name in ("openai", "both"):
        d0, f0 = simulate(t0, ctx0, name, 1, 0.0)
        s0 = summarize(d0)
        without.append({"scenario": name, "horizon_years": 1, "refi": 0.0,
                            "share_failed": f0.set_index("company")["share_failed"].round(3).to_dict(),
                            "debt_in_default_mid_p5_p50_p95": s0["debt_in_default_mid_p5_p50_p95"]})
    tvm = time_vs_money(firms)
    tvm.to_csv(OUT / "time_vs_money_openai.csv", index=False, float_format="%.12g")
    # the scenarios where Anthropic stops paying, again with Broadcom's residual value guarantees and the loans of the
    # rack vehicles raised to the study date, then counted for every rack scheduled within the horizon, then with no
    # guarantee called within the horizon
    gv_firms, gv_scen = guarantee_variants(t, firms, flat)
    gv_firms.to_csv(OUT / "guarantee_variants.csv", index=False, float_format="%.12g")
    gv_scen.to_csv(OUT / "guarantee_variants_scenarios.csv", index=False, float_format="%.12g")
    out = {"seed": RNG_SEED, "draws": N_DRAWS, "t0": STUDY_DATE, "horizons_years": list(HORIZONS), "refi_levels": list(REFI),
               "assumptions": {k: list(v) for k, v in ASSUME.items()}, "dataset_only": list(DATASET_ONLY),
               "tested_with_accounts": sorted(t["fin"].index),
               "scenarios": json.loads(summary.to_json(orient="records")),
               "without_prepayments": json.loads(json.dumps(without, default=float)),
               "unit_note": "billions of US dollars; a concentration and debt measure, distinct from the dependence "
                         "ratio in time"}
    (ROOT / "results" / "cascade.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    cols = ["scenario", "horizon_years", "refi", "n_failed_p50", "debt_in_default_mid_p50",
            "share_draws_chipmaker_failed", "lost_hardware_bn_per_year_p50"]
    logger.info(flat[cols].to_string())


if __name__ == "__main__":
    init_logging()
    main()
