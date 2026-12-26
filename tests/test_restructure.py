"""Tests for shared conventions, compact monetary formatting, and hardened validation."""
from __future__ import annotations

import pytest

from csai.amounts import parse
from csai.conventions import CURRENT, LAYERS, REGIONS, STATUS
from csai.svg import money_compact


def test_conventions_consistent():
    assert CURRENT <= STATUS
    assert set(LAYERS) == {"hardware", "compute", "models", "uses", "finance"}
    assert "usa" in REGIONS and "chine" in REGIONS


def test_amounts_up_to_below_headline_raises_value_error():
    with pytest.raises(ValueError):
        parse("10 (up to 5)")


def test_money_compact_formatting():
    assert money_compact(25.0, "fr") == "25G$"
    assert money_compact(2.5, "fr") == "2,5G$"
    assert money_compact(0.025, "fr") == "25M$"
    assert money_compact(1400.0, "fr") == "1,4T$"
    assert money_compact(2.5, "fr", currency="€") == "2,5G€"
    assert money_compact(0.000025, "fr", currency="€") == "25k€"

    assert money_compact(25.0, "en") == "$25B"
    assert money_compact(2.5, "en") == "$2.5B"
    assert money_compact(0.025, "en") == "$25M"
    assert money_compact(1400.0, "en") == "$1.4T"
    assert money_compact(2.5, "en", currency="€") == "€2.5B"
    assert money_compact(0.000025, "en", currency="€") == "€25K"


def test_money_compact_rounds_into_the_next_unit():
    """An amount that rounds up to 1000 of its unit is written in the next one: $1T, never $1000B."""
    assert money_compact(999.6, "en") == "$1T"
    assert money_compact(999.6, "fr") == "1T$"
    assert money_compact(0.9996, "en") == "$1B"
    assert money_compact(0.0009996, "fr") == "1M$"
