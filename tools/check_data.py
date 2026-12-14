"""Consistency checks on the tables of data/.

Run ``make check`` (or ``python tools/check_data.py``).

Every flow links known actors, has a source, a valid kind and status, and an amount that parses into the numeric
columns stored beside it.

Notes
-----
Every table is checked; the problems found are collected in ``problems``, printed together at the end, and the
script exits with status 1 when there is at least one.

See Also
--------
csai.amounts.parse : the parser whose output the stored numeric columns must match.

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
import sys
from pathlib import Path

import pandas as pd

# Repository root (this file lives in tools/), and src/ on the import path so that the script runs without installing
# the csai package.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from csai import nature  # noqa: E402
from csai.amounts import parse  # noqa: E402

# Accepted values of the categorical columns. In a purchase a buyer pays a seller for goods or services; in an
# investment an investor pays an investee.
KINDS = {"purchase", "investment"}
STATUS = {"active", "reduced", "announced", "mentioned", "talks", "past"}
# Statuses that make a flow current (the `current` column must equal membership in this set); mentioned, talks and past
# flows stay out of every current total.
CURRENT = {"active", "reduced", "announced"}
# What the `date` of a flow refers to.
DATE_KINDS = {"announced", "signed", "closed", "filed", "reported", "awarded"}
# Every failed check appends one message here; the script prints them all at the end instead of stopping at the first
# one.
problems: list[str] = []


def check(cond: bool, msg: str) -> None:
    """Record a problem when a condition fails.

    Parameters
    ----------
    cond : bool
        The condition that must hold.
    msg : str
        The message appended to ``problems`` when it does not.
    """
    if not cond:
        problems.append(msg)


def same(a: float, b: float) -> bool:
    """Tell whether a parsed value and a stored value agree.

    Parameters
    ----------
    a, b : float or None
        The two values; None and NaN mean missing.

    Returns
    -------
    bool
        True when both are missing, or when they differ by less than 1e-6 with a missing value read as 0.
    """
    # Both missing: the parsed and stored values agree (an undisclosed amount stored as NaN).
    if (a is None or (isinstance(a, float) and math.isnan(a))) and (b is None or (isinstance(b, float) and math.isnan(b))):
        return True
    # One missing value is read as 0: a parsed amount without a yearly part leaves it at 0 while the CSV leaves the cell
    # empty.
    a = 0.0 if a is None or (isinstance(a, float) and math.isnan(a)) else float(a)
    b = 0.0 if b is None or (isinstance(b, float) and math.isnan(b)) else float(b)
    # Tolerance of 1e-6 billion US dollars (1,000 dollars): absorbs the rounding of floats written to CSV.
    return abs(a - b) < 1e-6


def flows(path: str, actor_cols: tuple[str, ...]) -> None:
    """Check one table of flows and print how many rows it holds.

    Parameters
    ----------
    path : str
        File name of the table under ``data/``, for example ``"flows_companies.csv"``.
    actor_cols : tuple of str
        The columns whose values must be ids of ``data/nodes.csv``.

    Notes
    -----
    Checks unique ``flow_id``, known actors (the ``company`` column also accepts ``etats_unis`` and
    ``campus``), known ``kind`` and ``status``, a ``current`` column that matches the status, an http
    ``source_url``, a ``date`` written ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD`` with a known ``date_kind``, and an
    ``amount_text_en`` that parses into the stored ``stock_*``, ``yearly_*`` and ``proof`` columns. Problems go to
    ``problems``.
    """
    f = pd.read_csv(ROOT / "data" / path)
    # Ids of every known actor; each actor column must point to one of them.
    nodes = set(pd.read_csv(ROOT / "data" / "nodes.csv").id)
    check(f.flow_id.is_unique, f"{path}: duplicate flow_id")
    for col in actor_cols:
        bad = f[~f[col].isin(nodes)]
        if col == "company":
            # The company column of the states table also accepts the United States government (etats_unis) and the
            # Paris AI campus (campus), two counterparties that are not rows of nodes.csv.
            bad = bad[~bad[col].isin({"etats_unis", "campus"})]
        check(bad.empty, f"{path}: unknown {col} in {list(bad.flow_id)[:5]}")
    check(f.kind.isin(KINDS).all(), f"{path}: unknown kind")
    check(f.status.isin(STATUS).all(), f"{path}: unknown status")
    check((f.current == f.status.isin(CURRENT)).all(), f"{path}: current does not match status")
    # Every flow needs a web source; the first five offending ids go into the message.
    nosrc = f[~f.source_url.astype(str).str.startswith("http")]
    check(nosrc.empty, f"{path}: missing source_url in {list(nosrc.flow_id)[:5]}")
    # Date as YYYY, YYYY-MM or YYYY-MM-DD, and a known date kind.
    nodate = f[~f.date.astype(str).str.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?") | ~f.date_kind.isin(DATE_KINDS)]
    check(nodate.empty, f"{path}: missing or malformed date in {list(nodate.flow_id)[:5]}")
    # Parse the English amount text again and compare it with the numeric columns stored beside it: a hand edit of one
    # without the other shows up here.
    for r in f.itertuples():
        try:
            a = parse(r.amount_text_en).as_dict()
        except ValueError as e:
            problems.append(f"{path}: {r.flow_id} amount does not parse: {e}")
            continue
        for k in ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid", "yearly_high"):
            check(same(a[k], getattr(r, k)), f"{path}: {r.flow_id} {k} differs from its amount text")
        check(a["proof"] == r.proof, f"{path}: {r.flow_id} proof differs from its amount text")
    print(f"{path}: {len(f)} rows checked")


def debt() -> None:
    """Check ``data/debt/instruments.csv`` and print how many rows it holds.

    Notes
    -----
    Checks unique ``debt_id``, an http ``source_url`` and an ``amount_text`` that parses. Problems go to
    ``problems``.
    """
    # Same checks for the debt instruments: unique id, a web source and an amount text that parses.
    d = pd.read_csv(ROOT / "data" / "debt" / "instruments.csv")
    check(d.debt_id.is_unique, "debt/instruments.csv: duplicate debt_id")
    nosrc = d[~d.source_url.astype(str).str.startswith("http")]
    check(nosrc.empty, f"debt/instruments.csv: missing source_url in {list(nosrc.debt_id)[:5]}")
    for r in d.itertuples():
        try:
            parse(r.amount_text)
        except ValueError as e:
            problems.append(f"debt/instruments.csv: {r.debt_id} amount does not parse: {e}")
    print(f"debt/instruments.csv: {len(d)} rows checked")


def overrides() -> None:
    """Check the manual overrides of the nature of the amounts (``data/flows_nature_overrides.csv``).

    Notes
    -----
    Each override names an existing flow, gives an http ``source_url`` with a ``reason`` and a ``quote`` found word for
    word in the flow's ``calculation_en``, which quotes or reads the source; ``csai.nature.table`` must accept every
    value. Problems go to ``problems``.
    """
    ov = pd.read_csv(nature.OVERRIDES)
    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv").set_index("flow_id")
    check(ov.flow_id.is_unique, "flows_nature_overrides.csv: duplicate flow_id")
    for r in ov.itertuples():
        if r.flow_id not in fc.index:
            problems.append(f"flows_nature_overrides.csv: unknown flow {r.flow_id}")
            continue
        check(str(r.source_url).startswith("http"), f"flows_nature_overrides.csv: {r.flow_id} has no source_url")
        check(isinstance(r.reason, str) and r.reason.strip() != "", f"flows_nature_overrides.csv: {r.flow_id} has no reason")
        check(str(r.quote) in str(fc.loc[r.flow_id, "calculation_en"]),
              f"flows_nature_overrides.csv: {r.flow_id} quote not found in its calculation note")
    try:
        nature.table()
    except ValueError as e:
        problems.append(f"flows_nature_overrides.csv: {e}")
    print(f"flows_nature_overrides.csv: {len(ov)} rows checked")


if __name__ == "__main__":
    # Run every check, then print all problems at once and exit with status 1 when there is at least one, which makes
    # `make check` fail.
    n = pd.read_csv(ROOT / "data" / "nodes.csv")
    check(n.id.is_unique, "nodes.csv: duplicate id")
    print(f"nodes.csv: {len(n)} rows checked")
    flows("flows_companies.csv", ("source", "target"))
    flows("flows_states.csv", ("company",))
    debt()
    overrides()
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("all checks passed")
