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

``lost`` is the yearly value of the promises of the failed or half-paying buyers: a one-off promise spread over its
published duration, five years otherwise (a draw between three and seven), plus its yearly amount. Most of it is
future revenue, which the current cash flow does not hold: losing it hurts through the purchases already promised to
serve it and through the market's refusal to roll the debt over, both counted below, not through today's cash.
``current_lost`` is the part of today's revenue that leaves with the failed buyers: for a seller whose filed backlog
is split client by client (``data/dependence/backlog_allocation.csv``, read the same way as by ``csai.dependence``),
their share of the backlog applied to its revenue; for the other sellers, a share of ``lost`` (a draw between 0 and
50 %), bounded by the revenue. ``current_lost_net`` takes away the part let again to someone else after a delay.
``m`` is the seller's cash margin, operating cash flow over revenue (bounded between 10 and 90 %): a lost dollar of
sales takes away its margin, the costs of delivering it go with it. ``s`` is the share of the seller's yearly promises received that the failed buyers held: the part of its
own firm purchases (status ``active``) made to serve them is left stranded. ``value`` is its market value or last valuation
(``nodes.csv``) and ``raise`` the share of it the market would lend or buy in new shares within the horizon when open
(a draw between 0 and 20 %), scaled by the same roll-over lever: an open market lends to a large group whose cushion
falls short for a year, a closed one does not. ``v`` fails when ``cover < 0``; the
failure is counted as caused by the shock only when the same draw, without the shock and with every maturity rolled
over, does not fail. Companies with published accounts (``finances.csv``) take that test. The compute companies
without published accounts (``LEDGER_ONLY``) fail when the failed buyers hold at least half of the yearly promises
they receive (a draw between 40 and 60 %): a rule on concentration, stated as such. Every other company (large groups
that do not file with the SEC, users) loses revenue and is not tested.

Assumptions without a source, each drawn in a range and each also run at its ends (``sensitivity.csv``):
the duration of a promise whose duration is not published, the share of a lost promise already in today's revenue
(sellers without a split backlog), the share of lost revenue re-let and its delay, the part
of the operating cash flow that recurs (customer prepayments inflate it), the cancellable part of stranded purchases,
the payout of a guarantee within the horizon, the new money an open market provides, the maturity of an instrument whose maturity is not published, the
useful life of a GPU taken as collateral. The roll-over of maturities is not drawn: it is the scenario's lever, at
100 %, 50 % and 0 %.

No threshold on the results, no verdict: every output is a share of draws or a quantile.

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

import json
import re
import zlib
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from . import debt as dbt

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "results" / "cascade"
RNG_SEED = 20261210
N_DRAWS = 1000
T0 = 2026 + 11 / 12          # 1 December 2026, the date of the record
HORIZONS = (1, 2)
REFI = (1.0, 0.5, 0.0)       # share of the principal falling due that the market rolls over, once hit
LABS = ("openai", "anthropic")
SCENARIOS = {"openai": {"openai": 1.0}, "anthropic": {"anthropic": 1.0},
             "both": {"openai": 1.0, "anthropic": 1.0}, "openai_half": {"openai": 0.5}}
CHIPMAKERS = ("nvidia", "amd", "broadcom")   # the chip designers that file with the SEC
LEDGER_ONLY = ("nscale", "fluidstack", "lambda", "crusoe", "tensorwave", "vultr", "together", "galaxy", "hut8",
               "cerebras")
GROUPS = {"hardware": "matériel / hardware", "compute": "calcul / compute", "models": "modèles / models",
          "uses": "usages / uses"}
# ranges of the assumptions without a source: (low, central, high)
ASSUME = {
    "years": (3.0, 5.0, 7.0),        # duration of a one-off promise whose duration is not published
    "relet": (0.0, 0.25, 0.5),       # share of the lost revenue let again to someone else
    "delay": (0.5, 1.0, 1.5),        # years before the re-let capacity pays
    "k": (0.5, 0.75, 1.0),           # share of the operating cash flow that recurs
    "cancel": (0.0, 0.25, 0.5),      # share of firm purchases that can be cancelled
    "current": (0.0, 0.25, 0.5),     # share of a lost promise already in today's revenue, sellers without allocation
    "payout": (0.0, 0.5, 1.0),       # share of a guarantee paid within the horizon
    "raise": (0.0, 0.1, 0.2),        # share of its value an open market lends or buys in new shares
    "theta": (0.4, 0.5, 0.6),        # share of promises held by failed buyers that sinks a company without accounts
    "life": (3.0, 4.5, 6.0),         # useful life of a GPU taken as collateral, years
}
_YEARS = re.compile(r"(?:over|for)\s+(?:about\s+|≈\s*)?(\d+(?:\.\d+)?)\s*years?|(\d+)-year", re.I)


# --------------------------------------------------------------------------- inputs
def load() -> dict:
    """Read the tables the cascade uses and prepare the promises, the accounts and the debt of every company."""
    fc = pd.read_csv(DATA / "flows_companies.csv")
    nodes = pd.read_csv(DATA / "nodes.csv").set_index("id")
    fin = pd.read_csv(DATA / "cascade" / "finances.csv").set_index("company")
    p = fc[(fc["kind"] == "purchase") & fc["current"] & (fc["source"] != fc["target"])].copy()
    yrs = p["calculation_en"].fillna("").map(lambda s: _YEARS.search(s))
    p["years_published"] = yrs.map(lambda m: float(m.group(1) or m.group(2)) if m else np.nan)
    p["firm"] = p["status"].eq("active")
    p = p.reset_index(drop=True)
    instruments = dbt.load_instruments(dbt.fx_rates())
    readings = dbt.readings(instruments)
    sched = pd.read_csv(DATA / "debt" / "maturities.csv")
    lenders = pd.read_csv(DATA / "debt" / "lenders.csv").set_index("lender_id")
    alloc = pd.read_csv(DATA / "dependence" / "backlog_allocation.csv")
    vend = pd.read_csv(DATA / "dependence" / "vendor_survival.csv")
    backlog = vend[vend["covered"] == "yes"].set_index("vendor")["backlog_bn"].astype(float)
    alloc = {(b, s): float(x) for b, s, x in zip(alloc["buyer"], alloc["seller"], alloc["lost_backlog_bn"])}
    return dict(p=p, nodes=nodes, fin=fin, ins=instruments, readings=readings, sched=sched, lenders=lenders,
                alloc=alloc, backlog=backlog)


def principal_due(t: dict, company: str, h: float, unknown_years: float = 5.0) -> float:
    """Principal falling due between T0 and T0 + h, billions: from the filing's schedule when the dataset holds one,
    else from the instruments, spread evenly between their first and last maturity (over ``unknown_years`` from T0
    when no maturity is known)."""
    s = t["sched"][t["sched"]["borrower"] == company]
    if len(s):
        due, start = 0.0, None
        as_of = pd.Timestamp(s["as_of"].iloc[0])
        start = as_of.year + (as_of.dayofyear / 365.25)
        for x in s.itertuples():
            if pd.isna(x.period_end):
                break
            e = pd.Timestamp(x.period_end)
            end = e.year + e.dayofyear / 365.25
            lo, hi = max(start, T0), min(end, T0 + h)
            if hi > lo and end > start:
                due += x.principal_bn_usd * (hi - lo) / (end - start)
            start = end
        return due
    c = t["ins"][t["ins"]["counted"] & (t["ins"]["final_borrower"] == company)]
    due = 0.0
    for x in c.itertuples():
        amt = x.bn_mid if not np.isnan(x.bn_mid) else 0.0
        first, last = x.maturity_first, x.maturity_last
        if np.isnan(last):
            a, b = T0, T0 + unknown_years
        else:
            a = (first if not np.isnan(first) else last)
            a, b = min(a, last), last + 1.0
        lo, hi = max(a, T0), min(b, T0 + h)
        if hi > lo:
            due += amt * (hi - lo) / (b - a)
    return due


# --------------------------------------------------------------------------- one cascade
def promise_arrays(p: pd.DataFrame) -> dict:
    """The columns of the promises that every valuation reads, as arrays, and the donor pools of the undisclosed."""
    a = {k: p[k].to_numpy(float) for k in ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid",
                                             "yearly_high", "years_published")}
    a["est"] = (p["proof"] == "estimated").to_numpy()
    disc = p["disclosed"].to_numpy(bool)
    pools = []
    for key, idx in p[~disc].groupby(["source_layer", "target_layer"]).groups.items():
        pool = p.index[disc & (p["source_layer"] == key[0]).to_numpy() & (p["target_layer"] == key[1]).to_numpy()]
        if len(pool) >= 3:
            pools.append((np.asarray(idx), np.asarray(pool)))
    a["pools"] = pools
    return a


def yearly_values(arr: dict, rng: np.random.Generator | None) -> np.ndarray:
    """Yearly value of every promise: one-off part over its duration plus yearly part, drawn when ``rng`` is given
    (uniform between the readings, a log-normal factor on estimates, undisclosed promises from donors of the same
    layers), central otherwise (headline value, five years, undisclosed promises at zero)."""
    lo, mid, hi = arr["stock_low"], arr["stock_mid"], arr["stock_high"]
    ylo, ymid, yhi, pub = arr["yearly_low"], arr["yearly_mid"], arr["yearly_high"], arr["years_published"]
    if rng is None:
        yrs = np.where(np.isnan(pub), ASSUME["years"][1], pub)
        return np.nan_to_num(mid) / yrs + np.nan_to_num(ymid)
    n = len(lo)
    u = rng.uniform(size=n)
    yrs = np.where(np.isnan(pub), rng.uniform(ASSUME["years"][0], ASSUME["years"][2], n), pub)
    st = np.where(hi > lo, lo + u * (hi - lo), mid)
    yy = np.where(yhi > ylo, ylo + u * (yhi - ylo), ymid)
    v = np.nan_to_num(st) / yrs + np.nan_to_num(yy)
    v = np.where(arr["est"], v * np.exp(rng.normal(0, np.log(2) / 1.645, n)), v)
    for idx, pool in arr["pools"]:
        v[idx] = v[rng.choice(pool, len(idx))]
    return v


def run(t: dict, ctx: dict, val: np.ndarray, a: dict, shock: dict, h: float, refi: float) -> dict:
    """One cascade. ``a`` holds one value of each assumption; ``shock`` maps a lab to the share of its promises it
    stops paying. Returns the failed companies with their round and reason, and the yearly revenue lost by each."""
    p = t["p"]
    src, tgt = ctx["src"], ctx["tgt"]
    missing = {k: v for k, v in shock.items()}       # company -> share of its promises no longer paid
    failed = {lab: (0, "initial shock") for lab, s in shock.items() if s >= 1.0}
    half = {lab for lab, s in shock.items() if s < 1.0}
    rnd = 0
    while True:
        rnd += 1
        lost = Counter()
        for i in np.flatnonzero(np.isin(src, list(missing))):
            lost[tgt[i]] += val[i] * missing[src[i]]
        new = {}
        for v, l in lost.items():
            if v in failed or v in missing:
                continue
            reason = ctx["test"](v, l, a, h, refi, missing)
            if reason:
                new[v] = (rnd, reason)
        if not new:
            return dict(failed=failed, lost=dict(lost), half=half)
        failed.update(new)
        for v in new:
            missing[v] = 1.0


def make_context(t: dict) -> dict:
    """Precompute what every cascade reuses: the promise arrays, the accounts, the principal due, the guarantees."""
    p, fin = t["p"], t["fin"]
    src, tgt = p["source"].to_numpy(), p["target"].to_numpy()
    due = {(c, h, u): principal_due(t, c, h, u) for c in set(fin.index) | set(LEDGER_ONLY) | set(LABS)
           for h in HORIZONS for u in (3.0, 5.0, 7.0)}
    g = t["ins"][(t["ins"]["layer"] == "contingent") & t["ins"]["status"].eq("active")]
    guar = [(x.final_borrower, x.guarantor, x.bn_high) for x in g.itertuples()
            if isinstance(x.guarantor, str) and not np.isnan(x.bn_high) and x.final_borrower != x.guarantor]
    firm_mask = p["firm"].to_numpy()
    alloc, backlog = t["alloc"], t["backlog"]
    value = t["nodes"]["value_bn_usd"].fillna(0.0).to_dict()
    fins = {c: r for c, r in fin.to_dict("index").items()}
    bl = backlog.to_dict()
    ctx = dict(src=src, tgt=tgt, due=due, guar=guar, arr=promise_arrays(p))

    def test(v, l, a, h, refi, missing):
        val = ctx["val"]
        inflow = val[tgt == v].sum()
        share = min(l / inflow, 1.0) if inflow > 0 else 0.0
        if v in fins:
            f = fins[v]
            m = float(np.clip(f["ocf_bn"] / f["revenue_bn"], 0.1, 0.9))
            if v in bl:
                cur = sum(s * alloc.get((b, v), 0.0) for b, s in missing.items()) / bl[v] * f["revenue_bn"]
            else:
                cur = a["current"] * l
            cur = min(cur, l, f["revenue_bn"])
            cur_net = cur - a["relet"] * cur * max(0.0, h - a["delay"]) / h
            firm = val[(src == v) & firm_mask].sum()
            paid = sum(b * a["payout"] for fb, gu, b in guar if gu == v and fb in missing)
            cover = (f["liquidity_bn"] + h * a["k"] * f["ocf_bn"] - h * m * cur_net
                     - h * share * firm * (1 - a["cancel"]) - ctx["due"][(v, h, a["unk"])] * (1 - refi) - paid
                     + a["raise"] * value.get(v, 0.0) * refi)
            if cover < 0:
                return f"cover {cover:.1f} bn < 0"
            return None
        if v in LEDGER_ONLY and share >= a["theta"]:
            return f"failed buyers hold {share:.0%} of its promises"
        return None

    ctx["test"] = test
    return ctx


# --------------------------------------------------------------------------- readings of a cascade
def debt_in_default(t: dict, failed: set) -> dict:
    """Debt of the failed companies at the three readings of ``csai.debt``, with what is known of its holders."""
    key = frozenset(failed)
    memo = t.setdefault("_debt_memo", {})
    if key not in memo:
        memo[key] = _debt_in_default(t, failed)
    return memo[key]


def _debt_in_default(t: dict, failed: set) -> dict:
    r = t["readings"].reindex(sorted(failed)).fillna(0.0)
    ins = t["ins"]
    c = ins[ins["counted"] & ins["final_borrower"].isin(failed) & ins["ai_link"].isin(["direct", "ai_era"])]
    unpub = c[c["lender_type"].isin(["bond_market", "undisclosed"])
              | c["lender_id"].str.contains("undisclosed", na=False)]["bn_mid"].sum()
    eu_ids = t["lenders"].index[t["lenders"]["region"] == "europe"]
    eu = c[c["lender_id"].isin(eu_ids)]["bn_mid"].sum()
    off = c[c["off_balance"]]["bn_mid"].sum()
    eu_b = [b for b in failed if t["nodes"]["region"].get(b) == "europe"]
    eub = float(r.reindex(eu_b)["debt_mid"].sum()) if eu_b else 0.0
    return dict(low=float(r["debt_low"].sum()), mid=float(r["debt_mid"].sum()), high=float(r["debt_high"].sum()),
                unpublished_holders_mid=float(unpub), european_lenders_mid=float(eu), european_borrowers_mid=eub,
                off_balance_mid=float(off))


def gpu_loss(t: dict, failed: set, life: float, h: float) -> tuple[float, float]:
    """GPU-secured debt of the failed companies, and the part of it the collateral no longer covers once the GPUs
    are valued straight-line over ``life`` years from the issue date to the end of the horizon."""
    key = frozenset(failed)
    memo = t.setdefault("_gpu_memo", {})
    if key not in memo:
        ins = t["ins"]
        memo[key] = ins[ins["counted"] & ins["final_borrower"].isin(failed)
                        & ins["collateral"].fillna("").str.contains("gpu", case=False)]
    g = memo[key]
    age = (T0 + h) - g["issue_year"].fillna(T0 - 1)
    left = np.clip(1 - age / life, 0, 1)
    tot = float(g["bn_mid"].sum())
    return tot, float((g["bn_mid"] * (1 - left)).sum())


def layer_of(t: dict, c: str) -> str:
    return str(t["nodes"]["layer"].get(c, "uses"))


# --------------------------------------------------------------------------- experiments
def central(a_override: dict | None = None) -> dict:
    a = {k: v[1] for k, v in ASSUME.items()}
    a["unk"] = 5.0
    a.update(a_override or {})
    return a


def draw_assumptions(rng: np.random.Generator) -> dict:
    a = {k: float(rng.uniform(lo, hi)) for k, (lo, _, hi) in ASSUME.items()}
    a["unk"] = float(rng.choice([3.0, 5.0, 7.0]))
    return a


def simulate(t: dict, ctx: dict, name: str, h: float, refi: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``N_DRAWS`` cascades of one scenario: per draw, the failures caused and their debt; per company, its share of
    draws in failure."""
    rng = np.random.default_rng([RNG_SEED, zlib.crc32(f"{name}|{h}|{refi}".encode())])
    shock = SCENARIOS[name]
    draws, firms = [], Counter()
    base_fail, lost_tot = Counter(), Counter()
    for _ in range(N_DRAWS):
        ctx["val"] = yearly_values(ctx["arr"], rng)
        a = draw_assumptions(rng)
        base = run(t, ctx, ctx["val"], a, {}, h, 1.0)["failed"]  # no shock, every maturity rolled over
        res = run(t, ctx, ctx["val"], a, shock, h, refi)
        caused = {c for c in res["failed"] if c not in base and c not in shock}
        for c in base:
            base_fail[c] += 1
        for c in caused:
            firms[c] += 1
        for c, l in res["lost"].items():
            lost_tot[c] += l
        dd = debt_in_default(t, caused)
        dl = debt_in_default(t, {k for k, s in shock.items() if s >= 1.0})
        g_tot, g_loss = gpu_loss(t, caused, a["life"], h)
        lay = Counter()
        for c, l in res["lost"].items():
            lay[layer_of(t, c)] += l
        rounds = max([r for r, _ in res["failed"].values()] + [0])
        draws.append(dict(n_failed=len(caused), rounds=rounds,
                          chipmaker_failed=int(any(c in CHIPMAKERS for c in caused)),
                          **{f"debt_{k}": v for k, v in dd.items()}, debt_of_failed_labs_mid=dl["mid"],
                          gpu_secured=g_tot, gpu_uncovered=g_loss,
                          **{f"lost_{k}": lay.get(k, 0.0) for k in GROUPS}))
    d = pd.DataFrame(draws)
    f = pd.DataFrame([dict(company=c, layer=layer_of(t, c), region=str(t["nodes"]["region"].get(c, "")),
                           share_failed=firms[c] / N_DRAWS, share_failed_without_shock=base_fail[c] / N_DRAWS,
                           lost_revenue_mean_bn_per_year=lost_tot[c] / N_DRAWS,
                           tested=("accounts" if c in t["fin"].index else "concentration rule"
                                   if c in LEDGER_ONLY else "not tested"))
                      for c in sorted(set(lost_tot) | set(firms))])
    return d, f


def central_path(t: dict, ctx: dict, name: str, h: float, refi: float, a: dict | None = None) -> pd.DataFrame:
    """The cascade at central values, round by round, with each company's lost revenue and reason."""
    ctx["val"] = yearly_values(ctx["arr"], None)
    a = a or central()
    res = run(t, ctx, ctx["val"], a, SCENARIOS[name], h, refi)
    rows = []
    for c, l in sorted(res["lost"].items(), key=lambda kv: -kv[1]):
        r, why = res["failed"].get(c, (None, ""))
        rows.append(dict(company=c, layer=layer_of(t, c), region=str(t["nodes"]["region"].get(c, "")),
                         lost_bn_per_year=round(l, 3), failed=c in res["failed"], round=r, reason=why,
                         tested=("accounts" if c in t["fin"].index else "concentration rule"
                                 if c in LEDGER_ONLY else "not tested")))
    for c, (r, why) in res["failed"].items():
        if c not in res["lost"]:
            rows.insert(0, dict(company=c, layer=layer_of(t, c), region=str(t["nodes"]["region"].get(c, "")),
                                lost_bn_per_year=0.0, failed=True, round=r, reason=why, tested="shock"))
    return pd.DataFrame(rows)


def summarize(d: pd.DataFrame) -> dict:
    q = lambda s: [round(float(np.percentile(s, x)), 3) for x in (5, 50, 95)]  # noqa: E731
    return dict(n_failed_p5_p50_p95=q(d["n_failed"]), rounds_p50=float(np.median(d["rounds"])),
                share_draws_chipmaker_failed=round(float(d["chipmaker_failed"].mean()), 3),
                debt_of_failed_labs_mid=round(float(d["debt_of_failed_labs_mid"].iloc[0]), 3),
                debt_in_default_mid_p5_p50_p95=q(d["debt_mid"]), debt_in_default_low_p50=q(d["debt_low"])[1],
                debt_in_default_high_p50=q(d["debt_high"])[1],
                unpublished_holders_mid_p50=q(d["debt_unpublished_holders_mid"])[1],
                european_lenders_mid_p50=q(d["debt_european_lenders_mid"])[1],
                european_borrowers_mid_p50=q(d["debt_european_borrowers_mid"])[1],
                european_borrowers_mid_p95=q(d["debt_european_borrowers_mid"])[2],
                off_balance_mid_p50=q(d["debt_off_balance_mid"])[1],
                gpu_secured_p50=q(d["gpu_secured"])[1], gpu_uncovered_p50=q(d["gpu_uncovered"])[1],
                **{f"lost_{k}_bn_per_year_p50": q(d[f"lost_{k}"])[1] for k in GROUPS})


def sensitivity(t: dict, ctx: dict) -> pd.DataFrame:
    """The OpenAI scenario at central values, each assumption moved to its low and its high end in turn."""
    rows = []
    for refi in REFI:
        for h in HORIZONS:
            base = central_path(t, ctx, "openai", h, refi)
            rows.append(dict(assumption="central", value="", horizon=h, refi=refi,
                             failed=";".join(sorted(base[base.failed & (base.tested != "shock")].company))))
            for k, (lo, _, hi) in ASSUME.items():
                for v in (lo, hi):
                    pth = central_path(t, ctx, "openai", h, refi, central({k: v}))
                    rows.append(dict(assumption=k, value=v, horizon=h, refi=refi,
                                     failed=";".join(sorted(pth[pth.failed & (pth.tested != "shock")].company))))
    s = pd.DataFrame(rows)
    s["n_failed"] = s["failed"].map(lambda x: len(x.split(";")) if x else 0)
    return s


def time_vs_money(firms: pd.DataFrame) -> pd.DataFrame:
    """Seller by seller, for OpenAI's default over one year: the dependence ratio in time of ``csai.dependence``
    (``results/dependence/stress_relations.csv``) beside the share of draws in which this module finds the seller
    failing, at each roll-over level, with the reason when the two readings part."""
    sr = pd.read_csv(ROOT / "results" / "dependence" / "stress_relations.csv")
    sr = sr[sr["scenario"] == "openai_default"].drop_duplicates("dependant").set_index("dependant")
    f = firms[(firms["scenario"] == "openai") & (firms["horizon_years"] == 1)]
    share = {r: f[f["refi"] == r].set_index("company")["share_failed"] for r in REFI}
    tested = f.drop_duplicates("company").set_index("company")["tested"]
    rows = []
    for c in sorted(set(sr.index) | set(f["company"])):
        if c in LABS:
            continue
        ratio = float(sr["ratio_p50"].get(c, np.nan))
        exposed = None if np.isnan(ratio) else bool(ratio > 1)
        s = {r: float(share[r].get(c, 0.0)) for r in REFI}
        how = tested.get(c, "not tested")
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
        rows.append(dict(company=c, ratio_time_p50=None if exposed is None else round(ratio, 3),
                         exposed_in_time=exposed,
                         share_failed_refi_100=round(s[1.0], 3), share_failed_refi_50=round(s[0.5], 3),
                         share_failed_refi_0=round(s[0.0], 3), tested_in_money=how,
                         diverge=bool(exposed is not None and how != "not tested"
                                      and (exposed != open_fail or exposed != closed_fail)),
                         reason=why))
    return pd.DataFrame(rows)


def main() -> None:
    t = load()
    ctx = make_context(t)
    OUT.mkdir(parents=True, exist_ok=True)
    summ, allf = [], []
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
    flat = summary.copy()
    for col in [c for c in flat.columns if flat[c].map(lambda x: isinstance(x, list)).any()]:
        for i, p in enumerate(("p5", "p50", "p95")):
            flat[col.replace("_p5_p50_p95", "") + "_" + p] = flat[col].map(lambda x, i=i: x[i])
        flat = flat.drop(columns=col)
    flat.to_csv(OUT / "scenarios.csv", index=False)
    firms.to_csv(OUT / "firms.csv", index=False)
    paths = []
    for name in SCENARIOS:
        for h in HORIZONS:
            for refi in REFI:
                pth = central_path(t, ctx, name, h, refi)
                pth.insert(0, "refi", refi)
                pth.insert(0, "horizon_years", h)
                pth.insert(0, "scenario", name)
                paths.append(pth)
    pd.concat(paths, ignore_index=True).to_csv(OUT / "central_paths.csv", index=False)
    sens = sensitivity(t, ctx)
    sens.to_csv(OUT / "sensitivity.csv", index=False)
    tvm = time_vs_money(firms)
    tvm.to_csv(OUT / "time_vs_money_openai.csv", index=False)
    out = dict(seed=RNG_SEED, draws=N_DRAWS, t0="2026-12-01", horizons_years=list(HORIZONS), refi_levels=list(REFI),
               assumptions={k: list(v) for k, v in ASSUME.items()}, ledger_only=list(LEDGER_ONLY),
               tested_with_accounts=sorted(t["fin"].index),
               scenarios=json.loads(summary.to_json(orient="records")),
               unit_note="billions of US dollars; a concentration and debt measure, distinct from the dependence "
                         "ratio in time")
    (ROOT / "results" / "cascade.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    cols = ["scenario", "horizon_years", "refi", "n_failed_p50", "debt_in_default_mid_p50",
            "share_draws_chipmaker_failed", "lost_hardware_bn_per_year_p50"]
    print(flat[cols].to_string())


if __name__ == "__main__":
    main()
