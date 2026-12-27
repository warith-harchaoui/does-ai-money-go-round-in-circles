"""The split of a seller's backlog among its clients never takes away more than the seller holds.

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
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import vendor_survival as vs

COLS = ["flow_id", "source", "target", "kind", "current", "date", "stock_mid", "yearly_mid"]


def flow(fid: str, buyer: str, stock: float = 0.0, yearly: float = 0.0) -> dict:
    """One current purchase of ``buyer`` from the seller ``s``, signed before the filing."""
    return {"flow_id": fid, "source": buyer, "target": "s", "kind": "purchase", "current": "True", "date": "2026-01-01",
            "stock_mid": str(stock), "yearly_mid": str(yearly)}


def allocate(tmp_path, monkeypatch, flows: list[dict], backlog: float) -> dict[str, float]:
    """Run ``allocate`` on ``flows`` for one seller ``s`` holding ``backlog``, return the share of each buyer."""
    path = tmp_path / "flows.csv"
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(flows)
    monkeypatch.setattr(vs, "FLOWS", path)
    monkeypatch.setattr(vs, "ALLOC", tmp_path / "alloc.csv")
    monkeypatch.setattr(vs, "CONTRACT", {})
    monkeypatch.setattr(vs, "REVENUE_SHARE", {})
    rows = vs.allocate([{"vendor": "s", "covered": "yes", "backlog_bn": backlog, "period_end": "2026-09-30"}])
    return {r["buyer"]: r["lost_backlog_bn"] for r in rows}


def test_contracts_above_the_backlog_are_scaled_to_it(tmp_path, monkeypatch):
    """Two published contracts of 9 and 3 for a backlog of 6 keep their shares of the tier, 4.5 and 1.5; an estimated
    yearly purchase gets nothing, since the published contracts take the whole backlog."""
    got = allocate(tmp_path, monkeypatch, [flow("C1", "a", stock=9.0), flow("C2", "b", stock=3.0),
                                           flow("C3", "c", yearly=0.1)], 6.0)
    assert got == pytest.approx({"a": 4.5, "b": 1.5, "c": 0.0})
    assert sum(got.values()) <= 6.0


def test_estimates_share_what_the_contracts_leave(tmp_path, monkeypatch):
    """A contract of 2 for a backlog of 3 leaves 1 to two estimated purchases asking 1.5 each: 0.5 each."""
    got = allocate(tmp_path, monkeypatch, [flow("C1", "a", stock=2.0), flow("C2", "b", yearly=0.3),
                                           flow("C3", "c", yearly=0.3)], 3.0)
    assert got == pytest.approx({"a": 2.0, "b": 0.5, "c": 0.5})


def test_equal_shares_never_round_above_the_backlog(tmp_path, monkeypatch):
    """Three clients with no contract share a backlog of 1 into 0.333 each, rounded down."""
    got = allocate(tmp_path, monkeypatch, [flow("C1", "a"), flow("C2", "b"), flow("C3", "c")], 1.0)
    assert got == {"a": 0.333, "b": 0.333, "c": 0.333}


def test_published_backlog_allocation_stays_within_each_backlog():
    """In data/dependence/, the shares of every covered seller sum to its filed backlog at most."""
    with (ROOT / "data" / "dependence" / "vendor_survival.csv").open(encoding="utf-8") as fh:
        backlog = {r["vendor"]: float(r["backlog_bn"]) for r in csv.DictReader(fh) if r["covered"] == "yes"}
    total: dict[str, float] = {}
    with vs.ALLOC.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            total[r["seller"]] = total.get(r["seller"], 0.0) + float(r["lost_backlog_bn"])
    assert {s: t for s, t in total.items() if t > backlog[s] + 1e-9} == {}
