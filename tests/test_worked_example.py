"""Tests of the worked example of METHODS.md and METHODE.md against the tables of data/.

The example table names eight flows with their mid value under H1; the test fails when a row of
``data/flows_companies.csv`` changes under it, so that the example and its arithmetic are recomputed.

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

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from csai import measures

ROOT = Path(__file__).resolve().parents[1]
# A row of the example table: flow id, then its last cell, the mid value under H1 (decimal point or comma).
ROW = re.compile(r"^\| (C\d+) \|.*\| ([\d.,]+) \|$", re.MULTILINE)


def example(path: Path) -> dict[str, float]:
    """Read the flow ids of the example table of a methods document, with their mid value under H1."""
    return {fid: float(v.replace(",", ".")) for fid, v in ROW.findall(path.read_text(encoding="utf-8"))}


@pytest.mark.parametrize("name", ["METHODS.md", "METHODE.md"])
def test_example_values_match_data(name):
    """Each flow of the example is current in data/ and has the mid value the table writes."""
    rows = example(ROOT / name)
    assert len(rows) == 8
    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv").set_index("flow_id").loc[list(rows)]
    assert fc.current.all()
    np.testing.assert_allclose(measures.value(fc, "mid", 1.0).to_numpy(), list(rows.values()), atol=5e-4)


def test_example_round_trip_share():
    """The round-trip share of the three companies is the one the example writes (12.0% under H1)."""
    rows = example(ROOT / "METHODS.md")
    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv").set_index("flow_id").loc[list(rows)].reset_index()
    P, I = measures.matrices(fc, measures.value(fc, "mid", 1.0), ["coreweave", "nvidia", "openai"])
    assert round(100 * measures.round_trips(P, I).sum() / P.sum(), 1) == 12.0
