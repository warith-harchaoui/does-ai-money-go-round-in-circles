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
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DEP = DATA / "dependence"
OUT = ROOT / "results" / "dependence"
RNG_SEED = 20261209
N_DRAWS = 2000
DAYS_PER_MONTH = 365.25 / 12
BACKLOG_CAP_MONTHS = 120  # beyond ten years a backlog is future revenue, not production that carries the seller

# buyer-side survival mechanism by the seller's stage (rows of survival_factors.csv)
BUYER_SURVIVAL = {"model": "S01", "cloud": "S03", "datacenter_host": "S04", "systems": "S05", "chip_design": "S06",
                  "memory": "S07", "foundry": "S08", "lithography": "S09", "data_services": "S10",
                  "application": "S11"}
SHIFT = "R11"
SCENARIOS = {
    "openai_default": "OpenAI stops paying: every seller of OpenAI loses it",
    "tsmc_halt": "TSMC stops: every buyer of TSMC loses it",
    "asml_refused": "ASML license refused: every buyer of ASML loses it",
    "us_cloud_cut_eu": "US cloud cut for European clients",
}


def load() -> dict[str, pd.DataFrame]:
    """Read the dataset's nodes and flows and the five tables of ``data/dependence``."""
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
    """One row per (buyer, seller) pair with at least one current purchase flow; amounts are not kept."""
    f = t["flows"]
    f = f[(f["kind"] == "purchase") & (f["current"].astype(str) == "True") & (f["source"] != f["target"])]
    r = f[["source", "target"]].drop_duplicates().rename(columns={"source": "buyer", "target": "seller"})
    stage = t["stages"].set_index("node")["stage"]
    region = t["nodes"].set_index("id")["region"]
    r["seller_stage"] = r["seller"].map(stage)
    r["buyer_stage"] = r["buyer"].map(stage)
    r["buyer_region"] = r["buyer"].map(region)
    r["seller_region"] = r["seller"].map(region)
    return r.sort_values(["buyer", "seller"]).reset_index(drop=True)


def _tri(rng, lo, mid, hi, n):
    return rng.triangular(lo, mid, hi, n) if hi > lo else np.full(n, float(mid))


def _logu(rng, lo, hi, n):
    return np.exp(rng.uniform(np.log(lo), np.log(hi), n)) if hi > lo else np.full(n, float(lo))


def _rng(key: str) -> np.random.Generator:
    return np.random.default_rng([RNG_SEED, zlib.crc32(key.encode())])


def draws(t: dict[str, pd.DataFrame], r: pd.DataFrame, cut: set[tuple[str, str]] | None = None,
          allocation: str = "hierarchy") -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """Both directions of every relation: the inputs chosen, and the draws of the two durations and their ratio.

    With ``cut`` (a set of (buyer, seller) pairs cut together), only those relations are drawn, and a seller cut at
    the same time no longer counts as an alternative for its buyers. ``allocation`` is ``"hierarchy"`` (the lost
    client's backlog from ``backlog_allocation.csv``) or ``"equal"`` (an equal share per client of the dataset, the
    former assumption, kept for the sensitivity test).
    """
    live = r if cut is None else r[[(b, s) not in cut for b, s in zip(r["buyer"], r["seller"])]]
    rec = t["rec"].set_index("id")
    rec_stage = t["rec"][t["rec"]["scope"] == "stage"].set_index("stage")
    srec = t["srec"].set_index("stage")
    surv = t["surv"].set_index("id")
    vend = t["vend"][t["vend"]["covered"] == "yes"].set_index("vendor")
    sellers_by_buyer_stage = live.groupby(["buyer", "seller_stage"])["seller"].nunique()
    clients_by_seller = live.groupby("seller")["buyer"].nunique()
    todo = r if cut is None else r[[(b, s) in cut for b, s in zip(r["buyer"], r["seller"])]]
    lost = t["alloc"].set_index(["buyer", "seller"])["lost_backlog_bn"]
    rule = t["alloc"].set_index(["buyer", "seller"])["allocation_rule"]
    rows, ratios = [], {}
    for x in todo.itertuples(index=False):
        # buyer depends on its seller
        st = rec_stage.loc[x.seller_stage]
        alt = int(sellers_by_buyer_stage.get((x.buyer, x.seller_stage), 0)) - (1 if cut is None else 0)
        if alt > 0:  # another seller of the same stage is already in use: shift volume, never longer than the stage
            sh = rec.loc[SHIFT]
            lo, mid, hi = (min(sh[c], st[c]) for c in
                           ("t_recovery_low_days", "t_recovery_mid_days", "t_recovery_high_days"))
            rkey = SHIFT
        else:
            lo, mid, hi = st["t_recovery_low_days"], st["t_recovery_mid_days"], st["t_recovery_high_days"]
            rkey = st["id"]
        skey = BUYER_SURVIVAL[x.seller_stage]
        s = surv.loc[skey]
        key = f"{x.buyer}>{x.seller}|buyer"
        rng = _rng(key)
        tr = _tri(rng, lo, mid, hi, N_DRAWS)
        ts = np.maximum(_logu(rng, s["t_survival_low_days"], s["t_survival_high_days"], N_DRAWS), 1.0)
        ratios[key] = tr / ts
        rows.append(dict(dependant=x.buyer, holder=x.seller, direction="buyer_on_seller", stage=x.seller_stage,
                         dependant_region=x.buyer_region, holder_region=x.seller_region, alternatives=alt,
                         recovery_row=rkey, survival_row=skey, allocation_rule="", _tr=tr, _ts=ts, key=key))
        # seller depends on its client
        others = int(clients_by_seller.get(x.seller, 0)) - (1 if cut is None else 0)
        q = srec.loc[x.seller_stage]
        key = f"{x.buyer}>{x.seller}|seller"
        rng = _rng(key)
        tr = _tri(rng, q["t_recovery_low_days"], q["t_recovery_mid_days"], q["t_recovery_high_days"], N_DRAWS)
        if x.seller in vend.index:
            v = vend.loc[x.seller]
            skey = f"vendor:{x.seller}"
            lo = v["cash_months"]
            if allocation == "equal":
                kept = v["backlog_months"] * others / (others + 1)
                arule = "equal"
            else:  # every client of this seller cut at the same time leaves with its share
                gone = [(x.buyer, x.seller)] if cut is None else [(b, x.seller) for b, s in cut if s == x.seller]
                kept = max(v["backlog_bn"] - sum(lost.get(g, 0.0) for g in gone), 0.0) / v["monthly_revenue_bn"]
                arule = rule.get((x.buyer, x.seller), "equal")
            hi = min(lo + kept, BACKLOG_CAP_MONTHS)
            ts = np.maximum(_logu(rng, lo * DAYS_PER_MONTH, max(hi, lo) * DAYS_PER_MONTH, N_DRAWS), 1.0)
        else:
            skey = "V01" if others == 0 else "V02" if others <= 2 else "V03"
            arule = ""
            s = surv.loc[skey]
            ts = np.maximum(_logu(rng, s["t_survival_low_days"], s["t_survival_high_days"], N_DRAWS), 1.0)
        ratios[key] = tr / ts
        rows.append(dict(dependant=x.seller, holder=x.buyer, direction="seller_on_client", stage=x.seller_stage,
                         dependant_region=x.seller_region, holder_region=x.buyer_region, alternatives=others,
                         recovery_row=f"seller:{x.seller_stage}", survival_row=skey, allocation_rule=arule,
                         _tr=tr, _ts=ts, key=key))
    d = pd.DataFrame(rows)
    q = lambda col, p: d[col].map(lambda a: float(np.percentile(a, p)))  # noqa: E731
    d["t_recovery_p50_days"] = q("_tr", 50)
    d["t_survival_p50_days"] = q("_ts", 50)
    rr = d["key"].map(ratios)
    for p in (10, 50, 90):
        d[f"ratio_p{p}"] = rr.map(lambda a, p=p: float(np.percentile(a, p)))
    d["order_of_magnitude"] = np.floor(np.log10(d["ratio_p50"])).astype(int)
    d["deprivation_p50_days"] = np.maximum(d["_tr"].map(np.median) - d["_ts"].map(np.median), 0.0)
    d["share_draws_recovery_exceeds_survival"] = d.apply(lambda z: float(np.mean(z["_tr"] > z["_ts"])), axis=1)
    return d, ratios


def stress(t: dict[str, pd.DataFrame], r: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    """The four scenarios, each cutting its relations together and redrawn with the alternatives that remain, read
    with the Simchi-Levi test (a dependant is exposed when its recovery takes longer than its survival)."""
    pick = {
        "openai_default": (d["direction"] == "seller_on_client") & (d["holder"] == "openai"),
        "tsmc_halt": (d["direction"] == "buyer_on_seller") & (d["holder"] == "tsmc"),
        "asml_refused": (d["direction"] == "buyer_on_seller") & (d["holder"] == "asml"),
        "us_cloud_cut_eu": (d["direction"] == "buyer_on_seller") & (d["stage"] == "cloud")
                           & (d["holder_region"] == "usa") & (d["dependant_region"] == "europe"),
    }
    out, detail = [], []
    for name, m in pick.items():
        cut = {tuple(k.split("|")[0].split(">")) for k in d.loc[m, "key"]}
        s, _ = draws(t, r, cut)
        s = s[s["key"].isin(set(d.loc[m, "key"]))]
        detail.append(s.assign(scenario=name)[["scenario", "dependant", "holder", "direction", "stage",
                                                "alternatives", "t_survival_p50_days", "t_recovery_p50_days",
                                                "ratio_p50", "deprivation_p50_days"]])
        out.append(dict(
            scenario=name, description=SCENARIOS[name], relations_cut=int(len(s)),
            dependants=", ".join(sorted(s["dependant"].unique())),
            exposed_p50=int((s["t_recovery_p50_days"] > s["t_survival_p50_days"]).sum()),
            exposed_in_90pct_draws=int((s["share_draws_recovery_exceeds_survival"] >= 0.9).sum()),
            ratio_p50_median=float(s["ratio_p50"].median()) if len(s) else None,
            ratio_p50_min=float(s["ratio_p50"].min()) if len(s) else None,
            ratio_p50_max=float(s["ratio_p50"].max()) if len(s) else None,
            deprivation_p50_median_days=float(s["deprivation_p50_days"].median()) if len(s) else None,
        ))
    pd.concat(detail).round(3).to_csv(OUT / "stress_relations.csv", index=False)
    return pd.DataFrame(out)


def sensitivity(t: dict[str, pd.DataFrame], r: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    """The seller-side relations of the covered sellers, drawn again with the former equal share: relations above 1
    and median ratio, seller by seller, under both allocations of the lost client's backlog."""
    e, _ = draws(t, r, allocation="equal")
    cov = set(t["vend"].loc[t["vend"]["covered"] == "yes", "vendor"])
    out = []
    for name, x in (("hierarchy", d), ("equal", e)):
        x = x[(x["direction"] == "seller_on_client") & x["dependant"].isin(cov)]
        out.append(x.assign(allocation=name))
    x = pd.concat(out)
    g = (x.groupby(["dependant", "allocation"])
         .agg(relations=("ratio_p50", "size"), above_1=("ratio_p50", lambda a: int((a > 1).sum())),
              ratio_p50_median=("ratio_p50", "median"), t_survival_p50_median_days=("t_survival_p50_days", "median"))
         .unstack("allocation"))
    g.columns = [f"{a}_{b}" for a, b in g.columns]
    g = g.drop(columns="relations_equal").rename(columns={"relations_hierarchy": "relations"}).reset_index()
    rules = (d[d["direction"] == "seller_on_client"].groupby(["dependant", "allocation_rule"]).size()
             .unstack(fill_value=0))
    g = g.merge(rules.reindex(columns=["contract", "revenue_share", "equal"], fill_value=0).reset_index(), how="left",
                on="dependant").rename(columns={"dependant": "seller", "contract": "rule_contract",
                                                "revenue_share": "rule_revenue_share", "equal": "rule_equal"})
    return g.round(3)


def main() -> None:
    t = load()
    r = relations(t)
    d, _ = draws(t, r)
    OUT.mkdir(parents=True, exist_ok=True)
    keep = [c for c in d.columns if not c.startswith("_") and c != "key"]
    d[keep].round(3).to_csv(OUT / "ratios_by_relation.csv", index=False)
    mag = (d.groupby(["direction", "order_of_magnitude"]).size().unstack(fill_value=0)
           .reindex(columns=range(int(d["order_of_magnitude"].min()), int(d["order_of_magnitude"].max()) + 1),
                    fill_value=0))
    mag.to_csv(OUT / "relations_by_order_of_magnitude.csv")
    by_stage = (d.groupby(["direction", "stage"])
                .agg(relations=("ratio_p50", "size"), ratio_p50_median=("ratio_p50", "median"),
                     t_recovery_p50_median_days=("t_recovery_p50_days", "median"),
                     t_survival_p50_median_days=("t_survival_p50_days", "median"),
                     exposed=("share_draws_recovery_exceeds_survival", lambda a: int((a >= 0.5).sum())))
                .reset_index().round(3))
    by_stage.to_csv(OUT / "ratios_by_stage.csv", index=False)
    eu = d[(d["dependant_region"] == "europe")]
    by_eu = (eu.groupby(["direction", "holder_region"])
             .agg(relations=("ratio_p50", "size"), ratio_p50_median=("ratio_p50", "median"))
             .reset_index().round(3))
    by_eu.to_csv(OUT / "european_dependants.csv", index=False)
    st = stress(t, r, d)
    st.round(3).to_csv(OUT / "stress_test.csv", index=False)
    sens = sensitivity(t, r, d)
    sens.to_csv(OUT / "allocation_sensitivity.csv", index=False)
    summary = dict(
        relations=int(len(r)),
        rows_both_directions=int(len(d)),
        exposed_buyers_on_sellers=int(((d["direction"] == "buyer_on_seller")
                                       & (d["t_recovery_p50_days"] > d["t_survival_p50_days"])).sum()),
        exposed_sellers_on_clients=int(((d["direction"] == "seller_on_client")
                                        & (d["t_recovery_p50_days"] > d["t_survival_p50_days"])).sum()),
        orders_of_magnitude={k: {str(c): int(v) for c, v in row.items()} for k, row in mag.iterrows()},
        stress_test=json.loads(st.to_json(orient="records")),
        backlog_allocation={k: int(v) for k, v in t["alloc"]["allocation_rule"].value_counts().items()},
        allocation_sensitivity=dict(
            seller_relations=int(sens["relations"].sum()),
            above_1_hierarchy=int(sens["above_1_hierarchy"].sum()), above_1_equal=int(sens["above_1_equal"].sum())),
        seed=RNG_SEED, draws=N_DRAWS,
        unit_note="durations in days; no aggregate in dollars",
    )
    (ROOT / "results" / "dependence.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                                      encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("relations", "rows_both_directions", "exposed_buyers_on_sellers",
                                              "exposed_sellers_on_clients", "orders_of_magnitude")}, indent=1))
    print(sens.to_string())
    print(st[["scenario", "relations_cut", "exposed_p50", "ratio_p50_median", "ratio_p50_min", "ratio_p50_max",
              "deprivation_p50_median_days"]].to_string())


if __name__ == "__main__":
    main()
