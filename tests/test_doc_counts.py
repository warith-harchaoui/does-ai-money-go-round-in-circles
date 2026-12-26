"""Tests of tools/doc_counts.py and of the counts written in the Markdown documents of the repository.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). The last test fails when a number marked
``<!-- n:KEY -->…<!-- /n -->`` in a Markdown file at the root differs from the tables on disk; ``python
tools/doc_counts.py FILE.md`` rewrites it.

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
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import doc_counts


def test_format_both_languages():
    """French groups thousands with a narrow no-break space, English with a comma."""
    assert doc_counts.fmt(1503, french=True) == "1 503"
    assert doc_counts.fmt(1503, french=False) == "1,503"
    assert doc_counts.fmt(732, french=True) == "732"


def test_rewrite_replaces_a_wrong_number():
    """A marked number that differs from the disk is rewritten and reported; the text around it is kept."""
    n = len(pd.read_csv(ROOT / "data" / "nodes.csv"))
    text, changes = doc_counts.rewrite("We follow <!-- n:nodes -->1<!-- /n --> companies.", french=False)
    assert text == f"We follow <!-- n:nodes -->{doc_counts.fmt(n, False)}<!-- /n --> companies."
    assert changes == [("nodes", "1", doc_counts.fmt(n, False))]


def test_path_key_counts_rows():
    """A key that is a CSV path counts the data rows of that file."""
    assert doc_counts.count("data/debt/lenders.csv") == len(pd.read_csv(ROOT / "data" / "debt" / "lenders.csv"))
    with pytest.raises(KeyError):
        doc_counts.count("no_such_key")


def test_format_shares_and_decimals():
    """A share is written in % with one decimal (pct) or none (pct0); French writes a decimal comma."""
    assert doc_counts.fmt(0.056, french=False, kind="pct") == "5.6"
    assert doc_counts.fmt(0.056, french=True, kind="pct") == "5,6"
    assert doc_counts.fmt(0.545, french=False, kind="pct0") == "55"
    assert doc_counts.fmt(3692.723, french=True) == "3\u202f693"


def test_result_key_reads_json():
    """A JSON path followed by keys reads one value of a result file."""
    debt = json.loads((ROOT / "results" / "debt.json").read_text(encoding="utf-8"))
    assert doc_counts.count("results/debt.json:totals.ai_debt.mid") == debt["totals"]["ai_debt"]["mid"]
    with pytest.raises(KeyError):
        doc_counts.count("results/debt.json:no.such.key")


def test_counts_with_an_argument():
    """nodes_in counts the companies of one study zone; proof_pct gives the share of one proof status."""
    nodes, flows = pd.read_csv(ROOT / "data" / "nodes.csv"), pd.read_csv(ROOT / "data" / "flows_companies.csv")
    assert doc_counts.count("nodes_in:usa") == (nodes.region == "usa").sum()
    total = sum(doc_counts.count(f"proof_pct:{p}") for p in ("reported", "estimated", "undisclosed"))
    assert abs(total - 100) < 1e-9 and flows.proof.notna().all()


def test_zones_table_counts_every_flow_once_in_its_last_row():
    """The last row of the table of zones counts every flow between companies; no row is empty."""
    n = len(pd.read_csv(ROOT / "data" / "flows_companies.csv"))
    for french in (False, True):
        lines = doc_counts.zones_table(french).splitlines()
        assert lines[-1].split(" | ")[1] == f"**{doc_counts.fmt(n, french)}**"
        assert all(line.split(" | ")[1] != "0" for line in lines[2:])


@pytest.mark.parametrize("path", sorted(ROOT.glob("*.md")), ids=lambda p: p.name)
def test_marked_counts_match_disk(path):
    """Every marked number of every Markdown file at the root equals the count on disk."""
    _, changes = doc_counts.rewrite(path.read_text(encoding="utf-8"), doc_counts.is_french(path))
    assert not changes, f"run python tools/doc_counts.py {path.name}: {changes}"


def test_citation_counts_match_disk():
    """The abstract of CITATION.cff, which GitHub shows under "Cite this repository", names the census as on disk."""
    text = " ".join((ROOT / "CITATION.cff").read_text(encoding="utf-8").split())
    assert f"{doc_counts.fmt(doc_counts.count('nodes'), False)} companies" in text
    assert f"in {doc_counts.count('countries')} countries" in text
