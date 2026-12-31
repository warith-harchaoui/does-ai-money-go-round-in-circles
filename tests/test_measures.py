"""Tests of csai.measures on toy networks whose round trips, Finn index and Leontief tracing are computed by hand.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). No file of ``data/`` is read.

The main toy network has three companies. OpenAI buys 10 from Oracle and 2 from Nvidia, Oracle buys 6 from Nvidia,
and Nvidia invests 4 in OpenAI. By hand:

- throughflow T = max(inflow, outflow): OpenAI 12, Oracle 10, Nvidia 8;
- pairwise round trip: min(I[nvidia, openai], P[openai, nvidia]) = min(4, 2) = 2, over 18 of purchases;
- Leontief: per dollar entering OpenAI, Nvidia books 2/12 directly plus 10/12 × 6/10 through Oracle, 2/3 in all;
  Nvidia's 4 is a third of the 12 entering OpenAI, so 12 × 1/3 × 2/3 = 8/3 comes back to Nvidia, 4/27 of purchases;
- Finn on all money: a dollar leaving OpenAI or Nvidia comes back with probability 1/3; one leaving Oracle goes
  0.6 × 0.5 to OpenAI, may loop between OpenAI and Nvidia (probability 1/12 per turn) and then returns with
  probability 10/12, so 0.25 / (1 - 1/12) = 3/11; weighted by throughflow, (12/3 + 10 × 3/11 + 8/3) / 30 = 31/99.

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

import numpy as np
import pandas as pd
import pytest

from csai import measures as m


def toy_flows() -> pd.DataFrame:
    """The toy network of the module docstring, one flow per row, amounts in the ``stock_mid`` column."""
    return pd.DataFrame([
        {"flow_id": "T1", "source": "openai", "target": "oracle", "kind": "purchase", "stock_mid": 10.0, "yearly_mid": 0.0},
        {"flow_id": "T2", "source": "openai", "target": "nvidia", "kind": "purchase", "stock_mid": 2.0, "yearly_mid": 0.0},
        {"flow_id": "T3", "source": "oracle", "target": "nvidia", "kind": "purchase", "stock_mid": 6.0, "yearly_mid": 0.0},
        {"flow_id": "T4", "source": "nvidia", "target": "openai", "kind": "investment", "stock_mid": 4.0, "yearly_mid": 0.0},
    ])


def ids() -> list[str]:
    """Company ids for :func:`csai.measures.core`, which needs the labs and the concentration sellers among them."""
    return sorted(set(m.LABS) | set(m.CONCENTRATION_SELLERS))


# ---------------------------------------------------------------- Finn's cycling index
def test_finn_simple_loop():
    """A → B → C → A with C passing on half its throughflow: every node returns half a dollar, FCI = 0.5."""
    F = np.array([[0, 10, 0], [0, 0, 10], [5, 0, 0]], dtype=float)
    assert m.finn_cycling_index(F) == pytest.approx(0.5)


def test_finn_chain_has_no_cycle():
    """A chain without a loop recycles nothing."""
    F = np.array([[0, 10, 0], [0, 0, 10], [0, 0, 0]], dtype=float)
    assert m.finn_cycling_index(F) == pytest.approx(0.0)


def test_finn_closed_loop_is_one():
    """Two firms paying each other the same sum, nothing in or out: the limit, a return share of 1."""
    F = np.array([[0, 5], [5, 0]], dtype=float)
    assert m.finn_cycling_index(F) == pytest.approx(1.0, abs=1e-6)


def test_finn_toy_network():
    """All money of the toy network (purchases plus the investment): 31/99, worked out in the module docstring."""
    v = toy_flows().stock_mid
    P, I = m.matrices(toy_flows(), v, ["openai", "oracle", "nvidia"])
    assert m.finn_cycling_index(P + I) == pytest.approx(31 / 99)


# ---------------------------------------------------------------- matrices, round trips, Leontief
def test_matrices_sum_repeated_pairs():
    """Two flows between the same pair go into one cell; an undisclosed flow (NaN) counts 0."""
    fc = pd.DataFrame({"source": ["a", "a", "a"], "target": ["b", "b", "b"], "kind": ["purchase"] * 3})
    P, I = m.matrices(fc, pd.Series([1.0, 2.0, np.nan]), ["a", "b"])
    assert P[0, 1] == pytest.approx(3.0)
    assert I.sum() == 0


def test_round_trips_pairwise_bound():
    """The pairwise bound is the smaller of what a invested in b and what b bought back from a."""
    P = np.array([[0, 0], [2, 0]], dtype=float)   # b buys 2 from a
    I = np.array([[0, 4], [0, 0]], dtype=float)   # a invests 4 in b
    back = m.round_trips(P, I)
    assert back[0, 1] == pytest.approx(2.0)
    assert back.sum() == pytest.approx(2.0)


def test_leontief_toy_network():
    """Leontief tracing of the toy network: multiplier 18/12, Nvidia gets 8/3 back, 4/27 of purchases."""
    fc = toy_flows()
    P, I = m.matrices(fc, fc.stock_mid, ["openai", "oracle", "nvidia"])
    leo = m.leontief_money(P, I)
    assert leo["multiplier"] == pytest.approx(1.5)
    assert leo["seller_roundtrip"][2] == pytest.approx(8 / 3)
    assert leo["roundtrip_dollars"] == pytest.approx(8 / 3)
    assert leo["roundtrip_share"] == pytest.approx(4 / 27)
    assert list(leo["sales"]) == pytest.approx([0.0, 10.0, 8.0])


def test_core_toy_network():
    """Every headline of :func:`csai.measures.core` on the toy network, against the hand computation."""
    fc = toy_flows()
    c = m.core(fc, fc.stock_mid, ids())
    assert c["total_purchases"] == pytest.approx(18.0)
    assert c["total_investments"] == pytest.approx(4.0)
    # OpenAI buys 12 of the 18; Anthropic nothing
    assert c["labs_share_of_purchases"] == pytest.approx(12 / 18)
    assert c["roundtrip_dollars"] == pytest.approx(2.0)
    assert c["roundtrip_share_of_purchases"] == pytest.approx(2 / 18)
    assert c["roundtrip_share_of_investments"] == pytest.approx(0.5)
    assert c["leontief_roundtrip_share"] == pytest.approx(4 / 27)
    assert c["fci_all_money"] == pytest.approx(31 / 99)
    # purchases alone have no loop: OpenAI → Oracle → Nvidia stops at Nvidia
    assert c["fci_purchases_only"] == pytest.approx(0.0)
    # buyers' shares 12/18 and 6/18: HHI = 4/9 + 1/9 = 5/9
    assert c["hhi_buyers"] == pytest.approx(5 / 9)
    # Nvidia's buyers: OpenAI 2, Oracle 6, shares 1/4 and 3/4, HHI 5/8, 1.6 effective buyers
    assert c["seller_effective_buyers"]["nvidia"] == pytest.approx(1.6)
    assert np.isnan(c["seller_effective_buyers"]["amd"])
    # OpenAI's coverage: 4 of equity from Nvidia, a supplier; 2 bought from Nvidia, its investor; 12 bought in all
    cov = c["lab_coverage"]["openai"]
    assert cov["equity_from_suppliers"] == pytest.approx(4.0)
    assert cov["coverage_same_firms"] == pytest.approx(2.0)
    assert cov["coverage_all"] == pytest.approx(4 / 12)
    assert np.isnan(c["lab_coverage"]["anthropic"]["coverage_all"])


def test_roundtrip_published_only():
    """With OpenAI's purchase from Nvidia estimated, the published network keeps Oracle's two purchases and Nvidia's
    stake: no round trip is left, over 16 of published purchases; every amount gives the 2 / 18 of the toy network."""
    fc = toy_flows().assign(proof=["reported", "estimated", "reported", "reported"])
    for r in ("low", "high"):
        fc[f"stock_{r}"], fc[f"yearly_{r}"] = fc.stock_mid, fc.yearly_mid
    t = m.roundtrip_published_only(fc, ids()).set_index(["horizon_years", "reading"])
    row = t.loc[(1, "mid")]
    assert row.n_purchases_published == 2 and row.n_investments_published == 1
    assert row.purchases_published_bn == pytest.approx(16.0)
    assert row.investments_published_bn == pytest.approx(4.0)
    assert row.roundtrip_published_bn == pytest.approx(0.0)
    assert row.share_all_amounts == pytest.approx(2 / 18)
    # every amount published: the two readings meet
    fc["proof"] = "reported"
    row = m.roundtrip_published_only(fc, ids()).set_index(["horizon_years", "reading"]).loc[(5, "high")]
    assert row.share_published_network == pytest.approx(2 / 18)
    assert row.share_published_over_all_purchases == pytest.approx(2 / 18)


def test_value_counts_yearly_part_h_years():
    """``value`` adds the yearly part H times to the one-off part."""
    df = pd.DataFrame({"stock_mid": [2.0, np.nan], "yearly_mid": [1.0, np.nan]})
    v = m.value(df, "mid", 5)
    assert v.iloc[0] == pytest.approx(7.0)
    assert np.isnan(v.iloc[1])


# ---------------------------------------------------------------- the inventory of the companies
def test_node_inventory():
    """Flows counted per company, a self-flow once; a value older than two years at the study date is stale."""
    nodes = pd.DataFrame({
        "id": ["a", "b", "c"], "label": ["A", "B", "C"], "layer": ["models", "compute", "hardware"],
        "region": ["usa"] * 3, "country": ["usa"] * 3, "value_measure": ["valuation", "market cap", "none"],
        "value_bn_usd": [1.0, 2.0, np.nan], "value_date": ["2024-12-19", "2024-12-20", np.nan]})
    fc = pd.DataFrame({"source": ["a", "a", "b"], "target": ["b", "a", "a"], "current": [True, False, True]})
    t = m.node_inventory(nodes, fc, as_of="2026-12-20").set_index("id")
    assert t.n_flows.to_dict() == {"a": 3, "b": 2, "c": 0}
    assert t.n_flows_current.to_dict() == {"a": 2, "b": 2, "c": 0}
    # 2024-12-19 is more than two years before 2026-12-20; 2024-12-20 is exactly two years; no date is not stale
    assert t.value_stale.to_dict() == {"a": True, "b": False, "c": False}


# ---------------------------------------------------------------- the finance layer (decision 82 of the census)
def with_fund() -> pd.DataFrame:
    """The toy network with layers, plus a fund that puts 6 into OpenAI: money that enters from outside."""
    lay = {"openai": "models", "oracle": "compute", "nvidia": "hardware", "fund": "finance"}
    fc = pd.concat([toy_flows(), pd.DataFrame([{"flow_id": "T5", "source": "fund", "target": "openai", "kind": "investment",
                                                    "stock_mid": 6.0, "yearly_mid": 0.0}])], ignore_index=True)
    return fc.assign(source_layer=fc.source.map(lay), target_layer=fc.target.map(lay))


def test_in_system_leaves_out_the_funds():
    """Only the fund's flow is outside the system; flows without layer columns are all in it."""
    assert m.in_system(with_fund()).tolist() == [True, True, True, True, False]
    assert m.in_system(toy_flows()).all()


def test_core_ignores_fund_money():
    """A fund's investment changes no core measure: purchases, round trips, Finn, Leontief and coverage stay those of
    the toy network; the investments counted stay Nvidia's 4."""
    fc = with_fund()
    c, c0 = m.core(fc, fc.stock_mid, ids() + ["fund"]), m.core(toy_flows(), toy_flows().stock_mid, ids())
    assert c["total_investments"] == pytest.approx(4.0)
    for k in ("total_purchases", "roundtrip_share_of_purchases", "roundtrip_share_of_investments", "fci_all_money",
              "leontief_roundtrip_share", "leontief_multiplier", "effective_buyers"):
        assert c[k] == pytest.approx(c0[k]), k
    assert c["lab_coverage"]["openai"]["coverage_all"] == pytest.approx(4 / 12)


def test_layer_matrix_has_a_finance_row():
    """The fund's investment is read in the layer matrix of investments, in the finance row."""
    fc = with_fund()
    mat = m.layer_matrix(fc, fc.stock_mid, m.LAYERS, "investment")
    assert mat.loc["finance", "models"] == pytest.approx(6.0)
    assert mat.loc["hardware", "models"] == pytest.approx(4.0)
    assert mat.loc["finance"].sum() == pytest.approx(6.0)


def test_state_fund_investments():
    """A state fund's row under its vehicle counts in the finance block; a vehicle that is not a fund does not."""
    nodes = pd.DataFrame({"id": ["f", "c", "g"], "layer": ["finance", "models", "compute"]})
    row = {"kind": "investment", "current": True, "direction": "pays_vers_entreprise", "disclosed": True,
               "stock_mid": 1.0, "yearly_mid": 0.0}
    fs = pd.DataFrame([dict(row, vehicle="f", company="c"), dict(row, vehicle="etat", company="g", stock_mid=2.0)])
    out = m.state_fund_investments(fs, nodes)
    assert out["state_fund_investments_current"] == 1
    assert out["state_fund_investments_disclosed"] == 1
    assert out["state_fund_bn_mid_H1"] == pytest.approx(1.0)
