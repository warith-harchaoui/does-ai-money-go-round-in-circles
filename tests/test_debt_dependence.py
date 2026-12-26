"""Tests of csai.debt and csai.dependence on tiny hand-built tables.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). No file of ``data/`` is read: the debt test that
needs ``tranches.csv`` writes a two-line one in a temporary folder and points ``csai.debt.CUR`` at it.

``csai.debt.load_instruments`` and ``csai.dependence.load`` read their files by fixed paths; they are left to
``make check`` and to the results manifest. Their computations are tested one level below, on the functions they call.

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

from csai import debt as dbt
from csai import dependence as dep


# ---------------------------------------------------------------- csai.debt
def test_usd_per_unit():
    """Dollars per unit: 1 for the dollar, the inverse peg for the riyal, ECB cross rate on or before the date."""
    fx = pd.DataFrame({"USD": [1.10, 1.20], "JPY": [160.0, 150.0], "EUR": [1.0, 1.0]},
                      index=pd.to_datetime(["2026-09-29", "2026-10-02"]))
    assert dbt.usd_per_unit(fx, "USD", "2026-10-01") == 1.0
    assert dbt.usd_per_unit(fx, "SAR", "2026-10-01") == pytest.approx(1 / 3.75)
    # 1 October falls between two quotes: the rate of 29 September applies
    assert dbt.usd_per_unit(fx, "EUR", "2026-10-01") == pytest.approx(1.10)
    assert dbt.usd_per_unit(fx, "JPY", "2026-10-02") == pytest.approx(1.20 / 150.0)


def instruments() -> pd.DataFrame:
    """Four rows of one borrower: direct debt, AI-era debt, legacy debt and an undrawn line."""
    return pd.DataFrame({
        "debt_id": ["D1", "D2", "D3", "D4"], "final_borrower": ["x"] * 4,
        "layer": ["debt", "debt", "debt", "undrawn"], "status": ["active"] * 4,
        "ai_link": ["direct", "ai_era", "legacy", "direct"], "off_balance": [True, False, False, False],
        "bn_low": [0.0, 2.0, 4.0, 0.0], "bn_mid": [1.0, 2.0, 4.0, 3.0], "bn_high": [1.5, 2.0, 4.0, 3.0],
        "proof": ["reported", "estimated", "reported", "reported"],
        "source_type": ["primary", "press", "primary", "primary"]}).assign(
        counted=lambda d: (d.layer == "debt") & (d.status == "active"))


def test_readings_three_levels():
    """Low: direct rows at low; mid: direct and AI-era at mid; high: every counted row at high plus undrawn."""
    r = dbt.readings(instruments()).loc["x"]
    assert r.debt_low == pytest.approx(0.0)
    assert r.debt_mid == pytest.approx(3.0)
    assert r.debt_high == pytest.approx(1.5 + 2.0 + 4.0 + 3.0)
    assert r.off_balance_mid == pytest.approx(1.0)
    assert r.balance_sheet_mid == pytest.approx(2.0)
    assert r.legacy_mid == pytest.approx(4.0)
    assert r.undrawn_high == pytest.approx(3.0)
    assert r.n_rows_counted == 3
    assert r.reported_share_mid == pytest.approx(1 / 3)
    assert r.primary_source_share_mid == pytest.approx(1 / 3)


def test_split_shares():
    """``split`` sums the mid debt per group, counts the rows and gives each group's share, largest first."""
    s = dbt.split(instruments(), "ai_link")
    # direct (1 + 3) and legacy (4) tie: the stable sort keeps the alphabetical order of the groups
    assert list(s.index) == ["direct", "legacy", "ai_era"]
    assert s.loc["direct", "bn_mid"] == pytest.approx(4.0)
    assert s.loc["direct", "n"] == 2
    assert s.share_mid.sum() == pytest.approx(1.0)


def test_maturity_shares(tmp_path, monkeypatch):
    """Share due by 2030: from the tranches when given, else 1 or 0 from the maturity years, else unknown."""
    pd.DataFrame({"offering_key": ["k", "k"], "maturity_year": [2028, 2035],
                      "principal_ccy_bn": [1.0, 3.0]}).to_csv(tmp_path / "tranches.csv", index=False)
    monkeypatch.setattr(dbt, "CUR", tmp_path)
    d = pd.DataFrame({"tranche_keys": ["k", np.nan, np.nan, np.nan], "maturity_first": [np.nan, 2027, 2031, 2028],
                          "maturity_last": [np.nan, 2029, 2035, 2033]})
    s = dbt.maturity_shares(d)
    assert s.iloc[0] == pytest.approx(0.25)
    assert s.iloc[1] == 1.0
    assert s.iloc[2] == 0.0
    assert np.isnan(s.iloc[3])


# ---------------------------------------------------------------- csai.dependence
def dep_tables() -> dict[str, pd.DataFrame]:
    """One buyer, two cloud sellers; every range is empty, so each draw repeats its value and ratios are exact."""
    rec = pd.DataFrame([
        {"id": "R02", "scope": "stage", "stage": "cloud", "t_recovery_low_days": 180, "t_recovery_mid_days": 180,
             "t_recovery_high_days": 180},
        {"id": dep.SHIFT, "scope": "shift", "stage": "", "t_recovery_low_days": 30, "t_recovery_mid_days": 30,
             "t_recovery_high_days": 30}])
    srec = pd.DataFrame([{"stage": "cloud", "t_recovery_low_days": 90, "t_recovery_mid_days": 90, "t_recovery_high_days": 90}])
    surv = pd.DataFrame([
        {"id": "S03", "t_survival_low_days": 10, "t_survival_high_days": 10},
        {"id": "V01", "t_survival_low_days": 45, "t_survival_high_days": 45},
        {"id": "V02", "t_survival_low_days": 90, "t_survival_high_days": 90},
        {"id": "V03", "t_survival_low_days": 180, "t_survival_high_days": 180}])
    flows = pd.DataFrame({"source": ["b", "b", "b", "b"], "target": ["s1", "s2", "s1", "b"],
                              "kind": ["purchase", "purchase", "purchase", "purchase"],
                              "current": [True, True, False, True]})
    return {
        "nodes": pd.DataFrame({"id": ["b", "s1", "s2"], "region": ["europe", "usa", "usa"]}), "flows": flows,
        "stages": pd.DataFrame({"node": ["s1", "s2"], "stage": ["cloud", "cloud"]}), "rec": rec, "srec": srec, "surv": surv,
        "vend": pd.DataFrame(columns=["vendor", "covered"]),
        "alloc": pd.DataFrame(columns=["buyer", "seller", "lost_backlog_bn", "allocation_rule"])}


def test_relations_keep_current_purchases_between_two_companies():
    """One relation per (buyer, seller) pair; a self-flow and a past flow add nothing."""
    r = dep.relations(dep_tables())
    assert list(zip(r.buyer, r.seller)) == [("b", "s1"), ("b", "s2")]
    assert list(r.buyer_region) == ["europe", "europe"]
    assert list(r.seller_stage) == ["cloud", "cloud"]


def test_draws_ratios_by_hand():
    """Buyer side: shift to the other cloud, 30 days / 10 days = 3; seller side: 90 days / 45 days (no other client) = 2."""
    t = dep_tables()
    d, ratios = dep.draws(t, dep.relations(t))
    row = d.set_index(["dependant", "holder", "direction"])
    b = row.loc[("b", "s1", "buyer_on_seller")]
    assert b.recovery_row == dep.SHIFT
    assert b.alternatives == 1
    assert b.ratio_p50 == pytest.approx(3.0)
    assert b.order_of_magnitude == 0
    assert b.deprivation_p50_days == pytest.approx(20.0)
    assert b.share_draws_recovery_exceeds_survival == 1.0
    s = row.loc[("s1", "b", "seller_on_client")]
    assert s.survival_row == "V01"
    assert s.ratio_p50 == pytest.approx(2.0)
    assert len(ratios["b>s1|buyer"]) == dep.N_DRAWS


def test_cut_removes_the_alternative():
    """Both clouds cut together: no other cloud is left, the buyer takes the stage's 180 days, a ratio of 18."""
    t = dep_tables()
    d, _ = dep.draws(t, dep.relations(t), cut={("b", "s1"), ("b", "s2")})
    b = d[(d.direction == "buyer_on_seller") & (d.holder == "s1")].iloc[0]
    assert b.alternatives == 0
    assert b.recovery_row == "R02"
    assert b.ratio_p50 == pytest.approx(18.0)
    assert b.order_of_magnitude == 1


def test_draw_laws_with_empty_range():
    """An empty range repeats its value and leaves the generator untouched."""
    rng = np.random.default_rng(0)
    assert (dep._tri(rng, 5, 5, 5, 3) == 5).all()
    assert (dep._logu(rng, 7, 7, 3) == 7).all()
    assert np.random.default_rng(0).random() == rng.random()
    x = dep._logu(np.random.default_rng(1), 1, 100, 1000)
    assert x.min() >= 1 and x.max() <= 100
