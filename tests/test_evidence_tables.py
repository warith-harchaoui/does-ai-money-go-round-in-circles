"""The sentence that ``data/flows_evidence.csv`` quotes for a flow, and what that sentence proves (``quote_of``).

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). The function under test lives in
``tools/evidence_tables.py``; it needs none of the private files the rest of that script reads.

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

import sys
from pathlib import Path

import os_helper as osh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import evidence_tables


def check(citation: str, scope: str = "") -> dict:
    """One check of a flow, shaped as ``evidence_tables.verifications`` returns it."""
    return {"lot": "zz9_cit_01", "verdict": "confirme_primaire", "citation": citation, "scope": scope, "url": "",
            "date": "2026-12-21"}


def test_latest_quoted_check_gives_its_scope():
    """An estimate quoted on its input says so; the latest check with a quotation wins."""
    checks = [check("Older sentence of a filing.", "montant"), check("Price of 30,000 dollars per unit.",
                                                                     "donnee_entree"), check("")]
    assert evidence_tables.quote_of({}, checks) == ("Price of 30,000 dollars per unit.", "input")


def test_link_and_amount_scopes():
    """The two other scopes of ``citation_porte_sur`` map to ``link`` and ``amount``."""
    assert evidence_tables.quote_of({}, [check("A and B signed.", "lien")])[1] == "link"
    assert evidence_tables.quote_of({}, [check("A pays 2 billion dollars.", "montant")])[1] == "amount"


def test_calculation_quote_has_no_scope():
    """Without a quoted check, the quotation of the calculation comes back with an empty scope."""
    row = {"calculation_en": 'The filing says "the company bought 400 servers from its supplier in 2025".'}
    assert evidence_tables.quote_of(row, []) == ("the company bought 400 servers from its supplier in 2025", "")


def test_flow_and_debt_ids_are_not_companies():
    """Ids of flows and debt lines reopened by a batch never reach excluded.csv; company ids do."""
    for i in ("C015", "S063", "A92", "D001", "E-zz9_x-001", "ES-zz9_x-002", "ED-zz9_x-003"):
        assert evidence_tables.FLOW_OR_DEBT_ID.match(i)
    for i in ("crusoe", "dominion", "goldman_sachs", "c3_ai", "d_matrix"):
        assert not evidence_tables.FLOW_OR_DEBT_ID.match(i)


def test_portee_later_batch_wins(tmp_path, monkeypatch):
    """portee.csv gives a quotation's scope, the later batch of the order winning, an unknown value left out."""
    for lot, rows in (("a", "C1,link\nC2,amount\n"), ("b", "C1,input\nC3,other\n")):
        osh.make_directory(tmp_path / lot)
        (tmp_path / lot / "portee.csv").write_text("flow_id,quote_of\n" + rows, encoding="utf-8")
    monkeypatch.setattr(evidence_tables, "ENR", tmp_path)
    monkeypatch.setattr(evidence_tables, "lot_order", lambda: ["a", "b"])
    assert evidence_tables.portee() == {"C1": "input", "C2": "amount"}
