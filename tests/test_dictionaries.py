"""Coverage of the two data dictionaries: every file of data/ and results/, and every column, is named in both.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``). The check itself lives in ``tools/check_data.py``
(``dictionary_gaps``), which ``make check`` runs too.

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

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_data  # noqa: E402


def test_expand_braces():
    """Braces stand for every alternative, several groups multiply."""
    assert check_data.expand("montecarlo_H{1,5}_{impute,zero}.csv") == [
        "montecarlo_H1_impute.csv", "montecarlo_H1_zero.csv", "montecarlo_H5_impute.csv", "montecarlo_H5_zero.csv"]
    assert check_data.expand("nodes.csv") == ["nodes.csv"]


def test_covered_needs_a_path_for_a_shared_base_name():
    """A base name shared by two files is covered only by a name that carries its folder."""
    names = {"SOURCES.csv": 2, "nodes.csv": 1}
    assert check_data.covered("data/nodes.csv", {"nodes.csv"}, names)
    assert not check_data.covered("data/debt/SOURCES.csv", {"SOURCES.csv"}, names)
    assert check_data.covered("data/debt/SOURCES.csv", {"debt/SOURCES.csv"}, names)
    assert check_data.covered("data/sec/nvidia.json", {"data/sec/*.json"}, {"nvidia.json": 1})


@pytest.mark.parametrize("dictionary", check_data.DICTIONARIES)
def test_dictionary_covers_every_file_and_column(dictionary):
    """Each dictionary names every CSV and JSON file of data/ and results/, and every column of each CSV."""
    gaps = check_data.dictionary_gaps(dictionary)
    assert not gaps, "\n".join(gaps)
