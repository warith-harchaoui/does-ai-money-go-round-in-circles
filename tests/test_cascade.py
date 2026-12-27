"""Tests of csai.cascade on a toy chain: a lab stops paying, one seller falls, it drags a second one, then it stops.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). No file of ``data/`` is read: the tables that
``csai.cascade.load`` returns are built by hand, with the columns ``make_context`` and ``run`` read.

The chain: OpenAI pays Nscale 10 a year, Nscale pays Lambda 5 a year, Lambda pays Nvidia 1 a year, Meta pays Nvidia
100 a year. Nscale and Lambda have no published accounts (``DATASET_ONLY``): each fails when the failed buyers hold at
least ``theta`` (0.5 at the central value) of the promises it receives. Nvidia has accounts and a large cushion.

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

from csai import cascade as cs


def promise(source: str, target: str, yearly: float) -> dict:
    """One current, firm, reported yearly promise of ``yearly`` billions a year, with the columns the cascade reads."""
    return {"source": source, "target": target, "firm": True, "stock_low": 0.0, "stock_mid": 0.0, "stock_high": 0.0,
                "yearly_low": yearly, "yearly_mid": yearly, "yearly_high": yearly, "years_published": np.nan,
                "proof": "reported", "disclosed": True, "source_layer": "x", "target_layer": "y"}


def tables(extra: list[dict] | None = None, fin: dict | None = None, ins: list[dict] | None = None,
           gexp: dict | None = None) -> dict:
    """The tables of ``csai.cascade.load``, for the toy chain of the module docstring plus ``extra`` promises."""
    p = pd.DataFrame([promise("openai", "nscale", 10.0), promise("nscale", "lambda", 5.0),
                      promise("lambda", "nvidia", 1.0), promise("meta", "nvidia", 100.0)] + (extra or []))
    fin = fin or {"nvidia": {"liquidity_bn": 50.0, "ocf_bn": 60.0, "revenue_bn": 100.0, "prepay_next_bn": np.nan}}
    ins_cols = ["debt_id", "counted", "final_borrower", "bn_mid", "bn_high", "maturity_first", "maturity_last", "layer",
                "status", "guarantor"]
    return {
        "p": p,
        "nodes": pd.DataFrame({"value_bn_usd": [3000.0], "region": ["usa"], "layer": ["hardware"]}, index=["nvidia"]),
        "fin": pd.DataFrame.from_dict(fin, orient="index"),
        "ins": pd.DataFrame(ins or [], columns=ins_cols),
        "sched": pd.DataFrame(columns=["borrower", "as_of", "period", "period_end", "principal_bn_usd"]),
        "alloc": {}, "backlog": pd.Series(dtype=float), "gexp": gexp or {}}


def cascade(t: dict, shock: dict, h: float = 1.0, refi: float = 1.0) -> dict:
    """Run one cascade of ``t`` at the central values of every assumption."""
    ctx = cs.make_context(t)
    ctx["val"] = cs.yearly_values(ctx["arr"], None)
    return cs.run(ctx, ctx["val"], cs.central(), shock, h, refi)


def test_guarantee_counts_what_it_exposes_at_each_horizon():
    """A guarantee counts at its filed exposure for a horizon, and at its cap where none is filed."""
    g = {"debt_id": "D1", "counted": False, "final_borrower": "openai", "bn_mid": 40.0, "bn_high": 40.0,
         "maturity_first": np.nan, "maturity_last": np.nan, "layer": "contingent", "status": "active",
         "guarantor": "nvidia"}
    ctx = cs.make_context(tables(ins=[g], gexp={("D1", 1): 0.0}))
    assert ctx["guar"] == [("openai", "nvidia", {1: 0.0, 2: 40.0})]
    # paid at one year: nothing, so Nvidia's cover is the same as without the guarantee
    t = tables(ins=[g], gexp={("D1", 1): 0.0})
    assert "nvidia" not in cascade(t, {"openai": 1.0})["failed"]


def test_chain_of_two_failures_then_stops():
    """OpenAI stops: Nscale falls in round 1, Lambda in round 2, Nvidia holds and the cascade stops."""
    res = cascade(tables(), {"openai": 1.0})
    assert {c: r for c, (r, _) in res["failed"].items()} == {"openai": 0, "nscale": 1, "lambda": 2}
    # last round: Nscale lost OpenAI's 10, Lambda Nscale's 5, Nvidia Lambda's 1
    assert res["lost"] == pytest.approx({"nscale": 10.0, "lambda": 5.0, "nvidia": 1.0})
    assert res["half"] == set()


def test_second_seller_holds_when_diversified():
    """With a second buyer paying Lambda 20 a year, the failed buyers hold 5/25 < theta: the chain stops at Nscale."""
    res = cascade(tables(extra=[promise("meta", "lambda", 20.0)]), {"openai": 1.0})
    assert set(res["failed"]) == {"openai", "nscale"}


def test_half_payment_is_not_a_failure():
    """A lab paying half is not failed; its seller loses half and falls below theta: 5/10 = 0.5 is enough."""
    res = cascade(tables(), {"openai": 0.5})
    assert "openai" not in res["failed"]
    assert res["half"] == {"openai"}
    assert res["lost"]["nscale"] == pytest.approx(5.0)
    assert "nscale" in res["failed"]


def test_seller_with_accounts_fails_on_its_cover():
    """A seller with accounts and no cushion fails when the debt falling due is not rolled over (refi = 0)."""
    fin = {"nvidia": {"liquidity_bn": 0.0, "ocf_bn": 0.0, "revenue_bn": 1.0, "prepay_next_bn": np.nan}}
    ins = [{"counted": True, "final_borrower": "nvidia", "bn_mid": 10.0, "bn_high": 10.0, "maturity_first": 2027.0,
                "maturity_last": 2027.0, "layer": "debt", "status": "active", "guarantor": np.nan}]
    t = tables(fin=fin, ins=ins)
    assert "nvidia" not in cascade(t, {"openai": 1.0}, refi=1.0)["failed"]
    assert cascade(t, {"openai": 1.0}, refi=0.0)["failed"]["nvidia"][0] == 3


def test_principal_due_spreads_each_instrument():
    """10 maturing in 2027 is spread over 2027; at one year from T0 (Dec. 2026) the part due is 10 × 11/12."""
    ins = [{"counted": True, "final_borrower": "x", "bn_mid": 10.0, "bn_high": 10.0, "maturity_first": 2027.0,
                "maturity_last": 2027.0, "layer": "debt", "status": "active", "guarantor": np.nan},
           {"counted": True, "final_borrower": "y", "bn_mid": 10.0, "bn_high": 10.0, "maturity_first": np.nan,
                "maturity_last": np.nan, "layer": "debt", "status": "active", "guarantor": np.nan}]
    t = tables(ins=ins)
    assert cs.principal_due(t, "x", 1.0) == pytest.approx(10.0 * (cs.T0 + 1 - 2027))
    # no known maturity: spread over five years from T0, one fifth falls due in a year
    assert cs.principal_due(t, "y", 1.0) == pytest.approx(2.0)
    assert cs.principal_due(t, "z", 1.0) == 0.0


def test_yearly_values_central():
    """Central value: a one-off promise over five years when no duration is published, plus its yearly part."""
    p = pd.DataFrame([promise("a", "b", 1.0)])
    p.loc[0, ["stock_low", "stock_mid", "stock_high"]] = 10.0
    arr = cs.promise_arrays(p)
    assert cs.yearly_values(arr, None)[0] == pytest.approx(10.0 / 5 + 1.0)
