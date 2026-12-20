"""Rewrite the counts of rows written in the Markdown documents, from the tables on disk.

Run ``python tools/doc_counts.py FILE.md ...`` to rewrite the marked numbers in place, or with ``--check`` to list the
numbers that differ from the disk and exit with status 1 without writing anything (``make test`` runs the check on
every Markdown file at the root of the repository).

A count is marked with two HTML comments, invisible once the Markdown is rendered::

    <!-- n:nodes -->732<!-- /n --> companies
    <!-- n:data/debt/lenders.csv -->78<!-- /n --> lenders

The key is either a name of ``COUNTS`` (a count that needs a filter, such as the current flows) or a path, relative to
the repository root, of a CSV file whose data rows are counted. French documents (``FRENCH``) group thousands with a
narrow no-break space (U+202F), English ones with a comma.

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

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path

import pandas as pd

# Repository root (this file lives in tools/).
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
# Markdown files written in French: their thousands are grouped with a narrow no-break space.
FRENCH = {"DICTIONNAIRE.md", "LISEZMOI.md", "METHODE.md", "REGLES.md", "JOURNAL.md"}
# A marked number: the key, then the number as written, up to the closing comment.
MARK = re.compile(r"<!-- n:([^ ]+) -->(.*?)<!-- /n -->")


def _csv(name: str) -> pd.DataFrame:
    """Read one table of ``data/``."""
    return pd.read_csv(DATA / name)


def _named(flows: pd.DataFrame) -> set:
    """Return the companies named by at least one flow between companies, as payer or payee."""
    return set(flows.source) | set(flows.target)


# Counts that need more than the number of rows of one file, by key.
COUNTS: dict[str, Callable[[], int]] = {
    "nodes": lambda: len(_csv("nodes.csv")),
    "flows_companies": lambda: len(_csv("flows_companies.csv")),
    "flows_companies_current": lambda: int(_csv("flows_companies.csv").current.sum()),
    "flows_states": lambda: len(_csv("flows_states.csv")),
    "flows_states_current": lambda: int(_csv("flows_states.csv").current.sum()),
    "flows_states_last_id": lambda: int(_csv("flows_states.csv").flow_id.str[1:].astype(int).max()),
    "external_anchors": lambda: len(_csv("external_anchors.csv")),
    "hyperscaler_cash": lambda: len(_csv("hyperscaler_cash.csv")),
    "debt_instruments": lambda: len(_csv("debt/instruments.csv")),
    "debt_lenders": lambda: len(_csv("debt/lenders.csv")),
    "debt_tranches": lambda: len(_csv("debt/tranches.csv")),
    # companies of nodes.csv that no flow between companies names
    "nodes_without_flows": lambda: len(set(_csv("nodes.csv").id) - _named(_csv("flows_companies.csv"))),
}


def count(key: str) -> int:
    """Return the count a key stands for.

    Parameters
    ----------
    key : str
        A name of ``COUNTS``, or a CSV path relative to the repository root (``data/debt/lenders.csv``).

    Returns
    -------
    int
        The count; for a path, the number of data rows of the file.

    Raises
    ------
    KeyError
        When the key is neither a name of ``COUNTS`` nor an existing CSV file.
    """
    if key in COUNTS:
        return COUNTS[key]()
    path = ROOT / key
    if path.suffix == ".csv" and path.is_file():
        return len(pd.read_csv(path))
    raise KeyError(f"unknown count key {key!r}")


def fmt(n: int, french: bool) -> str:
    """Write a count with its thousands grouped.

    Parameters
    ----------
    n : int
        The count.
    french : bool
        True for a narrow no-break space (U+202F) between groups, False for a comma.

    Returns
    -------
    str
        For instance ``1 503`` (French) or ``1,503`` (English).
    """
    return f"{n:,}".replace(",", " " if french else ",")


def rewrite(text: str, french: bool) -> tuple[str, list[tuple[str, str, str]]]:
    """Replace every marked number of a text by the count on disk.

    Parameters
    ----------
    text : str
        The Markdown.
    french : bool
        Whether the thousands are grouped the French way.

    Returns
    -------
    text : str
        The Markdown with every marked number up to date.
    changes : list of tuple of str
        One ``(key, written, on_disk)`` triple per marked number that differed.
    """
    changes = []
    cache: dict[str, str] = {}

    def sub(m: re.Match) -> str:
        key, written = m.group(1), m.group(2)
        if key not in cache:
            cache[key] = fmt(count(key), french)
        if written != cache[key]:
            changes.append((key, written, cache[key]))
        return f"<!-- n:{key} -->{cache[key]}<!-- /n -->"

    return MARK.sub(sub, text), changes


def is_french(path: Path) -> bool:
    """Tell whether a Markdown file is written in French (its name is in ``FRENCH``)."""
    return path.name in FRENCH


def main(argv: list[str] | None = None) -> int:
    """Rewrite or check the marked numbers of the files given on the command line.

    Parameters
    ----------
    argv : list of str or None
        The arguments; None reads ``sys.argv``.

    Returns
    -------
    int
        0 when every number was already right or has been rewritten; 1 under ``--check`` when one differs.
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", type=Path, help="Markdown files to update")
    ap.add_argument("--check", action="store_true", help="list the numbers that differ, write nothing")
    args = ap.parse_args(argv)
    status = 0
    for path in args.files:
        text = path.read_text(encoding="utf-8")
        new, changes = rewrite(text, is_french(path))
        for key, old, now in changes:
            print(f"{path.name}: {key} {old} -> {now}")
        if changes and args.check:
            status = 1
        elif changes:
            path.write_text(new, encoding="utf-8")
    return status


if __name__ == "__main__":
    sys.exit(main())
