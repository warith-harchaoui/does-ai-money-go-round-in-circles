"""The rules ``tools/check_data.py`` applies to the funds and asset managers (``finance`` layer, decision 82).

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). The function under test, ``finance_rules``, reads
only the tables it is given; no file of ``data/`` is read.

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

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_data  # noqa: E402

NODES = pd.DataFrame({"id": ["openai", "nvidia", "fund"], "layer": ["models", "hardware", "finance"]})
LENDERS = pd.DataFrame({"lender_id": ["fund_credit", "bank_x"], "dataset_node": ["fund", None]})


def flows(*rows) -> pd.DataFrame:
    """Company flows from (flow_id, source, target, kind) tuples."""
    return pd.DataFrame(rows, columns=["flow_id", "source", "target", "kind"])


def loans(*rows) -> pd.DataFrame:
    """Debt instruments from (debt_id, lender_id, final_borrower) tuples."""
    return pd.DataFrame(rows, columns=["debt_id", "lender_id", "final_borrower"])


def test_fund_investment_passes():
    """A fund that invests and a company that buys raise nothing."""
    f = flows(("F1", "fund", "openai", "investment"), ("F2", "openai", "nvidia", "purchase"))
    assert check_data.finance_rules(NODES, f, loans(), LENDERS) == ([], [])


def test_purchase_touching_a_fund_is_a_problem():
    """A fund neither buys nor sells: a purchase on either side is refused."""
    f = flows(("F1", "fund", "nvidia", "purchase"), ("F2", "openai", "fund", "purchase"))
    problems, _ = check_data.finance_rules(NODES, f, loans(), LENDERS)
    assert len(problems) == 1 and "F1" in problems[0] and "F2" in problems[0]


def test_fund_loan_beside_its_investment_is_a_warning():
    """A fund's loan to a borrower it also invests in is flagged; a bank's loan is not."""
    f = flows(("F1", "fund", "openai", "investment"))
    problems, warnings = check_data.finance_rules(
        NODES, f, loans(("D1", "fund_credit", "openai"), ("D2", "bank_x", "openai")), LENDERS)
    assert problems == [] and len(warnings) == 1 and "D1" in warnings[0] and "D2" not in warnings[0]


def test_state_fund_written_twice_warns():
    """A state fund's investment in both flows_states.csv and flows_companies.csv is flagged."""
    f = pd.DataFrame([{"flow_id": "C1", "source": "fund", "target": "co", "kind": "investment", "year": 2026,
                       "amount_text_en": "1"}])
    fs = pd.DataFrame([{"vehicle": "fund", "company": "co", "year": 2026, "amount_text_en": "1"}])
    _, warnings = check_data.finance_rules(NODES, f, loans(), LENDERS, fs)
    assert any("written twice" in w for w in warnings)
