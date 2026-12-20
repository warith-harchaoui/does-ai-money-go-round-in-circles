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

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import doc_counts  # noqa: E402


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


@pytest.mark.parametrize("path", sorted(ROOT.glob("*.md")), ids=lambda p: p.name)
def test_marked_counts_match_disk(path):
    """Every marked number of every Markdown file at the root equals the count on disk."""
    _, changes = doc_counts.rewrite(path.read_text(encoding="utf-8"), doc_counts.is_french(path))
    assert not changes, f"run python tools/doc_counts.py {path.name}: {changes}"
