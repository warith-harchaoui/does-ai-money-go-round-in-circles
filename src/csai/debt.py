"""The debt layer of the study: who lends to whom, how much, how and against what.

Reads ``data/debt/`` (the instruments, each with its source, date and exact wording; the lenders; the maturity
schedules of the filings; the bond tranches copied from the pricing term sheets; the equity raised on markets; the
ECB reference rates), with ``data/`` and ``results/tables/exposure_sellers_H1.csv`` from the rest of the study.
Writes ``results/debt/*.csv``, ``results/debt.json`` and ``results/tables/debt_*.csv``.

Run ``python -m csai.debt`` from the repository root, after ``make results``.

Conventions, stated once (amounts in billions of US dollars, parsed by ``amounts.parse`` as in the dataset):

- ``layer`` says what a row is: ``debt`` (money owed today), ``undrawn`` (committed and not drawn),
  ``contingent`` (a guarantee, owed only if something happens), ``lease_commitment`` (rents of leases not yet
  commenced), ``repaid``, ``converted``, ``talks``. Only ``debt`` rows are ever summed as debt;
- ``final_borrower`` is the company whose AI capacity the money builds and whose payments repay it (the tenant
  of a data-center vehicle); ``borrower_vehicle`` is the legal borrower when it differs;
- ``ai_link``: ``direct`` (a GPU loan, a data-center vehicle, a neocloud's or an AI lab's debt, or a bond whose
  issuer tied it to AI capacity), ``ai_era`` (a general-purpose bond or loan of a large spender, issued since
  Sept. 2025, the start of the wave of AI-related issuance), ``legacy`` (older debt of the same balance sheets);
- three readings, no more: ``low`` = direct rows at their low value (firm money: a ceiling counts 0);
  ``mid`` = direct and AI-era rows at their headline value; ``high`` = direct, AI-era and legacy rows at their high
  value, plus undrawn commitments. Contingent guarantees and lease commitments are reported apart, never added;
- foreign-currency amounts are converted at the ECB reference rate of the row's ``as_of`` date (last rate on or
  before it); amounts that a 10-Q already gives in dollars are kept as given.

No threshold, no verdict: every output is a value with its proof status.

Notes
-----
A reported amount converted from another currency gets the proof status ``reported_converted``.

See Also
--------
csai.amounts : parses the ``amount_text`` of every instrument.
csai.measures : writes ``results/tables/exposure_sellers_H1.csv``, read here for the labs' promises.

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
import logging
from pathlib import Path

import numpy as np
import os_helper as osh
import pandas as pd

from .amounts import parse
from .conventions import init_logging

logger = logging.getLogger(__name__)

# Repository root (this file lives in src/csai/). DEBT, CUR and RAW all point to data/debt/: the names say what is read
# (current tables, raw downloads), not where. OUT holds the clean copy of the debt layer; TAB holds the tables shared
# with csai.measures.
ROOT = Path(__file__).resolve().parents[2]
DEBT = ROOT / "data" / "debt"
CUR = DEBT
RAW = DEBT
OUT = ROOT / "results" / "debt"
CLEAN = ROOT / "data"
RES = ROOT / "results"
TAB = RES / "tables"

# Fields of csai.amounts.Amount kept for each instrument; debt has no yearly part, so only the stock readings are kept.
AMOUNT_COLS = ["stock_low", "stock_mid", "stock_high", "proof", "bound", "partial", "disclosed"]
CUTOFF_YEAR = 2030            # "before 2031": everything maturing in 2030 or earlier
GPU_LIFE = (3, 6)             # useful life of a GPU in years, the span the debate quotes (Meta: 5.5)
HYPERSCALERS = ["amazon", "google", "meta", "microsoft", "oracle"]   # the BIS's five largest hyperscalers


def num(x, nd=3):
    """Round a number for JSON output, mapping None and NaN to None.

    Parameters
    ----------
    x : float, int, numpy scalar or None
        The number.
    nd : int, default 3
        Number of decimals kept.

    Returns
    -------
    float or None
        ``round(float(x), nd)``, or None when ``x`` is None or NaN.
    """
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


def share(a, b):
    """Return ``a / b`` rounded by :func:`num`, or None when ``b`` is zero.

    Parameters
    ----------
    a : float
        The part.
    b : float
        The whole.

    Returns
    -------
    float or None
        The share, rounded to three decimals, or None when ``b`` is zero.
    """
    # A zero or missing denominator gives None (null in the JSON) rather than a division by zero.
    return num(a / b) if b else None


# --------------------------------------------------------------------------- loading
def fx_rates() -> pd.DataFrame:
    """Read the ECB reference rates, units of each currency per euro, one column per currency.

    Returns
    -------
    pandas.DataFrame
        Indexed by date (sorted), one column per currency of the ECB file plus ``EUR`` (always 1.0).
    """
    # ECB reference rates are quoted as units of each currency per euro: one row per (currency, day) in the download,
    # pivoted to one column per currency.
    r = pd.read_csv(RAW / "ecb_exr_usd_gbp_jpy_cad_per_eur.csv", usecols=["CURRENCY", "TIME_PERIOD", "OBS_VALUE"])
    r = r.pivot(index="TIME_PERIOD", columns="CURRENCY", values="OBS_VALUE")
    r.index = pd.to_datetime(r.index)
    # The euro is the base: one euro per euro, so euro amounts go through the same formula.
    r["EUR"] = 1.0
    return r.sort_index()


# Units per US dollar of the currencies pegged to it: Saudi riyal (SAMA, since 1986), UAE dirham (CBUAE, since 1997),
# Qatari riyal (QCB, since 2001), Bahraini dinar (CBB, since 2001), Omani rial (CBO, since 1986). The Kuwaiti dinar
# follows a basket, not the dollar alone, and stays out.
USD_PEGS = {"SAR": 3.75, "AED": 3.6725, "QAR": 3.64, "BHD": 0.376, "OMR": 0.3845}


def usd_per_unit(fx: pd.DataFrame, ccy: str, date: str) -> float:
    """Return the US dollars per unit of a currency at the last ECB rate on or before a date, or at its dollar peg.

    Parameters
    ----------
    fx : pandas.DataFrame
        The rates, as returned by :func:`fx_rates`.
    ccy : str
        ISO currency code, for example ``"EUR"`` or ``"JPY"``.
    date : str
        ISO date, for example ``"2026-09-30"``.

    Returns
    -------
    float
        1.0 for ``"USD"``; the inverse of the peg for a currency of ``USD_PEGS`` (Gulf currencies, for which the ECB
        publishes no rate); else the USD per euro over the currency per euro of that day.

    Raises
    ------
    IndexError
        When ``fx`` has no rate on or before ``date``.
    KeyError
        When ``ccy`` is not a column of ``fx``.
    """
    if ccy == "USD":
        return 1.0
    # Gulf currencies are pegged to the dollar and the ECB publishes no rate for them.
    if ccy in USD_PEGS:
        return 1.0 / USD_PEGS[ccy]
    # Last rate on or before the date (no rate is published on weekends and holidays). Dollars per unit = (dollars per
    # euro) / (units per euro).
    row = fx.loc[: pd.Timestamp(date)].iloc[-1]
    return float(row["USD"] / row[ccy])


def load_instruments(fx: pd.DataFrame) -> pd.DataFrame:
    """Read ``data/debt/instruments.csv`` and add the parsed amounts, in dollars, and the derived columns.

    Parameters
    ----------
    fx : pandas.DataFrame
        The rates, as returned by :func:`fx_rates`.

    Returns
    -------
    pandas.DataFrame
        The instruments with the columns of ``AMOUNT_COLS``, ``usd_per_unit``, ``bn_low``, ``bn_mid``,
        ``bn_high`` (billions of US dollars at the rate of ``as_of``), ``lender_label``, ``counted`` (an
        active row of the ``debt`` layer), ``due_before_2031_share`` and ``issue_year``.

    Raises
    ------
    AssertionError
        When a ``lender_id`` is missing from ``data/debt/lenders.csv``.
    pandas.errors.MergeError
        When ``lenders.csv`` holds a ``lender_id`` twice.
    ValueError
        When an ``amount_text`` does not parse (see :func:`csai.amounts.parse`).
    """
    d = pd.read_csv(CUR / "instruments.csv")
    d = d.reset_index(drop=True)
    # Parse each amount text in its own currency, billions of units; parse raises ValueError on a text it does not read.
    amt = pd.DataFrame([parse(t).as_dict() for t in d.amount_text], index=d.index)[AMOUNT_COLS]
    d = pd.concat([d, amt], axis=1)
    d["usd_per_unit"] = [usd_per_unit(fx, c, a) for c, a in zip(d.currency, d.as_of)]
    # Convert the three readings to billions of US dollars at the rate of the row's as_of date.
    for k in ("low", "mid", "high"):
        d[f"bn_{k}"] = d[f"stock_{k}"] * d.usd_per_unit
    if (d.currency != "USD").any():
        # A converted amount is still reported, but its dollar value depends on our choice of rate: the proof status
        # says so.
        conv = d.currency != "USD"
        d.loc[conv & (d.proof == "reported"), "proof"] = "reported_converted"
    lend = pd.read_csv(CUR / "lenders.csv")
    # validate="m:1" raises a MergeError when lenders.csv holds a lender_id twice; the assert below catches a lender_id
    # missing from lenders.csv.
    d = d.merge(lend[["lender_id", "label"]].rename(columns={"label": "lender_label"}), on="lender_id", how="left",
                validate="m:1")
    assert d.lender_label.notna().all(), d[d.lender_label.isna()].lender_id.unique()
    # Only active rows of the debt layer are summed as debt (see the module conventions).
    d["counted"] = (d.layer == "debt") & (d.status == "active")
    d["due_before_2031_share"] = maturity_shares(d)
    # Year of issue from the first four characters of issue_date; NaN when the date is missing.
    d["issue_year"] = pd.to_numeric(d.issue_date.astype(str).str[:4], errors="coerce")
    return d


def maturity_shares(d: pd.DataFrame) -> pd.Series:
    """Return the share of each row's principal that matures in 2030 or earlier.

    From its tranches when the term sheets give them, else from its first and last maturity years; NaN when
    neither settles it.

    Parameters
    ----------
    d : pandas.DataFrame
        Instruments with ``tranche_keys`` (offering keys joined by ``;``), ``maturity_first`` and
        ``maturity_last``.

    Returns
    -------
    pandas.Series
        One share between 0 and 1 per row, aligned on ``d``.

    Notes
    -----
    The tranche share weighs each tranche by its principal in its own currency (``principal_ccy_bn`` of
    ``data/debt/tranches.csv``). Without tranches, a row is 1.0 when its last maturity is 2030 or earlier,
    0.0 when its first maturity is after 2030.
    """
    tr = pd.read_csv(CUR / "tranches.csv")
    out = []
    for keys, first, last in zip(d.tranche_keys.fillna(""), d.maturity_first, d.maturity_last):
        # With bond tranches: the share of the principal (in the currency of issue) whose tranche matures in CUTOFF_YEAR
        # or earlier.
        if keys:
            t = tr[tr.offering_key.isin(keys.split(";"))]
            out.append(t[t.maturity_year <= CUTOFF_YEAR].principal_ccy_bn.sum() / t.principal_ccy_bn.sum())
        # Without tranches: all due when the last maturity falls by the cutoff, none when the first one falls after it,
        # unknown (NaN) otherwise.
        elif pd.notna(last) and last <= CUTOFF_YEAR:
            out.append(1.0)
        elif pd.notna(first) and first > CUTOFF_YEAR:
            out.append(0.0)
        else:
            out.append(np.nan)
    return pd.Series(out, index=d.index)


# --------------------------------------------------------------------------- measures
def readings(d: pd.DataFrame) -> pd.DataFrame:
    """Return the low, mid, high AI-linked debt per final borrower (see the module docstring).

    Parameters
    ----------
    d : pandas.DataFrame
        The instruments, as returned by :func:`load_instruments`.

    Returns
    -------
    pandas.DataFrame
        Indexed by ``final_borrower``, billions of US dollars: ``debt_low``, ``debt_mid``, ``debt_high``,
        ``balance_sheet_mid`` and ``off_balance_mid`` (the mid split by balance sheet), ``legacy_mid``,
        ``undrawn_high``, ``n_rows_counted``, and the shares of ``debt_mid`` that are reported
        (``reported_share_mid``) and from a primary source (``primary_source_share_mid``).
    """
    # The three readings per final borrower: low takes the direct rows at their low value, mid the direct and AI-era
    # rows at their headline, high every counted row at its high value plus undrawn commitments.
    c = d[d.counted]
    low = c[c.ai_link == "direct"].groupby("final_borrower").bn_low.sum()
    mid = c[c.ai_link.isin(["direct", "ai_era"])].groupby("final_borrower").bn_mid.sum()
    high = c.groupby("final_borrower").bn_high.sum().add(
        d[d.layer == "undrawn"].groupby("final_borrower").bn_high.sum(), fill_value=0)
    m = c[c.ai_link.isin(["direct", "ai_era"])]
    # A borrower absent from one reading gets 0 there.
    t = pd.DataFrame({"debt_low": low, "debt_mid": mid, "debt_high": high}).fillna(0.0)
    t["balance_sheet_mid"] = m[~m.off_balance].groupby("final_borrower").bn_mid.sum()
    t["off_balance_mid"] = m[m.off_balance].groupby("final_borrower").bn_mid.sum()
    t["legacy_mid"] = c[c.ai_link == "legacy"].groupby("final_borrower").bn_mid.sum()
    t["undrawn_high"] = d[d.layer == "undrawn"].groupby("final_borrower").bn_high.sum()
    t["n_rows_counted"] = c.groupby("final_borrower").size()
    # Reported includes reported_converted; both shares are of the mid reading.
    t["reported_share_mid"] = m[m.proof.str.startswith("reported")].groupby("final_borrower").bn_mid.sum() / t.debt_mid
    t["primary_source_share_mid"] = m[m.source_type == "primary"].groupby("final_borrower").bn_mid.sum() / t.debt_mid
    return t.fillna({"balance_sheet_mid": 0.0, "off_balance_mid": 0.0, "legacy_mid": 0.0, "undrawn_high": 0.0})


def split(m: pd.DataFrame, by: str) -> pd.DataFrame:
    """Split the mid debt of some rows by one or several columns.

    Parameters
    ----------
    m : pandas.DataFrame
        Instrument rows with ``bn_mid`` and ``debt_id``.
    by : str or list of str
        The column or columns to group by.

    Returns
    -------
    pandas.DataFrame
        One row per group, sorted by ``bn_mid`` (largest first): ``bn_mid``, ``n`` (rows) and ``share_mid``.
    """
    # Mid debt and row count per group, with each group's share of the total, largest first.
    g = m.groupby(by).agg(bn_mid=("bn_mid", "sum"), n=("debt_id", "size"))
    g["share_mid"] = g.bn_mid / g.bn_mid.sum()
    return g.sort_values("bn_mid", ascending=False, kind="stable")


def maturity_tables(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tabulate what falls due before 2031, from the rows and from the schedules of the filings.

    Parameters
    ----------
    d : pandas.DataFrame
        The instruments, as returned by :func:`load_instruments`.

    Returns
    -------
    rows : pandas.DataFrame
        Per final borrower, over its counted direct and AI-era rows: ``debt_mid``, ``due_before_2031_mid``
        and ``unknown_maturity_mid`` (the mid debt of rows whose share due before 2031 is unknown).
    filings : pandas.DataFrame
        Per borrower of ``data/debt/maturities.csv``: ``as_of``, ``total``, ``due_by_end_2030``,
        ``due_by_end_fy_ending_2031`` and ``share_by_end_2030``.
    """
    # From the rows: the mid debt times its share due before 2031; rows of unknown maturity are summed apart.
    m = d[d.counted & d.ai_link.isin(["direct", "ai_era"])].copy()
    m["due_before_2031_mid"] = m.bn_mid * m.due_before_2031_share
    rows = m.groupby("final_borrower").agg(debt_mid=("bn_mid", "sum"), due_before_2031_mid=("due_before_2031_mid", "sum"),
                                           unknown_maturity_mid=("bn_mid", lambda s: s[m.loc[s.index,
                                                                 "due_before_2031_share"].isna()].sum()))
    # From the filings: each borrower's own schedule of principal repayments, summed to the end of 2030 and to the end
    # of a fiscal year ending in 2031 (some fiscal years end mid-year).
    sched = pd.read_csv(CUR / "maturities.csv")
    sched["period_end"] = pd.to_datetime(sched.period_end)
    f = sched.groupby("borrower").apply(lambda g: pd.Series({
        "as_of": g.as_of.iloc[0], "total": g.total_bn_usd.iloc[0],
        "due_by_end_2030": g[g.period_end <= "2030-12-31"].principal_bn_usd.sum(),
        "due_by_end_fy_ending_2031": g[g.period_end <= "2031-12-31"].principal_bn_usd.sum()}), include_groups=False)
    f["share_by_end_2030"] = f.due_by_end_2030 / f.total
    return rows, f


def gpu_tenor(d: pd.DataFrame) -> pd.DataFrame:
    """List the GPU-secured debt: years from issue to last maturity, against a GPU life of three to six years.

    Parameters
    ----------
    d : pandas.DataFrame
        The instruments, as returned by :func:`load_instruments`.

    Returns
    -------
    pandas.DataFrame
        One counted row with GPU collateral per line, with ``tenor_years`` (NaN when a year is missing) and
        ``outlives_3y_gpu``, ``outlives_6y_gpu`` (tenor longer than that GPU life).
    """
    g = d[d.counted & (d.collateral == "gpu")].copy()
    # Tenor in years from issue to last maturity, compared with both ends of the GPU_LIFE span: a loan that outlives its
    # collateral is repaid by GPUs past their useful life.
    g["tenor_years"] = g.maturity_last - g.issue_year
    for y in GPU_LIFE:
        g[f"outlives_{y}y_gpu"] = g.tenor_years > y
    return g[["debt_id", "final_borrower", "borrower_vehicle", "instrument", "lender_id", "issue_date", "maturity",
              "bn_mid", "bn_low", "tenor_years", "outlives_3y_gpu", "outlives_6y_gpu", "due_before_2031_share"]]


def equity_compare(r: pd.DataFrame) -> pd.DataFrame:
    """Compare the debt with the equity the same companies received.

    In the dataset (current investments, companies and states, mid, H = 1) and on public markets
    (data/debt/equity_raises.csv).

    Parameters
    ----------
    r : pandas.DataFrame
        Readings per final borrower, as returned by :func:`readings`, with ``debt_mid`` and ``debt_low``.

    Returns
    -------
    pandas.DataFrame
        Indexed like ``r``, billions of US dollars, 0 where nothing is recorded: ``debt_mid``, ``debt_low``,
        ``equity_dataset_companies_mid``, ``equity_dataset_states_mid``, ``equity_markets_mid``, and the debt
        share of debt plus dataset equity (``debt_share_vs_dataset_equity``) and of debt plus all equity
        (``debt_share_vs_all_equity``).

    Notes
    -----
    State money counts only when it is an investment paid to the company (``direction`` is
    ``pays_vers_entreprise``).
    """
    fc = pd.read_csv(CLEAN / "flows_companies.csv")
    fs = pd.read_csv(CLEAN / "flows_states.csv")
    # Equity each borrower received in the dataset: current investments from companies, and from states to companies
    # (pays_vers_entreprise, French for country to company), at mid, H = 1, billions of US dollars.
    inv = fc[fc.current & (fc.kind == "investment")]
    led = (inv.stock_mid + inv.yearly_mid).groupby(inv.target).sum(min_count=1)
    sinv = fs[fs.current & (fs.kind == "investment") & (fs.direction == "pays_vers_entreprise")]
    led_s = (sinv.stock_mid + sinv.yearly_mid).groupby(sinv.company).sum(min_count=1)
    # Equity raised on markets (share sales, convertible preferred stock), parsed like any other amount.
    eq = pd.read_csv(CUR / "equity_raises.csv")
    eq["bn_mid"] = [parse(t).stock_mid for t in eq.amount_text]
    mk = eq.groupby("company").bn_mid.sum()
    t = pd.DataFrame({"debt_mid": r.debt_mid, "debt_low": r.debt_low})
    t["equity_dataset_companies_mid"] = led.reindex(t.index)
    t["equity_dataset_states_mid"] = led_s.reindex(t.index)
    t["equity_markets_mid"] = mk.reindex(t.index)
    # A borrower with no equity in a source gets 0, so the shares below stay defined.
    t = t.fillna(0.0)
    e1 = t.equity_dataset_companies_mid + t.equity_dataset_states_mid
    # Share of debt in debt plus equity, against the dataset's equity alone and against all equity.
    t["debt_share_vs_dataset_equity"] = t.debt_mid / (t.debt_mid + e1)
    t["debt_share_vs_all_equity"] = t.debt_mid / (t.debt_mid + e1 + t.equity_markets_mid)
    return t


# --------------------------------------------------------------------------- main
def main() -> None:
    """Compute the debt layer and write its tables and ``results/debt.json``.

    Notes
    -----
    Writes ``results/debt/*.csv``, ``results/debt.json`` and ``results/tables/debt_*.csv``. Needs
    ``results/tables/exposure_sellers_H1.csv`` from ``make results``. Also prints the headline sections of
    ``debt.json`` and the readings of each borrower.
    """
    osh.make_directory(OUT)
    osh.make_directory(TAB)
    fx = fx_rates()
    d = load_instruments(fx)
    nodes = pd.read_csv(CLEAN / "nodes.csv").set_index("id")
    lenders = pd.read_csv(CUR / "lenders.csv")

    # clean layer
    # Clean copies of the inputs, with the dollar columns added; tranches are converted at the rate of their offering
    # date.
    d.to_csv(OUT / "instruments.csv", index=False, float_format="%.12g")
    tr = pd.read_csv(CUR / "tranches.csv")
    tr["usd_per_unit"] = [usd_per_unit(fx, c, a) for c, a in zip(tr.currency, tr.offering_date)]
    tr["principal_bn_usd_at_issue"] = tr.principal_ccy_bn * tr.usd_per_unit
    tr.to_csv(OUT / "tranches.csv", index=False, float_format="%.12g")
    pd.read_csv(CUR / "maturities.csv").to_csv(OUT / "maturities.csv", index=False, float_format="%.12g")
    c = d[d.counted]
    m = c[c.ai_link.isin(["direct", "ai_era"])]
    lt = lenders.set_index("lender_id")
    # Per lender: the counted AI-linked mid debt and the number of rows of any layer.
    lt["bn_mid_counted"] = m.groupby("lender_id").bn_mid.sum()
    lt["n_rows"] = d.groupby("lender_id").size()
    lt.fillna({"bn_mid_counted": 0.0, "n_rows": 0}).to_csv(OUT / "lenders.csv", float_format="%.12g")

    # per borrower, with market value and the labs' promises
    r = readings(d)
    r["in_dataset"] = r.index.isin(nodes.index)
    r["value_bn_usd"] = nodes.value_bn_usd.reindex(r.index)
    r["value_measure"] = nodes.value_measure.reindex(r.index)
    # The labs' promises to each borrower, from csai.measures (run make results first); a zero promise becomes NaN so
    # that the ratio is NaN, not infinite.
    ex = pd.read_csv(TAB / "exposure_sellers_H1.csv", index_col=0)
    r["labs_promises_mid"] = ex.inflow_labs_mid.reindex(r.index)
    r["labs_promises_low"] = ex.inflow_labs_low.reindex(r.index)
    r["all_promises_mid"] = ex.inflow_all_mid.reindex(r.index)
    for k in ("low", "mid", "high"):
        r[f"debt_{k}_over_value"] = r[f"debt_{k}"] / r.value_bn_usd
    r["debt_mid_over_labs_promises_mid"] = r.debt_mid / r.labs_promises_mid.replace(0, np.nan)
    r["debt_mid_over_all_promises_mid"] = r.debt_mid / r.all_promises_mid.replace(0, np.nan)
    r = r.sort_values("debt_mid", ascending=False, kind="stable")
    # Twelve significant digits, so that the last bit of a float does not change the file between macOS and Linux
    r.to_csv(TAB / "debt_by_borrower.csv", float_format="%.12g")

    # splits of the AI-linked debt (mid, counted rows)
    by_type = split(m, "lender_type")
    by_type.to_csv(TAB / "debt_by_lender_type.csv", float_format="%.12g")
    by_lender = split(m, ["lender_id", "lender_label", "lender_type"])
    by_lender.to_csv(TAB / "debt_by_lender.csv", float_format="%.12g")
    by_coll = split(m, "collateral")
    by_coll.to_csv(TAB / "debt_by_collateral.csv", float_format="%.12g")
    by_instr = split(m, "instrument")
    by_instr.to_csv(TAB / "debt_by_instrument.csv", float_format="%.12g")
    # The direct rows alone, for the shares computed without the AI-era bonds.
    direct = m[m.ai_link == "direct"]

    # maturities
    mat_rows, mat_filings = maturity_tables(d)
    mat_rows.to_csv(TAB / "debt_maturities_rows.csv", float_format="%.12g")
    mat_filings.to_csv(TAB / "debt_maturities_filings.csv", float_format="%.12g")
    gt = gpu_tenor(d)
    gt.to_csv(TAB / "debt_gpu_tenor.csv", index=False, float_format="%.12g")

    # contingent guarantees and lease commitments, apart
    # Listed apart and never added to the debt: guarantees, rents of leases not yet commenced and undrawn commitments.
    cont = d[d.layer.isin(["contingent", "lease_commitment", "undrawn"])][
        ["debt_id", "layer", "final_borrower", "guarantor", "lender_id", "instrument", "amount_text", "bn_low", "bn_mid",
         "bn_high", "as_of", "source_type", "source_url"]]
    cont.to_csv(TAB / "debt_contingent_leases_undrawn.csv", index=False, float_format="%.12g")

    eqc = equity_compare(r)
    eqc.to_csv(TAB / "debt_vs_equity.csv", float_format="%.12g")

    # the BIS cross-check: 2026 bond issuance of the five hyperscalers, January to September
    # Bonds issued by the parent company itself (no vehicle), from January to September 2026, the window of the BIS
    # figure.
    hb = c[c.final_borrower.isin(HYPERSCALERS) & c.instrument.eq("bond") & c.borrower_vehicle.isna()
           & c.issue_date.astype(str).str.startswith("2026") & (c.issue_date.astype(str) <= "2026-09-30")]

    # Headline totals at the three readings, billions of US dollars; high adds the undrawn commitments to every counted
    # row.
    T = lambda col, frame=c: num(frame[col].sum())
    tot = {"low": num(c[c.ai_link == "direct"].bn_low.sum()), "mid": T("bn_mid", m),
           "high": num(c.bn_high.sum() + d[d.layer == "undrawn"].bn_high.sum())}
    # Private credit, strict (private-credit lenders) and broad (adding private placements of any lender).
    priv_strict = m[m.lender_type == "private_credit"].bn_mid.sum()
    priv_broad = m[(m.lender_type == "private_credit") | m.private_placement].bn_mid.sum()
    gpu_m = gt.bn_mid.sum()
    out = {
        "conventions": {
            "unit": "billions of US dollars", "layers_summed_as_debt": ["debt"], "low": "direct rows, low value",
            "mid": "direct + ai_era rows, headline value", "high": "direct + ai_era + legacy rows at high value + undrawn",
            "ai_era_start": "2025-09", "maturity_cutoff_year": CUTOFF_YEAR, "gpu_life_years": list(GPU_LIFE),
            "fx": "ECB reference rate on or before each row's as_of date",
        },
        "inventory": {
            "rows": len(d), "rows_counted_as_debt": int(d.counted.sum()), "rows_by_layer": d.layer.value_counts().to_dict(),
            "final_borrowers": int(d.final_borrower.nunique()),
            "final_borrowers_in_dataset": int(d[d.final_borrower.isin(nodes.index)].final_borrower.nunique()),
            "vehicles": int(d.borrower_vehicle.nunique()), "lenders": len(lenders),
            "lenders_by_type": lenders.lender_type.value_counts().to_dict(),
            "rows_primary_source": int((d.source_type == "primary").sum()), "rows_press": int((d.source_type == "press").sum()),
            "tranches": len(tr),
        },
        "totals": {
            "ai_debt": tot,
            "ai_debt_direct_mid": num(direct.bn_mid.sum()),
            "ai_debt_ai_era_mid": num(m[m.ai_link == "ai_era"].bn_mid.sum()),
            "legacy_mid": num(c[c.ai_link == "legacy"].bn_mid.sum()),
            "undrawn_high": num(d[d.layer == "undrawn"].bn_high.sum()),
            "proof_mix_mid": {"reported": share(m[m.proof == "reported"].bn_mid.sum(), m.bn_mid.sum()),
                              "reported_converted": share(m[m.proof == "reported_converted"].bn_mid.sum(), m.bn_mid.sum()),
                              "estimated": share(m[m.proof == "estimated"].bn_mid.sum(), m.bn_mid.sum())},
            "primary_source_share_mid": share(m[m.source_type == "primary"].bn_mid.sum(), m.bn_mid.sum()),
        },
        # Numbers are rounded, booleans kept as JSON booleans, strings kept as they are.
        "by_borrower": {i: {k: num(v) if not isinstance(v, (bool, np.bool_, str)) else (bool(v) if not isinstance(v, str) else v)
                            for k, v in row.items()} for i, row in r.iterrows()},
        "shares_mid": {
            "gpu_collateral": share(by_coll.bn_mid.get("gpu", 0), m.bn_mid.sum()),
            "data_center_collateral": share(by_coll.bn_mid.get("data_center", 0), m.bn_mid.sum()),
            "gpu_or_data_center": share(by_coll.bn_mid.reindex(["gpu", "data_center"]).fillna(0).sum(), m.bn_mid.sum()),
            "gpu_data_center_or_equipment": share(by_coll.bn_mid.reindex(["gpu", "data_center", "equipment"]).fillna(0).sum(),
                                                  m.bn_mid.sum()),
            "off_balance": share(m[m.off_balance].bn_mid.sum(), m.bn_mid.sum()),
            "private_credit_strict": share(priv_strict, m.bn_mid.sum()),
            "private_credit_incl_private_placements": share(priv_broad, m.bn_mid.sum()),
            "by_lender_type": {k: num(v) for k, v in by_type.share_mid.items()},
            "by_instrument": {k: num(v) for k, v in by_instr.share_mid.items()},
            "direct_only": {
                "gpu_or_data_center": share(direct[direct.collateral.isin(["gpu", "data_center"])].bn_mid.sum(), direct.bn_mid.sum()),
                "off_balance": share(direct[direct.off_balance].bn_mid.sum(), direct.bn_mid.sum()),
                "private_credit_strict": share(direct[direct.lender_type == "private_credit"].bn_mid.sum(), direct.bn_mid.sum()),
                "by_lender_type": {k: num(v) for k, v in split(direct, "lender_type").share_mid.items()},
            },
        },
        "lenders_top": {f"{i[0]}": {"label": i[1], "type": i[2], "bn_mid": num(x.bn_mid), "share_mid": num(x.share_mid)}
                        for i, x in by_lender.head(12).iterrows()},
        "maturities": {
            "due_before_2031_mid": num(mat_rows.due_before_2031_mid.sum()),
            "unknown_maturity_mid": num(mat_rows.unknown_maturity_mid.sum()),
            "share_due_before_2031_of_known": share(mat_rows.due_before_2031_mid.sum(),
                                                    m.bn_mid.sum() - mat_rows.unknown_maturity_mid.sum()),
            "by_borrower": {i: {k: num(v) for k, v in x.items()} for i, x in mat_rows.iterrows()},
            "filings": {i: {k: (num(v) if not isinstance(v, str) else v) for k, v in x.items()} for i, x in mat_filings.iterrows()},
        },
        "gpu_secured": {
            "bn_mid": num(gpu_m), "bn_low": num(gt.bn_low.sum()), "rows": len(gt),
            "with_known_tenor_mid": num(gt[gt.tenor_years.notna()].bn_mid.sum()),
            # Tenor weighted by mid debt, over the rows of known tenor.
            "weighted_tenor_years": num((gt.tenor_years * gt.bn_mid).sum() / gt[gt.tenor_years.notna()].bn_mid.sum()),
            "outlives_3y_gpu_mid": num(gt[gt.outlives_3y_gpu].bn_mid.sum()),
            "outlives_6y_gpu_mid": num(gt[gt.outlives_6y_gpu].bn_mid.sum()),
            "due_before_2031_mid": num((gt.bn_mid * gt.due_before_2031_share).sum()),
            "unknown_maturity_mid": num(gt[gt.due_before_2031_share.isna()].bn_mid.sum()),
        },
        "contingent": {
            "by_guarantor_high": {k: num(v) for k, v in d[d.layer == "contingent"].groupby("guarantor").bn_high.sum().items()},
            "rows": {x.debt_id: {"final_borrower": x.final_borrower, "guarantor": x.guarantor, "bn_high": num(x.bn_high),
                                 "bound": x.bound, "source_type": x.source_type, "instrument": x.instrument,
                                 "status": x.status} for x in d[d.layer == "contingent"].itertuples()},
        },
        "lease_commitments_not_commenced": {x.final_borrower: {"bn": num(x.bn_mid), "as_of": x.as_of, "source_type": x.source_type}
                                            for x in d[d.layer == "lease_commitment"].itertuples()},
        "undrawn": {x.debt_id: {"final_borrower": x.final_borrower, "lender": x.lender_id, "bn_high": num(x.bn_high)}
                    for x in d[d.layer == "undrawn"].itertuples()},
        "debt_vs_equity": {i: {k: num(v) for k, v in x.items()} for i, x in eqc.iterrows()},
        "bis_crosscheck": {"hyperscaler_bonds_2026_jan_sep_in_layer": num(hb.bn_mid.sum()),
                           "by_issuer": {k: num(v) for k, v in hb.groupby("final_borrower").bn_mid.sum().items()},
                           # BIS Bulletin 140 figure, billions of US dollars; the same value as hyperscalers_bonds_2026
                           # in external_anchors.csv.
                           "bis_bulletin_140_value": 222.0,
                           "note": "BIS: gross bond issuance of the five largest hyperscalers by Sept. 2026 (external_anchors.csv)"},
    }
    # default=lambda o: None writes any value JSON cannot encode as null.
    (RES / "debt.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: None))
    logger.info(json.dumps({k: out[k] for k in ("inventory", "totals", "shares_mid", "gpu_secured", "bis_crosscheck")}, indent=1,
                        ensure_ascii=False, default=lambda o: None))
    logger.info(r[["debt_low", "debt_mid", "debt_high", "off_balance_mid", "value_bn_usd", "debt_mid_over_value",
                "labs_promises_mid", "debt_mid_over_labs_promises_mid"]].round(3).to_string())


if __name__ == "__main__":
    init_logging()
    main()
