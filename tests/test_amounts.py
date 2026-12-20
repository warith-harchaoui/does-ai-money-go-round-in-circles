"""Tests of csai.amounts: every written form of an amount, with the low, mid and high values read from the parser's rules.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). No file of ``data/`` is read: each case is a string
and the values the module docstring's rule gives for it (a ceiling counts 0 in the low reading, a floor its floor in
all three, a range its middle as the headline).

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

import math

import pytest

from csai.amounts import parse

# (text, (stock_low, stock_mid, stock_high), (yearly_low, yearly_mid, yearly_high), proof, bound, partial)
CASES = [
    ("13", (13, 13, 13), (0, 0, 0), "reported", "exact", False),
    ("≈ 41/yr", (0, 0, 0), (41, 41, 41), "estimated", "exact", False),
    ("up to 40", (0, 40, 40), (0, 0, 0), "reported", "ceiling", False),
    ("≈ 5–10", (5, 7.5, 10), (0, 0, 0), "estimated", "range", False),
    ("5-10", (5, 7.5, 10), (0, 0, 0), "reported", "range", False),
    ("at least 0.217", (0.217, 0.217, 0.217), (0, 0, 0), "reported", "floor", False),
    ("over 300", (300, 300, 300), (0, 0, 0), "reported", "floor", False),
    ("at least ≈ 1.75", (1.75, 1.75, 1.75), (0, 0, 0), "estimated", "floor", False),
    ("8 + up to 25", (8, 33, 33), (0, 0, 0), "reported", "mixed", False),
    ("≈ 14 (up to ≈ 36)", (14, 14, 36), (0, 0, 0), "estimated", "with_high", False),
    ("≈ 0.3–1.5/yr", (0, 0, 0), (0.3, 0.9, 1.5), "estimated", "range", False),
    ("2 + 1/yr", (2, 2, 2), (1, 1, 1), "reported", "exact", False),
    ("2 + n.d.", (2, 2, 2), (0, 0, 0), "reported", "partial", True),
    ("5 †", (5, 5, 5), (0, 0, 0), "reported", "exact", False),
    # French spellings: decimal comma, « jusqu'à », « au moins », « /an »
    ("jusqu'à 3,5/an", (0, 0, 0), (0, 3.5, 3.5), "reported", "ceiling", False),
    ("au moins ≈ 1,75", (1.75, 1.75, 1.75), (0, 0, 0), "estimated", "floor", False),
    ("≈ 0,3–1,5/an", (0, 0, 0), (0.3, 0.9, 1.5), "estimated", "range", False),
]


@pytest.mark.parametrize("text, stock, yearly, proof, bound, partial", CASES)
def test_parse_disclosed(text, stock, yearly, proof, bound, partial):
    """Each written form gives the three readings, the proof status and the bound the rules state."""
    a = parse(text)
    assert a.disclosed
    assert (a.stock_low, a.stock_mid, a.stock_high) == pytest.approx(stock)
    assert (a.yearly_low, a.yearly_mid, a.yearly_high) == pytest.approx(yearly)
    assert a.proof == proof
    assert a.bound == bound
    assert a.partial == partial


@pytest.mark.parametrize("text", ["n.d.", "n.p.", "N.D.", "", None, "n.d. + n.d.", "share of 40", "part de 12"])
def test_parse_undisclosed(text):
    """An undisclosed amount is NaN at every reading, never 0, with the proof ``undisclosed``."""
    a = parse(text)
    assert not a.disclosed
    assert a.proof == "undisclosed"
    assert a.bound == "none"
    assert all(math.isnan(getattr(a, k)) for k in
               ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid", "yearly_high"))


def test_total():
    """``total`` adds the yearly part counted ``horizon`` years; an undisclosed amount has no total."""
    a = parse("2 + 1/yr")
    assert a.total() == pytest.approx(3.0)
    assert a.total("mid", horizon=5) == pytest.approx(7.0)
    assert parse("8 + up to 25").total("low") == pytest.approx(8.0)
    assert math.isnan(parse("n.d.").total())


def test_unparsed_text_raises():
    """A text that matches no accepted form raises ValueError, which ``make check`` reports."""
    with pytest.raises(ValueError):
        parse("about forty")


def test_high_below_headline_raises():
    """« X (up to Y) » with Y below X is a typo of the dataset: the parser refuses it."""
    with pytest.raises(AssertionError):
        parse("10 (up to 5)")
