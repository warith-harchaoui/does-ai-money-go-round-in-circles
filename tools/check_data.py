"""Consistency checks on the tables of data/, and coverage of the two data dictionaries.

Run ``make check`` (or ``python tools/check_data.py``).

Every flow links known actors, has a source, a valid kind and status, and an amount that parses into the numeric
columns stored beside it. Every company of ``nodes.csv`` has a known zone, country and layer, with the English labels
that go with them, and a web source for its value. The region and layer that the company flows copy from
``nodes.csv`` must equal those of ``nodes.csv``. The debt files point to each other and to ``nodes.csv``. The other
tables (``external_anchors.csv``, ``hyperscaler_cash.csv``, ``dependence/``, ``cascade/``) carry their columns and
known identifiers. No logo of ``data/logos`` is drawn in white ink. Every file of ``data/`` and ``results/``, and every column of each CSV, is named in
``DATA_DICTIONARY.md`` and in ``DICTIONNAIRE.md``.

Notes
-----
Every table is checked; the problems found are collected in ``problems``, printed together at the end, and the
script exits with status 1 when there is at least one. Warnings (``warnings``) are printed without failing: flows that
repeat a (payer, payee, kind, year) without naming the round in their note, a ``cross_border`` flag that differs from
the regions of ``nodes.csv`` (some flags follow the entity that signs, not the group's zone), company values more
than two years old at the study date, then a fund's loan that runs beside an investment flow to the same borrower. A
purchase that touches a fund (``finance`` layer) is a problem: a fund's money is never a purchase.

See Also
--------
csai.amounts.parse : the parser whose output the stored numeric columns must match.
tools/doc_counts.py : rewrites the counts of rows written in the Markdown documents.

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

import fnmatch
import itertools
import math
import re
import sys
from pathlib import Path

import numpy as np
import os_helper as osh
import pandas as pd

# Repository root (this file lives in tools/), and src/ on the import path so that the script runs without installing
# the csai package.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from csai import nature
from csai.amounts import parse
from csai.conventions import (
    CURRENT,
    DATE_KINDS,
    KINDS,
    LAYERS,
    REGIONS,
    STALE_YEARS,
    STATUS,
    STUDY_DATE,
    init_logging,
)

# Words that name a round, a tranche or a distinct deal in a flow's note: two flows of the same (payer, payee, kind,
# year) are told apart when each note holds one of them.
ROUND_WORDS = re.compile(r"\b(?:round|tranche|series [a-z0-9]|seed|ipo|pre-ipo|phase|first|second|third|follow-on|"
                         r"extension|expansion|additional|top-up|new order|second order|batch|distinct from)\b", re.IGNORECASE)
# Required columns of the tables checked for their structure; extra columns are left to the dictionary check.
COLUMNS = {
    "external_anchors.csv": ["key", "value", "unit", "date", "proof", "source_title", "source_url", "quote_or_note"],
    "hyperscaler_cash.csv": ["company", "filer", "period_end", "ocf_bn", "capex_bn", "fcf_bn", "capex_concept", "form",
                             "accession", "source_url"],
    "dependence/stages.csv": ["node", "stage", "note_en", "note_fr"],
    "dependence/recovery_times.csv": ["id", "scope", "stage", "case_en", "case_fr", "t_recovery_low_days",
                                      "t_recovery_mid_days", "t_recovery_high_days", "status", "money_not_limiting",
                                      "basis_en", "basis_fr", "source_url"],
    "dependence/seller_recovery_times.csv": ["stage", "t_recovery_low_days", "t_recovery_mid_days",
                                             "t_recovery_high_days", "status", "basis_en", "basis_fr"],
    "dependence/survival_factors.csv": ["id", "side", "stage", "mechanism_en", "mechanism_fr", "t_survival_low_days",
                                        "t_survival_high_days", "status", "basis_en", "basis_fr", "source_url"],
    "dependence/vendor_survival.csv": ["vendor", "covered", "period_end", "form", "period_months", "cash_months",
                                       "backlog_months", "backlog_concept", "cash_bn", "monthly_expenses_bn",
                                       "monthly_revenue_bn", "backlog_bn", "accession", "source_url", "reason_en",
                                       "reason_fr"],
    "dependence/backlog_allocation.csv": ["buyer", "seller", "allocation_rule", "contract_bn", "revenue_share",
                                          "lost_backlog_bn", "whole_amount", "allocation_source"],
    "dependence/holder_returns.csv": ["id", "holder", "dependant", "resource", "cut_date", "return_date", "days",
                                      "scope_en", "scope_fr", "source_url"],
    "dependence/SOURCES_METHOD.csv": ["key", "url"],
    "cascade/finances.csv": ["company", "filer", "period_end", "span", "revenue_bn", "ocf_bn", "cash_bn",
                             "liquidity_bn", "cash_date", "form", "accession", "source_url", "prepay_next_bn",
                             "prepay_source_url"],
    "cascade/finances_filed.csv": ["company", "filer", "period_end", "span", "currency", "revenue_m", "ocf_m", "cash_m",
                                   "liquidity_m", "cash_date", "form", "source_url", "quote"],
}
# The two dictionaries whose coverage of data/ and results/ is checked.
DICTIONARIES = ("DATA_DICTIONARY.md", "DICTIONNAIRE.md")
# Tables whose columns, after the first, are values of a category (layers, regions, orders of magnitude): the
# dictionaries describe the table, not each value.
MATRICES = ("results/tables/layers_*.csv", "results/tables/regions_*.csv", "results/tables/states_by_type_layer.csv",
            "results/tables/states_count_type_layer.csv", "results/dependence/relations_by_order_of_magnitude.csv")
# Every failed check appends one message here; the script prints them all at the end instead of stopping at the first
# one. Warnings are printed and never fail.
problems: list[str] = []
warnings: list[str] = []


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
    Checks unique ``flow_id``, known actors (the ``company`` column also accepts ``etats_unis``,
    ``campus`` and ``investai``), known ``kind`` and ``status``, a ``current`` column that matches the status, an http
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
            # The company column of the states table also accepts the United States government (etats_unis), the Paris
            # AI campus (campus) and the projects InvestAI will choose (investai), which are not rows of nodes.csv.
            bad = bad[~bad[col].isin({"etats_unis", "campus", "investai"})]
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
        for k in ("proof", "bound"):
            check(a[k] == getattr(r, k), f"{path}: {r.flow_id} {k} differs from its amount text")
        for k in ("disclosed", "partial"):
            check(str(bool(a[k])) == str(getattr(r, k)), f"{path}: {r.flow_id} {k} differs from its amount text")
    # Rule 58: an estimate gives a range. An estimate written as one figure ("≈ 2") is a warning, not a failure,
    # until each is reopened.
    point = f[(f.proof == "estimated") & (f.bound == "exact")]
    if len(point):
        warnings.append(f"{path}: {len(point)} estimates without a range (rule 58), such as {list(point.flow_id)[:10]}")
    osh.info(f"{path}: {len(f)} rows checked")


def debt() -> None:
    """Check ``data/debt/instruments.csv`` and print how many rows it holds.

    Notes
    -----
    Checks unique ``debt_id``, an http ``source_url`` and an ``amount_text`` that parses, then each row of
    ``guarantee_exposure.csv`` against the guarantee it reads (horizon 0 for the readings ``started`` and ``to_date``,
    1 or 2 for ``filed``, between 0 and the cap) and each row of ``vehicle_rents.csv`` (an off-balance loan, shares
    between 0 and 1 that never fall from one reading to the next). Problems go to ``problems``.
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
    osh.info(f"debt/instruments.csv: {len(d)} rows checked")
    # Exposure of a guarantee at a horizon: an existing guarantee, a horizon of the cascade, never above the cap.
    g = pd.read_csv(ROOT / "data" / "debt" / "guarantee_exposure.csv")
    cap = {r.debt_id: parse(r.amount_text).stock_high for r in d[d.layer == "contingent"].itertuples()}
    check(not g.duplicated(["debt_id", "reading", "horizon_years"]).any(), "debt/guarantee_exposure.csv: duplicate row")
    for r in g.itertuples():
        check(r.debt_id in cap, f"debt/guarantee_exposure.csv: {r.debt_id} is not a guarantee of instruments.csv")
        check(r.horizon_years in {"started": (0,), "to_date": (0,), "filed": (1, 2)}.get(r.reading, ()),
              f"debt/guarantee_exposure.csv: {r.debt_id} horizon {r.horizon_years} does not go with reading {r.reading}")
        check(0 <= r.exposure_bn_usd <= cap.get(r.debt_id, float("inf")),
              f"debt/guarantee_exposure.csv: {r.debt_id} exposure {r.exposure_bn_usd} outside 0 to its cap")
        check(str(r.source_url).startswith("http") and isinstance(r.method_en, str) and isinstance(r.method_fr, str),
              f"debt/guarantee_exposure.csv: {r.debt_id} needs a source and a method in both languages")
    # Share of each vehicle's loan that a lab alone repays: an off-balance loan, shares in order, a source and a method.
    off = set(d[d.off_balance.eq(True) & d.borrower_vehicle.notna()].debt_id)
    v = pd.read_csv(ROOT / "data" / "debt" / "vehicle_rents.csv")
    check(v.debt_id.is_unique, "debt/vehicle_rents.csv: duplicate debt_id")
    for r in v.itertuples():
        check(r.debt_id in off, f"debt/vehicle_rents.csv: {r.debt_id} is not the loan of an off-balance vehicle")
        check(0 <= r.share_started <= r.share_to_date <= r.share_filed_1 <= r.share_filed_2 <= 1,
              f"debt/vehicle_rents.csv: {r.debt_id} shares out of order or outside 0 to 1")
        check(str(r.source_url).startswith("http") and isinstance(r.method_en, str) and isinstance(r.method_fr, str),
              f"debt/vehicle_rents.csv: {r.debt_id} needs a source and a method in both languages")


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
    osh.info(f"flows_nature_overrides.csv: {len(ov)} rows checked")


def ids_in(values: pd.Series, known: set, label: str) -> None:
    """Record a problem when some values are not in a set of known ids.

    Parameters
    ----------
    values : pandas.Series
        The ids to check; empty cells are skipped.
    known : set of str
        The accepted ids.
    label : str
        File and column named in the message, for example ``"debt/lenders.csv: dataset_node"``.
    """
    bad = sorted(set(values.dropna().astype(str)) - known)
    check(not bad, f"{label} unknown: {bad[:8]}")


def columns(path: str, df: pd.DataFrame, required: list[str]) -> None:
    """Record a problem when a table lacks a required column.

    Parameters
    ----------
    path : str
        File name under ``data/``, used in the message.
    df : pandas.DataFrame
        The table.
    required : list of str
        Columns the code or the documentation relies on.
    """
    missing = [c for c in required if c not in df.columns]
    check(not missing, f"{path}: missing columns {missing}")


def nodes_table(n: pd.DataFrame) -> None:
    """Check ``data/nodes.csv`` beyond the uniqueness of its ids.

    Parameters
    ----------
    n : pandas.DataFrame
        The companies.

    Notes
    -----
    Checks that ``region`` is a zone of ``REGIONS`` with its ``region_en`` label, that ``layer`` is a layer of
    ``LAYERS`` with its ``layer_fr`` label, that ``country`` has a flag in ``data/flags/`` and one ``country_en``
    label (and that no label serves two countries), and that a company with a ``value_bn_usd`` gives an http
    ``value_source_url`` and a ``value_measure``. Values older than ``STALE_YEARS`` at ``STUDY_DATE`` go to
    ``warnings``: decision 7 says they are old, and ``results/tables/inventory_nodes.csv`` flags them.
    """
    check(n.id.is_unique, "nodes.csv: duplicate id")
    bad = n[~n.region.isin(REGIONS)]
    check(bad.empty, f"nodes.csv: unknown region in {list(bad.id)[:8]}")
    bad = n[n.region.isin(REGIONS) & (n.region_en != n.region.map(REGIONS))]
    check(bad.empty, f"nodes.csv: region_en does not match region in {list(bad.id)[:8]}")
    bad = n[~n.layer.isin(LAYERS)]
    check(bad.empty, f"nodes.csv: unknown layer in {list(bad.id)[:8]}")
    bad = n[n.layer.isin(LAYERS) & (n.layer_fr != n.layer.map(LAYERS))]
    check(bad.empty, f"nodes.csv: layer_fr does not match layer in {list(bad.id)[:8]}")
    # A country id is known when data/flags/ holds its flag; each id has one English label and each label one id.
    flags = {Path(p).stem for p in osh.recursive_glob(ROOT / "data" / "flags", "*.svg")}
    bad = n[~n.country.isin(flags)]
    check(bad.empty, f"nodes.csv: country without a flag in data/flags/ in {list(bad.id)[:8]}")
    pairs = n[["country", "country_en"]].drop_duplicates()
    for col in ("country", "country_en"):
        dup = pairs[pairs[col].duplicated(keep=False)]
        check(dup.empty, f"nodes.csv: country and country_en disagree for {sorted(set(dup[col]))[:8]}")
    # A value needs its source and its measure.
    valued = n[n.value_bn_usd.notna()]
    bad = valued[~valued.value_source_url.astype(str).str.startswith("http")]
    check(bad.empty, f"nodes.csv: value without an http value_source_url in {list(bad.id)[:8]}")
    bad = valued[valued.value_measure.isna() | (valued.value_measure == "none")]
    check(bad.empty, f"nodes.csv: value without a value_measure in {list(bad.id)[:8]}")
    limit = pd.Timestamp(STUDY_DATE) - pd.DateOffset(years=STALE_YEARS)
    old = n[pd.to_datetime(n.value_date, errors="coerce") < limit]
    if len(old):
        warnings.append(f"nodes.csv: {len(old)} values dated before {limit.date()} (value_stale in "
                        f"results/tables/inventory_nodes.csv), e.g. {list(old.id)[:6]}")
    osh.info(f"nodes.csv: {len(n)} rows checked")


def copied_columns(n: pd.DataFrame) -> None:
    """Check that the columns the company flows copy from ``nodes.csv`` still equal ``nodes.csv``.

    Parameters
    ----------
    n : pandas.DataFrame
        The companies.

    Notes
    -----
    ``source_region``, ``source_layer``, ``target_region`` and ``target_layer`` of ``flows_companies.csv`` must
    equal the region and the layer of the source and of the target in ``nodes.csv``: a mismatch is a problem, since
    any total by zone or by layer that reads the copy counts the company in the wrong place.
    ``flows_states.csv`` copies no column of ``nodes.csv``. A ``cross_border`` flag that differs from the two
    regions goes to ``warnings``: the flag sometimes follows the entity that signs (SoftBank's US vehicles).
    """
    f = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    nd = n.set_index("id")
    for side, col in itertools.product(("source", "target"), ("region", "layer")):
        bad = f[f[f"{side}_{col}"] != f[side].map(nd[col])]
        check(bad.empty, f"flows_companies.csv: {side}_{col} differs from nodes.csv in {list(bad.flow_id)[:10]}")
    cb = f.source.map(nd.region) != f.target.map(nd.region)
    bad = f[cb != f.cross_border.astype(bool)]
    if len(bad):
        warnings.append(f"flows_companies.csv: cross_border differs from the regions of nodes.csv in "
                        f"{list(bad.flow_id)[:10]}")


def repeated_pairs() -> None:
    """Warn about flows that repeat a (payer, payee, kind, year) without naming the round in their note.

    Notes
    -----
    Two rows of the same payer, payee, kind and year are kept apart when each ``calculation_en`` names a round, a
    tranche or a distinct deal (``ROUND_WORDS``). A group where some note names none goes to ``warnings``, with
    its ids: the reader cannot tell two rounds from a duplicate.
    """
    f = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    for key, g in f.groupby(["source", "target", "kind", "year"]):
        if len(g) < 2:
            continue
        named = g.calculation_en.astype(str).str.contains(ROUND_WORDS)
        if not named.all():
            warnings.append(f"flows_companies.csv: {' → '.join(map(str, key[:2]))} {key[2]} {key[3]} repeated "
                            f"without a named round: {list(g.flow_id)}")


def finance_rules(n: pd.DataFrame, f: pd.DataFrame, ins: pd.DataFrame, lend: pd.DataFrame,
                  fs: pd.DataFrame | None = None) -> tuple[list, list]:
    """Check the flows and the loans of the funds and asset managers (``finance`` layer, decision 82 of the census).

    Parameters
    ----------
    n : pandas.DataFrame
        The companies, with ``id`` and ``layer``.
    f : pandas.DataFrame
        ``flows_companies.csv``, with ``flow_id``, ``source``, ``target`` and ``kind``.
    ins : pandas.DataFrame
        ``debt/instruments.csv``, with ``debt_id``, ``lender_id`` and ``final_borrower``.
    lend : pandas.DataFrame
        ``debt/lenders.csv``, with ``lender_id`` and ``dataset_node``.
    fs : pandas.DataFrame, optional
        ``flows_states.csv``, with ``vehicle``, ``company``, ``year`` and ``amount_text_en``: a fund held by a state
        writes its money there under its vehicle (decision 90 of the census).

    Returns
    -------
    problems : list of str
        A purchase whose payer or payee is a fund: a fund buys and sells nothing in the AI stack, it invests the money
        of its own investors, so its money never counts as a purchase.
    warnings : list of str
        A loan of ``debt/instruments.csv`` whose lender is a fund (through ``dataset_node``) while an investment flow
        runs from that fund to the same borrower: a loan stays in the debt files and is never written again as a flow,
        so the pair is to be read, to make sure the flow holds only equity; a pair is read once every such
        flow names the loan's ``debt_id`` in its ``calculation_en``. Also a state fund's investment written
        both in ``flows_states.csv`` (under its vehicle) and in ``flows_companies.csv`` (as source), same company,
        year and amount: the money would count twice. A fund named only in the note of another lender's line is not
        seen by this check.
    """
    fund = set(n.id[n.layer == "finance"])
    bad = f[(f.kind == "purchase") & (f.source.isin(fund) | f.target.isin(fund))]
    problems = [f"flows_companies.csv: purchase touching a fund (finance layer) in {list(bad.flow_id)[:10]}"] \
        if len(bad) else []
    # loans of a fund: the lender of the instrument points to the fund's node through dataset_node
    node_of = lend.set_index("lender_id").dataset_node
    loans = ins.assign(fund=ins.lender_id.map(node_of))
    loans = loans[loans.fund.isin(fund)]
    equity = set(zip(f[f.kind == "investment"].source, f[f.kind == "investment"].target))
    twice = loans[[(a, b) in equity for a, b in zip(loans.fund, loans.final_borrower)]]
    # a pair already read: every equity flow of the fund to the borrower names the loan in its calculation
    if len(twice) and "calculation_en" in f:
        inv = f[f.kind == "investment"]
        read = [all(d in str(c) for c in inv[(inv.source == a) & (inv.target == b)].calculation_en)
                for d, a, b in zip(twice.debt_id, twice.fund, twice.final_borrower)]
        twice = twice[[not x for x in read]]
    warnings_ = [(f"debt/instruments.csv: loan of a fund that also invests in the borrower through a flow, check the "
                 f"flow holds only equity in {list(twice.debt_id)[:10]}")] if len(twice) else []
    if fs is not None:
        both = set(zip(fs.vehicle, fs.company, fs.year.astype(str), fs.amount_text_en)) & \
            set(zip(f.source, f.target, f.year.astype(str), f.amount_text_en))
        both = [x for x in both if x[0] in fund]
        if both:
            warnings_.append(f"flows_states.csv and flows_companies.csv: state fund investment written twice {both[:5]}")
    return problems, warnings_


def debt_links(nodes: set) -> None:
    """Check that the debt files point to each other and to ``nodes.csv``.

    Parameters
    ----------
    nodes : set of str
        Ids of ``nodes.csv``.

    Notes
    -----
    ``instruments.csv``: ``lender_id`` in ``lenders.csv``, ``final_borrower`` in ``nodes.csv`` (or
    ``undisclosed``), every key of ``tranche_keys`` in ``tranches.csv``. ``lenders.csv``: unique ``lender_id``,
    ``dataset_node`` in ``nodes.csv``. ``maturities.csv``: ``borrower`` in ``nodes.csv``. ``equity_raises.csv``:
    unique ``raise_id``, ``company`` in ``nodes.csv``. ``tranches.csv``: no tranche twice (same offering, maturity,
    rate type and coupon).
    """
    dd = ROOT / "data" / "debt"
    ins = pd.read_csv(dd / "instruments.csv")
    lend = pd.read_csv(dd / "lenders.csv")
    tr = pd.read_csv(dd / "tranches.csv")
    mat = pd.read_csv(dd / "maturities.csv")
    eq = pd.read_csv(dd / "equity_raises.csv")
    check(lend.lender_id.is_unique, "debt/lenders.csv: duplicate lender_id")
    ids_in(ins.lender_id, set(lend.lender_id), "debt/instruments.csv: lender_id")
    ids_in(ins.final_borrower, nodes | {"undisclosed"}, "debt/instruments.csv: final_borrower")
    ids_in(lend.dataset_node, nodes, "debt/lenders.csv: dataset_node")
    keys = pd.Series([k for s in ins.tranche_keys.dropna() for k in str(s).split(";")], dtype=object)
    ids_in(keys, set(tr.offering_key), "debt/instruments.csv: tranche_keys")
    check(not tr.duplicated(["offering_key", "maturity_year", "floating", "coupon_pct"]).any(),
          "debt/tranches.csv: a tranche appears twice")
    ids_in(mat.borrower, nodes, "debt/maturities.csv: borrower")
    check(eq.raise_id.is_unique, "debt/equity_raises.csv: duplicate raise_id")
    ids_in(eq.company, nodes, "debt/equity_raises.csv: company")
    osh.info(f"debt/: lenders {len(lend)}, tranches {len(tr)}, maturities {len(mat)}, equity raises {len(eq)} checked")


def other_tables(nodes: set) -> None:
    """Check the columns and the identifiers of the tables outside the flows and the debt.

    Parameters
    ----------
    nodes : set of str
        Ids of ``nodes.csv``.

    Notes
    -----
    Every table of ``COLUMNS`` holds its required columns. ``external_anchors.csv``: unique ``key``, a numeric
    ``value``, ``proof`` reported or estimated, an http source. ``hyperscaler_cash.csv``: companies of
    ``nodes.csv``, one row per (company, quarter), ``fcf_bn = ocf_bn - capex_bn``. ``dependence/``: stages,
    vendors and allocation pairs name companies of ``nodes.csv``, ids are unique. ``cascade/``: one row per company
    of ``nodes.csv``.
    """
    t = {k: pd.read_csv(ROOT / "data" / k) for k in COLUMNS}
    for k, cols in COLUMNS.items():
        columns(k, t[k], cols)
    a = t["external_anchors.csv"]
    check(a.key.is_unique, "external_anchors.csv: duplicate key")
    check(pd.to_numeric(a.value, errors="coerce").notna().all(), "external_anchors.csv: non-numeric value")
    check(a.proof.isin({"reported", "estimated"}).all(), "external_anchors.csv: unknown proof")
    bad = a[~a.source_url.astype(str).str.startswith("http")]
    check(bad.empty, f"external_anchors.csv: missing source_url in {list(bad.key)[:5]}")
    h = t["hyperscaler_cash.csv"]
    ids_in(h.company, nodes, "hyperscaler_cash.csv: company")
    check(not h.duplicated(["company", "period_end"]).any(), "hyperscaler_cash.csv: a quarter appears twice")
    check(((h.ocf_bn - h.capex_bn - h.fcf_bn).abs() < 1e-3).all(), "hyperscaler_cash.csv: fcf_bn ≠ ocf_bn - capex_bn")
    st = t["dependence/stages.csv"]
    check(st.node.is_unique, "dependence/stages.csv: duplicate node")
    ids_in(st.node, nodes, "dependence/stages.csv: node")
    sr = t["dependence/seller_recovery_times.csv"]
    check(sr.stage.is_unique, "dependence/seller_recovery_times.csv: duplicate stage")
    ids_in(st.stage, set(sr.stage), "dependence/stages.csv: stage without seller_recovery_times")
    for k in ("dependence/recovery_times.csv", "dependence/survival_factors.csv", "dependence/holder_returns.csv"):
        check(t[k].id.is_unique, f"{k}: duplicate id")
    check(t["dependence/SOURCES_METHOD.csv"].key.is_unique, "dependence/SOURCES_METHOD.csv: duplicate key")
    v = t["dependence/vendor_survival.csv"]
    ids_in(v.vendor, nodes, "dependence/vendor_survival.csv: vendor")
    check(v.covered.isin({"yes", "no"}).all(), "dependence/vendor_survival.csv: covered is not yes or no")
    al = t["dependence/backlog_allocation.csv"]
    ids_in(pd.concat([al.buyer, al.seller]), nodes, "dependence/backlog_allocation.csv: buyer or seller")
    ids_in(al.seller, set(v[v.covered == "yes"].vendor), "dependence/backlog_allocation.csv: seller not covered")
    for k in ("cascade/finances.csv", "cascade/finances_filed.csv"):
        check(t[k].company.is_unique, f"{k}: duplicate company")
        ids_in(t[k].company, nodes, f"{k}: company")
    osh.info(f"external_anchors.csv: {len(a)} rows, hyperscaler_cash.csv: {len(h)} rows, dependence/ and cascade/ checked")


# ---------------------------------------------------------------- coverage of the dictionaries
def expand(token: str) -> list[str]:
    """Expand the braces of a dictionary token, ``montecarlo_H{1,5}_{impute,zero}.csv`` giving four names.

    Parameters
    ----------
    token : str
        A name written between backquotes in a dictionary.

    Returns
    -------
    list of str
        Every name the braces stand for (the token itself when it has none).
    """
    m = re.search(r"\{([^{}]*)\}", token)
    if not m:
        return [token]
    return [x for alt in m.group(1).split(",") for x in expand(token[:m.start()] + alt + token[m.end():])]


def tokens(path: Path) -> set[str]:
    """Return every name written between backquotes in a Markdown file, braces expanded.

    Parameters
    ----------
    path : pathlib.Path
        The dictionary.

    Returns
    -------
    set of str
        The names; ``*`` keeps its glob meaning for :func:`covered`.
    """
    return {x for t in re.findall(r"`([^`\n]+)`", path.read_text(encoding="utf-8")) for x in expand(t.strip())}


def documented_files() -> list[Path]:
    """List the files of ``data/`` and ``results/`` that a dictionary must describe: every CSV and JSON file.

    Returns
    -------
    list of pathlib.Path
        Sorted paths, relative to the repository root.
    """
    out = []
    for d in ("data", "results"):
        out += [Path(p).relative_to(ROOT) for ext in ("*.csv", "*.json") for p in osh.recursive_glob(ROOT / d, ext)]
    return sorted(out)


def covered(rel: str, toks: set[str], basenames: dict[str, int]) -> bool:
    """Tell whether a dictionary names a file.

    Parameters
    ----------
    rel : str
        The file, relative to the repository root, for example ``data/debt/SOURCES.csv``.
    toks : set of str
        The names of the dictionary (:func:`tokens`).
    basenames : dict of str to int
        How many documented files carry each base name.

    Returns
    -------
    bool
        True when a name with a ``/`` matches the end of the path (``debt/SOURCES.csv``, ``data/sec/*.json``), or
        when a name without one equals the base name and no other file carries it.
    """
    base = rel.rsplit("/", 1)[-1]
    for t in toks:
        if "/" in t:
            if fnmatch.fnmatch(rel, t) or fnmatch.fnmatch(rel, "*/" + t):
                return True
        elif basenames[base] == 1 and fnmatch.fnmatch(base, t):
            return True
    return False


def evidence_and_exclusions(node_ids: set[str]) -> None:
    """Validate inclusion.csv, excluded.csv, flows_evidence.csv, and ambiguous thousands commas."""
    inc = pd.read_csv(ROOT / "data" / "inclusion.csv")
    inc_ids = set(inc["id"].astype(str))
    if inc_ids != node_ids:
        problems.append(f"inclusion.csv: id mismatch with nodes.csv (extra={len(inc_ids - node_ids)}, missing={len(node_ids - inc_ids)})")

    exc = pd.read_csv(ROOT / "data" / "excluded.csv")
    bad_exc = [str(i) for i in exc["id"] if re.match(r"^[ACS]\d+$", str(i))]
    if bad_exc:
        problems.append(f"excluded.csv: flow-like ids present: {bad_exc[:5]}")
    bad_st = set(exc["status"].dropna()) - {"out", "to_reopen"}
    if bad_st:
        problems.append(f"excluded.csv: unexpected status values {sorted(bad_st)}")
    empty_country = int(exc["country"].isna().sum() + (exc["country"].astype(str).str.strip() == "").sum())
    if empty_country:
        problems.append(f"excluded.csv: {empty_country} rows with empty country")

    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    fs = pd.read_csv(ROOT / "data" / "flows_states.csv")
    flow_ids = set(fc["flow_id"].astype(str)) | set(fs["flow_id"].astype(str))
    ev = pd.read_csv(ROOT / "data" / "flows_evidence.csv")
    orphan_ev = set(ev["flow_id"].astype(str)) - flow_ids
    if orphan_ev:
        problems.append(f"flows_evidence.csv: orphan flow_ids {sorted(orphan_ev)[:5]}")
    empty_q = int(ev["quote"].isna().sum() + (ev["quote"].astype(str).str.strip() == "").sum())
    if empty_q:
        problems.append(f"flows_evidence.csv: {empty_q} rows with empty quote")

    for tbl_name, df in (("flows_companies.csv", fc), ("flows_states.csv", fs)):
        bad_comma = df["amount_text_en"].astype(str).str.contains(r"\d,\d{3}", regex=True, na=False)
        if bad_comma.any():
            problems.append(f"{tbl_name}: ambiguous thousands comma in amount_text_en: {df.loc[bad_comma, 'flow_id'].tolist()[:5]}")


def white_logos() -> list[str]:
    """Return the logos of ``data/logos`` that draw almost nothing on the white page of a figure.

    A logo taken in its dark-background version (« CLSK_Horizontal_White », « logo-dark-bg ») is white ink on a
    transparent ground. The logo is laid on white, then its visible ink is counted: the pixels both opaque and
    darker than near white. A logo fails when that ink covers less than 1 % of its box. PNGs are read directly; SVGs
    are rendered by rsvg-convert when it is installed (the figures need it), else left out.

    Returns
    -------
    list of str
        The file names of the logos that fail.
    """
    from PIL import Image

    rsvg = osh.which("rsvg-convert")
    bad = []
    for f in sorted((ROOT / "data" / "logos").iterdir()):
        if f.suffix == ".png":
            im = Image.open(f)
        elif f.suffix == ".svg" and rsvg:
            # osh.system reads the output as text: the PNG goes through a temporary file
            with osh.temporary_filename(suffix=".png") as png:
                try:
                    osh.system([rsvg, "-h", "120", "-o", png, str(f)])
                except AssertionError:
                    continue
                im = Image.open(png)
                im.load()
        else:
            continue
        px = np.asarray(im.convert("RGBA")).astype(float)
        a = px[..., 3:] / 255
        on_white = px[..., :3] * a + 255 * (1 - a)          # the logo laid on the white page
        if (on_white.min(axis=-1) < 200).mean() < 0.01:
            bad.append(f.name)
    return bad


def dictionary_gaps(dictionary: str) -> list[str]:
    """List the files and the columns of ``data/`` and ``results/`` that one dictionary does not name.

    Parameters
    ----------
    dictionary : str
        File name of the dictionary at the repository root, ``DATA_DICTIONARY.md`` or ``DICTIONNAIRE.md``.

    Returns
    -------
    list of str
        One message per missing file, and per file whose columns are not all named.

    Notes
    -----
    A column is named when it appears between backquotes anywhere in the dictionary (``*`` acts as a wildcard,
    braces expand); the check does not tie a column to its table's section. The columns of ``MATRICES`` after the
    first are values of a category and are not required, nor is an unnamed index column.
    """
    toks = tokens(ROOT / dictionary)
    files = documented_files()
    basenames: dict[str, int] = {}
    for p in files:
        basenames[p.name] = basenames.get(p.name, 0) + 1
    gaps = []
    for p in files:
        rel = p.as_posix()
        if not covered(rel, toks, basenames):
            gaps.append(f"{dictionary}: file {rel} not described")
            continue
        if p.suffix != ".csv":
            continue
        cols = list(pd.read_csv(ROOT / p, nrows=0).columns)
        if any(fnmatch.fnmatch(rel, m) for m in MATRICES):
            cols = cols[:1]
        cols = [c for c in cols if c and not c.startswith("Unnamed:")]
        missing = [c for c in cols if not any(fnmatch.fnmatchcase(c, t) for t in toks if "/" not in t)]
        if missing:
            gaps.append(f"{dictionary}: {rel} columns not described: {missing}")
    return gaps


if __name__ == "__main__":
    # Run every check, then print all problems at once and exit with status 1 when there is at least one, which makes
    # `make check` fail. Warnings are printed before and never fail.
    init_logging()
    n = pd.read_csv(ROOT / "data" / "nodes.csv")
    nodes_table(n)
    copied_columns(n)
    flows("flows_companies.csv", ("source", "target"))
    flows("flows_states.csv", ("company",))
    repeated_pairs()
    debt()
    debt_links(set(n.id))
    p_, w_ = finance_rules(n, pd.read_csv(ROOT / "data" / "flows_companies.csv"),
                           pd.read_csv(ROOT / "data" / "debt" / "instruments.csv"),
                           pd.read_csv(ROOT / "data" / "debt" / "lenders.csv"),
                           pd.read_csv(ROOT / "data" / "flows_states.csv"))
    problems.extend(p_)
    warnings.extend(w_)
    overrides()
    other_tables(set(n.id))
    evidence_and_exclusions(set(n.id))
    for logo in white_logos():
        problems.append(f"logos/{logo}: white ink, invisible on the white page of the figures")
    for dic in DICTIONARIES:
        problems.extend(dictionary_gaps(dic))
    osh.info(f"dictionaries: {len(documented_files())} files of data/ and results/ looked up")
    if warnings:
        osh.warning("\nwarnings (not failing):\n" + "\n".join(warnings))
    if problems:
        osh.error("\nproblems:\n" + "\n".join(problems))
        sys.exit(1)
    osh.info("all checks passed")
