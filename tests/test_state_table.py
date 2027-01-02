"""Tests of the table of the paying states (csai.figures): how a total is written, and when the note explains the dash.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). No file of ``data/`` is read.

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

import pandas as pd
import pytest

from csai.figures import etats_foot, paid_total


@pytest.mark.parametrize(("total", "fr", "en"), [
    (588.3, "588", "588"),
    (8.94, "8,9", "8.9"),
    (0.05, "0,1", "0.1"),        # the smallest total that one decimal still shows
    (0.003, "<0,1", "<0.1"),     # never 0.0 for a country that pays
    (0.0, "–", "–"),             # no published amount
])
def test_paid_total(total: float, fr: str, en: str) -> None:
    """A total keeps one decimal below 10, and a small one never reads as zero."""
    assert (paid_total(total, "fr"), paid_total(total, "en")) == (fr, en)


def test_foot_explains_the_dash_only_when_drawn() -> None:
    """The note names the dash when a row of the table shows one, and not otherwise."""
    assert etats_foot(pd.Series([3.0, 0.0]), "en").startswith("–:")
    assert "–" not in etats_foot(pd.Series([3.0, 0.2]), "fr")
