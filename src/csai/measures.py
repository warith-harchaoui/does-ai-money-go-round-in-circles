"""Every measure of the study, computed from the tables of ``data/``.

Run ``python -m csai.measures`` (or ``make results``). Writes ``results/measures.json`` (every headline
number, with its proof status) and ``results/tables/*.csv`` (what the figures read).

Conventions, stated once and used everywhere:

- money flows in the direction of the arrow: a buyer pays a seller, an investor pays an investee;
- a flow is *current* when its status is active, reduced or announced (the ``current`` column of the tables);
- a yearly flow counts for ``H`` years (``H = 1`` is the dataset's convention; ``H = 5`` matches the five-year
  span of the largest multi-year commitments); every result that depends on ``H`` is given for both;
- ``low`` keeps only firm money (a ceiling counts 0), ``mid`` is the headline, ``high`` takes ceilings at face value;
- proof status of a number: ``reported`` (published by a company, a regulator or the press, copied as is),
  ``estimated`` (an analyst's or our own calculation from published quantities, marked « ≈ » in the dataset),
  ``measured`` (computed by this code from the dataset; its inputs' reported/estimated mix is given beside it).

Notes
-----
The Monte Carlo draws are seeded (``RNG_SEED``), so two runs on the same tables write the same files.

See Also
--------
csai.amounts : parses the amount strings into the numeric columns read here.
csai.debt : the debt layer, which reads ``results/tables/exposure_sellers_H1.csv`` written here.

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

import networkx as nx
import numpy as np
import os_helper as osh
import pandas as pd

from . import nature

logger = logging.getLogger(__name__)

# Repository root (this file lives in src/csai/). The tables are read from data/ and every output goes under results/.
ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data"
CUR = ROOT / "data"
RES = ROOT / "results"
TAB = RES / "tables"

# The two AI labs whose promises the study follows: their purchases are the "labs" columns of every table.
LABS = ["openai", "anthropic"]
# sellers whose customer concentration the results read: the chip makers and the compute renters
CONCENTRATION_SELLERS = ["nvidia", "amd", "broadcom", "cerebras", "oracle", "coreweave", "nscale", "nebius"]
# Layers of the AI stack, from chips to applications, in the order of the rows and columns of the layer matrices, then
# the finance layer (decision 82 of the census): funds and asset managers, whose money comes from their own investors.
LAYERS = ["hardware", "compute", "models", "uses", "finance"]
# The layer whose money enters the system from outside: its investments are read in the layer matrices and in the
# ``finance`` block of measures.json, never in the core measures (see :func:`in_system`).
FINANCE = "finance"
# Seed of the Monte Carlo draws (a date, 2026-11-22), so that two runs write the same files; N_DRAWS random valuations
# per setting, enough for stable 5th and 95th percentiles.
RNG_SEED = 20261122
N_DRAWS = 2000
from .conventions import STALE_YEARS, STUDY_DATE, init_logging


# --------------------------------------------------------------------------- loading and valuing
def load():
    """Read the four tables of ``data/`` that the measures use.

    Returns
    -------
    nodes : pandas.DataFrame
        ``nodes.csv``: one row per company, with its layer, region and value.
    fc : pandas.DataFrame
        ``flows_companies.csv``: the flows between companies.
    fs : pandas.DataFrame
        ``flows_states.csv``: the flows between states and companies.
    anchors : pandas.DataFrame
        ``external_anchors.csv``: the published totals the dataset is compared with.
    """
    # Companies, flows between companies, flows from states, and the external anchors (totals the companies or the press
    # publish outside the dataset).
    nodes = pd.read_csv(CLEAN / "nodes.csv")
    fc = pd.read_csv(CLEAN / "flows_companies.csv")
    fs = pd.read_csv(CLEAN / "flows_states.csv")
    anchors = pd.read_csv(CUR / "external_anchors.csv")
    return nodes, fc, fs, anchors


def value(df: pd.DataFrame, which: str = "mid", H: float = 1.0) -> pd.Series:
    """Return the dollar value of each flow (billions); NaN when undisclosed.

    Parameters
    ----------
    df : pandas.DataFrame
        Flows with the columns ``stock_{which}`` and ``yearly_{which}``.
    which : {"low", "mid", "high"}, default "mid"
        The reading.
    H : float, default 1.0
        Number of years a yearly flow counts for.

    Returns
    -------
    pandas.Series
        ``stock_{which} + H * yearly_{which}``, aligned on ``df``.
    """
    # One-off part plus the yearly part counted for H years, billions of US dollars; NaN propagates for undisclosed
    # flows.
    return df[f"stock_{which}"] + H * df[f"yearly_{which}"]


def proof_mix(df: pd.DataFrame, v: pd.Series) -> dict:
    """Return the share of a dollar total that rests on reported versus estimated amounts.

    Parameters
    ----------
    df : pandas.DataFrame
        Flows with a ``proof`` column.
    v : pandas.Series
        Dollar value of each flow, aligned on ``df``; NaN values are skipped.

    Returns
    -------
    dict
        ``reported_share`` and ``estimated_share``, floats rounded to three decimals, or None when the
        total is zero.
    """
    tot = v.sum()
    # The estimated share is the rest of the total; an empty total gives None rather than a division by zero.
    rep = v[df.proof == "reported"].sum()
    return {"reported_share": round(float(rep / tot), 3) if tot else None,
            "estimated_share": round(float(1 - rep / tot), 3) if tot else None}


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
    # JSON has no NaN: a missing number is written null.
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


# --------------------------------------------------------------------------- core measures on one valuation
def in_system(fc: pd.DataFrame) -> pd.Series:
    """Say which flows run between two companies of the four layers of the AI stack.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies; ``source_layer`` and ``target_layer`` are read when present.

    Returns
    -------
    pandas.Series of bool
        True for a flow whose source and target are both outside the ``finance`` layer, aligned on ``fc``; all True
        when ``fc`` has no layer columns.

    Notes
    -----
    A fund invests the money of its own investors, so its money enters the system from outside, like the money of
    end customers or of the bond market. The core measures (purchases, round trips, Finn's index, Leontief's tracing,
    the labs' coverage) therefore leave its flows out; ``tools/check_data.py`` refuses a purchase that touches a
    fund; its investments are read in the layer matrices and in the ``finance`` block of measures.json.
    """
    keep = pd.Series(True, index=fc.index)
    for col in ("source_layer", "target_layer"):
        if col in fc:
            keep &= fc[col] != FINANCE
    return keep


def matrices(fc: pd.DataFrame, v: pd.Series, ids: list[str]):
    """Build the purchase matrix P[i,j] (i pays j for goods or services) and investment matrix I[i,j].

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies, with ``source``, ``target`` and ``kind`` columns.
    v : array_like of float
        Dollar value of each flow, in the row order of ``fc``; NaN counts as 0.
    ids : list of str
        Company ids, in the order of the rows and columns of the matrices.

    Returns
    -------
    P : numpy.ndarray
        Square ``len(ids)`` matrix of purchases, billions of US dollars.
    I : numpy.ndarray
        Square ``len(ids)`` matrix of investments, billions of US dollars.

    Notes
    -----
    Several flows between the same two companies are summed into one cell.
    """
    # Row and column position of each company id.
    idx = {k: n for n, k in enumerate(ids)}
    # An undisclosed flow (NaN) counts as 0 in the matrices.
    vv = np.nan_to_num(np.asarray(v, dtype=float))
    src = fc.source.map(idx).to_numpy()
    tgt = fc.target.map(idx).to_numpy()
    isp = (fc.kind == "purchase").to_numpy()
    P = np.zeros((len(ids), len(ids)))
    I = np.zeros_like(P)
    # np.add.at sums several flows between the same pair into one cell (plain fancy-index assignment would keep only the
    # last one). Purchases go to P, investments to I.
    np.add.at(P, (src[isp], tgt[isp]), vv[isp])
    np.add.at(I, (src[~isp], tgt[~isp]), vv[~isp])
    return P, I


def finn_cycling_index(F: np.ndarray) -> float:
    """Compute Finn's cycling index of a flow network (Finn 1976; Ulanowicz 1986).

    Parameters
    ----------
    F : numpy.ndarray
        Square matrix of flows, ``F[j, k]`` the money j pays k.

    Returns
    -------
    float
        The share of all the money moving through the network that moves in a loop, between 0 and 1. A closed loop
        (money that never leaves it) counts at its limit, a return share of 1.

    Notes
    -----
    Throughflow T_j = max(inflow_j, outflow_j): the missing side is closed by an exchange with the outside
    (money that comes from end customers, debt or equity markets, or that leaves as profit and wages).
    P[j,k] = F[j,k] / T_j is the share of j's throughflow passed to k; N = (I - P)^-1; the share of a dollar
    leaving j that ever comes back to j is (n_jj - 1) / n_jj. FCI = sum_j T_j (n_jj - 1)/n_jj / sum_j T_j:
    the share of all the money moving through the network that moves in a loop. Nodes with no throughflow
    are dropped before the inversion.
    """
    # Throughflow of each node: the larger of its inflow (column sum) and outflow (row sum); the outside world closes
    # the gap.
    T = np.maximum(F.sum(axis=0), F.sum(axis=1))
    # Drop the nodes with no throughflow: their rows would divide by zero and make I - P singular.
    keep = T > 0
    F, T = F[np.ix_(keep, keep)], T[keep]
    # P[j, k]: share of j's throughflow passed to k. N = (I - P)^-1 counts every path; its diagonal n_jj gives the share
    # (n_jj - 1) / n_jj of a dollar leaving j that comes back to j.
    P = F / T[:, None]
    try:
        N = np.linalg.inv(np.eye(len(T)) - P)
    except np.linalg.LinAlgError:
        # A closed loop (two firms paying each other the same sum, nothing else in or out) keeps a dollar forever and
        # makes I - P singular. Its limit is a return share of 1: shrink P by 1e-12, which gives that limit and leaves
        # every open part of the network as it was.
        N = np.linalg.inv(np.eye(len(T)) - P * (1 - 1e-12))
    d = np.diag(N)
    # Weight each node's return share by its throughflow: the share of all the money moving through the network that
    # moves in a loop.
    return float((T * (d - 1) / d).sum() / T.sum())


def leontief_money(P: np.ndarray, I: np.ndarray) -> dict:
    """Trace every dollar of sales back to where it entered the network, with Leontief's inverse.

    Parameters
    ----------
    P : numpy.ndarray
        Purchase matrix, ``P[i, j]`` the money i pays j for goods or services.
    I : numpy.ndarray
        Investment matrix of the same shape, ``I[i, j]`` the money i invests in j.

    Returns
    -------
    dict
        ``multiplier`` (sales booked in the network per dollar entering it), ``roundtrip_dollars`` and
        ``roundtrip_share`` (sales a seller collects, by any path, out of the money it invested itself, in
        dollars and as a share of all purchases), ``seller_roundtrip`` (that money per seller, an array in the
        order of the rows of ``P``) and ``sales`` (each seller's sales in the network).

    Notes
    -----
    Leontief (1936) wrote the economy as ``x = A x + y``: ``A[j, i]`` is what i buys from j per dollar of its
    own output, ``y`` the demand from outside, and ``x = (I - A)^-1 y``. Here the output of i is its
    throughflow T_i = max(sales_i, purchases_i), as in :func:`finn_cycling_index`, so ``A[j, i] = P[i, j] / T_i``
    and the money entering i from outside the purchases of the network is ``e_i = T_i - sales_i``
    (end customers, investors, lenders, its own cash). Then ``T = L e`` with ``L = (I - A)^-1``, and
    ``(L - I)[j, i]`` is the sales j books per dollar entering at i, by every path. On the purchases alone,
    Finn's ``N`` is the transpose of ``L``: both indices read the same inverse, Finn its diagonal, this
    function its columns.

    The equity a vendor k puts into i is a share ``I[k, i] / max(e_i, sum_k I[k, i])`` of the money entering
    i, spent like the rest of it (money is fungible). Its return to k is that share of ``e_i (L - I)[k, i]``.
    The pairwise bound of :func:`round_trips` assumes instead that each invested dollar comes back whole,
    which is why it is higher.
    """
    n = len(P)
    # Sales of each company (column sums) and its throughflow T = max(sales, purchases), as in finn_cycling_index.
    sales = P.sum(axis=0)
    T = np.maximum(sales, P.sum(axis=1))
    # Technical coefficients: A[j, i] = P[i, j] / T_i, what i buys from j per dollar of its own throughflow; 0 for a
    # company with no throughflow.
    A = np.divide(P.T, T[None, :], out=np.zeros_like(P), where=T[None, :] > 0)
    # Leontief inverse: (L - I)[j, i] is the sales j books, by every path, per dollar entering at i.
    L = np.linalg.inv(np.eye(n) - A)
    # Money entering each company from outside the purchases of the network (end customers, investors, lenders, its own
    # cash), billions of US dollars.
    e = T - sales
    # Share phi[k, i] of the money entering i that is k's equity: the denominator is at least the equity i received, so
    # that phi never exceeds 1.
    funds = np.maximum(e, I.sum(axis=0))
    phi = np.divide(I, funds[None, :], out=np.zeros_like(I), where=funds[None, :] > 0)
    # Money each investor k gets back as sales, by any path, out of the money it put into the companies it invested in
    # (money is fungible: its equity is spent like the rest of i's funds).
    back = (phi * e[None, :] * (L - np.eye(n))).sum(axis=1)
    tot = P.sum()
    # Multiplier: purchases booked in the network per dollar entering it from outside; NaN guards an empty network.
    return {"multiplier": tot / e.sum() if e.sum() else np.nan,
            "roundtrip_dollars": back.sum(), "roundtrip_share": back.sum() / tot if tot else np.nan,
            "seller_roundtrip": back, "sales": sales}


def round_trips(P: np.ndarray, I: np.ndarray):
    """Return the money an investor can get back as sales from its own investee, pair by pair.

    Parameters
    ----------
    P : numpy.ndarray
        Purchase matrix, ``P[i, j]`` the money i pays j for goods or services.
    I : numpy.ndarray
        Investment matrix of the same shape, ``I[i, j]`` the money i invests in j.

    Returns
    -------
    numpy.ndarray
        ``back[a, b] = min(I[a, b], P[b, a])``; its sum over pairs is the round-trip total.
    """
    # Pairwise bound: what a invested in b and b paid back to a in purchases; the smaller of the two is the money that
    # went round. P.T puts P[b, a] in cell (a, b).
    back = np.minimum(I, P.T)
    return back


def core(fc: pd.DataFrame, v: pd.Series, ids: list[str]) -> dict:
    """Compute the core measures of the network on one valuation of its flows.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies, with ``source``, ``target`` and ``kind`` columns.
    v : pandas.Series or numpy.ndarray
        Dollar value of each flow, in the row order of ``fc``; NaN counts as 0.
    ids : list of str
        Company ids; must contain ``LABS`` and ``CONCENTRATION_SELLERS``.

    Returns
    -------
    dict
        ``total_purchases``, ``total_investments``, ``seller_effective_buyers`` (seller id to 1 / HHI
        of its buyers' shares, NaN without sales), ``labs_share_of_purchases``, ``hhi_buyers``,
        ``effective_buyers``, ``hhi_sellers``, ``effective_sellers``, ``roundtrip_dollars``,
        ``roundtrip_share_of_purchases``, ``roundtrip_share_of_investments``, ``investments_with_trade_share`` and
        ``investment_pairs_with_trade_share`` (the share of the investments, by value and by pair, between two companies
        that also trade in either direction, the reading of BIS Bulletin 137), ``fci_all_money``,
        ``fci_purchases_only``, ``leontief_multiplier``, ``leontief_roundtrip_dollars``,
        ``leontief_roundtrip_share`` (see :func:`leontief_money`) and ``lab_coverage`` (lab id to a dict of
        the equity it receives from its suppliers and investors against the purchases it promises them).

    Notes
    -----
    ``coverage_same_firms`` divides the equity received from the lab's suppliers by its purchases from
    its investors; ``coverage_all`` divides all equity received by all purchases. Both are NaN when the
    denominator is zero. Only the flows of :func:`in_system` count: the investments of a fund enter from outside.
    """
    # The flows of the funds (finance layer) are left out, their money counted with the rest of the outside money.
    keep = in_system(fc).to_numpy()
    P, I = matrices(fc[keep], np.asarray(v, dtype=float)[keep], ids)
    idx = {k: n for n, k in enumerate(ids)}
    # Positions of the two labs in the matrices.
    lab = [idx[x] for x in LABS]
    tot_p, tot_i = P.sum(), I.sum()
    # Two readings of circularity: the pairwise bound (each invested dollar comes back whole) and the Leontief tracing
    # (each invested dollar is spent like the rest of the investee's money).
    back = round_trips(P, I)
    leo = leontief_money(P, I)
    # The reading of BIS Bulletin 137 (Frost et al, 2026): an investment is circular when the two companies also trade,
    # in either direction, whatever the amounts; it counts whole. Flows are counted present, priced or not.
    Pn, In = matrices(fc[keep], np.ones(int(keep.sum())), ids)
    trade = (Pn > 0) | (Pn.T > 0)
    buyers = P.sum(axis=1)
    # Herfindahl-Hirschman index (HHI) of the buyers' and of the sellers' shares of all purchases; 1 / HHI is the number
    # of equal companies that would concentrate the market as much.
    sh = buyers / tot_p
    hhi_buy = float((sh ** 2).sum())
    sellers = P.sum(axis=0)
    hhi_sell = float(((sellers / tot_p) ** 2).sum())
    # lab coverage: equity received from the firms they buy from, over what they promise to those firms
    cov = {}
    for x in LABS:
        i = idx[x]
        # Suppliers of the lab (companies it buys from), and the equity they put into it.
        suppliers = P[i, :] > 0
        eq = I[suppliers, i].sum()
        # Coverage ratios: NaN when the lab buys nothing from the companies concerned, rather than a division by zero.
        cov[x] = {"equity_from_suppliers": eq, "purchases_from_investors": P[i, I[:, i] > 0].sum(),
                  "purchases_all": P[i, :].sum(), "equity_all": I[:, i].sum(),
                  "coverage_same_firms": eq / P[i, I[:, i] > 0].sum() if P[i, I[:, i] > 0].sum() else np.nan,
                  "coverage_all": I[:, i].sum() / P[i, :].sum() if P[i, :].sum() else np.nan}
    # customer concentration of a seller: 1 / HHI of its buyers' shares, the number of equal buyers that would
    # concentrate its sales as much (on the purchases of the dataset only)
    conc = {}
    for s in CONCENTRATION_SELLERS:
        col = P[:, idx[s]]
        # NaN for a seller with no priced sales on this valuation.
        conc[s] = float(1 / ((col / col.sum()) ** 2).sum()) if col.sum() > 0 else np.nan
    return {
        "total_purchases": tot_p, "total_investments": tot_i,
        "seller_effective_buyers": conc,
        "labs_share_of_purchases": buyers[lab].sum() / tot_p,
        "hhi_buyers": hhi_buy, "effective_buyers": 1 / hhi_buy,
        "hhi_sellers": hhi_sell, "effective_sellers": 1 / hhi_sell,
        "roundtrip_dollars": back.sum(),
        "roundtrip_share_of_purchases": back.sum() / tot_p,
        "roundtrip_share_of_investments": back.sum() / tot_i if tot_i else np.nan,
        "investments_with_trade_share": I[trade].sum() / tot_i if tot_i else np.nan,
        "investment_pairs_with_trade_share": float(((In > 0) & trade).sum() / (In > 0).sum()) if (In > 0).any() else np.nan,
        # Finn's index on all money (purchases plus investments) and on purchases alone.
        "fci_all_money": finn_cycling_index(P + I),
        "fci_purchases_only": finn_cycling_index(P),
        "leontief_multiplier": leo["multiplier"],
        "leontief_roundtrip_dollars": leo["roundtrip_dollars"],
        "leontief_roundtrip_share": leo["roundtrip_share"],
        "lab_coverage": cov,
    }


def roundtrip_published_only(fcc: pd.DataFrame, ids: list[str]) -> pd.DataFrame:
    """Compute the round-trip share on the published amounts alone, beside the share on every amount.

    A flow whose amount is estimated (``proof`` ``estimated``) or undisclosed counts zero, on both sides of the bound:
    the stakes and the purchases that remain are those a company, a regulator or the press published (``reported``).

    Parameters
    ----------
    fcc : pandas.DataFrame
        The current flows between companies, with the amount columns of ``csai.amounts`` and ``proof``.
    ids : list of str
        Company ids, as for :func:`core`.

    Returns
    -------
    pandas.DataFrame
        One row per horizon (1 and 5 years) and reading (``low``, ``mid``, ``high``): ``horizon_years``, ``reading``,
        ``n_purchases_published`` and ``n_investments_published`` (flows counted), ``purchases_published_bn``,
        ``investments_published_bn``, ``roundtrip_published_bn`` (billions of US dollars),
        ``share_published_network`` (published round trips over published purchases),
        ``share_published_over_all_purchases`` (published round trips over every purchase, estimates included) and
        ``share_all_amounts`` (the share of ``deterministic`` in ``measures.json``).
    """
    pub = (fcc.proof == "reported").to_numpy()
    keep = in_system(fcc).to_numpy() & pub
    rows = []
    for H in (1, 5):
        for which in ("low", "mid", "high"):
            v = value(fcc, which, H)
            every = core(fcc, v, ids)
            # estimated and undisclosed amounts set to NaN, which core counts as zero
            only = core(fcc, v.where(pub), ids)
            rows.append({"horizon_years": H, "reading": which,
                         "n_purchases_published": int((keep & (fcc.kind == "purchase").to_numpy()).sum()),
                         "n_investments_published": int((keep & (fcc.kind == "investment").to_numpy()).sum()),
                         "purchases_published_bn": only["total_purchases"],
                         "investments_published_bn": only["total_investments"],
                         "roundtrip_published_bn": only["roundtrip_dollars"],
                         "share_published_network": only["roundtrip_share_of_purchases"],
                         "share_published_over_all_purchases": only["roundtrip_dollars"] / every["total_purchases"],
                         "share_all_amounts": every["roundtrip_share_of_purchases"]})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- Monte Carlo over the uncertainty of each amount
class Sampler:
    """Random valuations of every flow.

    Reported exact amounts and floors are fixed; ceilings and ranges are uniform between their firm part and
    their face value; every estimate gets a log-normal factor with 90 % of its mass within a factor of two
    (sigma = ln 2 / 1.645). Undisclosed flows are 0, or, when ``impute``, a draw from the disclosed amounts of
    flows of the same kind between the same two layers (at least three of them; else of the same kind): the
    stress test of the undisclosed mass.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies, with the amount columns of ``csai.amounts`` (``stock_*``, ``yearly_*``,
        ``disclosed``, ``proof``, ``bound``) and ``kind``, ``source_layer``, ``target_layer``.
    H : float
        Number of years a yearly flow counts for.

    Attributes
    ----------
    lo, mid, hi : numpy.ndarray
        Low, mid and high value of each flow at horizon ``H``, billions of US dollars.
    disc : numpy.ndarray of bool
        True for disclosed flows.
    est : numpy.ndarray of bool
        True for estimated flows, which get the log-normal factor.
    unif : numpy.ndarray of bool
        True for flows drawn uniformly between ``lo`` and ``hi`` (ceiling, range, mixed or partial bound,
        with ``hi > lo``).
    sig : float
        Sigma of the log-normal factor, ln 2 / 1.645.
    pools : list of tuple of numpy.ndarray
        For each group of undisclosed flows, (their positions in ``fc``, the positions of their donors).
    """

    def __init__(self, fc: pd.DataFrame, H: float):
        """Precompute the bounds, the flags and the donor pools of every flow (see the class docstring).

        Parameters
        ----------
        fc : pandas.DataFrame
            Flows between companies, with the amount columns of ``csai.amounts`` (``stock_*``, ``yearly_*``,
            ``disclosed``, ``proof``, ``bound``) and ``kind``, ``source_layer``, ``target_layer``.
        H : float
            Number of years a yearly flow counts for.
        """
        # Low, high and mid value of each flow at horizon H, billions of US dollars (NaN for undisclosed flows).
        self.lo = (fc.stock_low + H * fc.yearly_low).to_numpy(float)
        self.hi = (fc.stock_high + H * fc.yearly_high).to_numpy(float)
        self.mid = (fc.stock_mid + H * fc.yearly_mid).to_numpy(float)
        self.disc = fc.disclosed.to_numpy(bool)
        self.est = (fc.proof == "estimated").to_numpy()
        # Flows with a real interval between their firm part and their face value are drawn uniformly in it; the others
        # keep their mid value.
        self.unif = fc.bound.isin(["ceiling", "range", "mixed", "partial"]).to_numpy() & (self.hi > self.lo)
        # Sigma of the log-normal factor of the estimates: 1.645 is the 95th percentile of the standard normal, so 90 %
        # of the draws fall within a factor of two of the estimate.
        self.sig = np.log(2) / 1.645
        self.pools = []  # (indices of undisclosed flows, indices of their donor pool)
        # Donor pools: for each (kind, source layer, target layer) group of undisclosed flows, the disclosed flows of
        # the same group; when fewer than three exist, every disclosed flow of the same kind.
        dis = fc[fc.disclosed]
        for key, g in fc[~fc.disclosed].groupby(["kind", "source_layer", "target_layer"]):
            donors = dis[(dis.kind == key[0]) & (dis.source_layer == key[1]) & (dis.target_layer == key[2])]
            if len(donors) < 3:
                donors = dis[dis.kind == key[0]]
            self.pools.append((fc.index.get_indexer(g.index), fc.index.get_indexer(donors.index)))

    def draw(self, rng: np.random.Generator, impute: bool) -> np.ndarray:
        """Draw one valuation of every flow.

        Parameters
        ----------
        rng : numpy.random.Generator
            The random generator, advanced by the call.
        impute : bool
            When True, give each undisclosed flow the drawn value of a random donor of its pool;
            when False, leave it NaN (counted as 0 downstream).

        Returns
        -------
        numpy.ndarray
            One value per flow, billions of US dollars, in the row order of the flows.
        """
        # Step 1: uniform draw between low and high for the intervals (NaN bounds set to 0 to keep the draw defined;
        # undisclosed flows are masked below), mid value for the others.
        x = np.where(self.unif, rng.uniform(np.nan_to_num(self.lo), np.nan_to_num(self.hi)), self.mid)
        # Step 2: an estimated flow is multiplied by a log-normal factor of median 1.
        x = np.where(self.est, x * rng.lognormal(0.0, self.sig, len(x)), x)
        # Step 3: undisclosed flows are NaN (counted as 0 downstream)...
        x = np.where(self.disc, x, np.nan)
        # ...unless impute: then each takes the drawn value of a random donor of its pool, drawn with replacement. The
        # donors are read from x, the draw before imputation, so an imputed value never feeds another.
        if impute:
            y = x.copy()
            for und, don in self.pools:
                y[und] = x[rng.choice(don, len(und))]
            x = y
        return x


def monte_carlo(fc, ids, H: float, impute: bool, n: int = N_DRAWS) -> pd.DataFrame:
    """Recompute the core measures on ``n`` random valuations of the flows.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies, as read by :class:`Sampler`.
    ids : list of str
        Company ids, passed to :func:`core`.
    H : float
        Number of years a yearly flow counts for.
    impute : bool
        Whether undisclosed flows get a value drawn from their donors (see :class:`Sampler`).
    n : int, default N_DRAWS
        Number of draws.

    Returns
    -------
    pandas.DataFrame
        One row per draw: the labs' share of purchases, the round-trip shares, Finn's index, Leontief's
        round-trip share and multiplier, the effective
        number of buyers, each lab's coverage and the effective buyers of each seller of
        ``CONCENTRATION_SELLERS``.

    Notes
    -----
    The seed is ``RNG_SEED + 10 * int(H) + int(impute)``: each assumption has its own reproducible stream.
    """
    # One seed per setting (H = 1 or 5, imputed or not), so each setting is reproducible on its own and the four
    # settings draw different numbers.
    rng = np.random.default_rng(RNG_SEED + int(H) * 10 + int(impute))
    sampler = Sampler(fc, H)
    rows = []
    # Each draw values every flow once and recomputes the core measures on that valuation; only the measures summarized
    # in the results are kept.
    for _ in range(n):
        v = sampler.draw(rng, impute)
        c = core(fc, v, ids)
        rows.append({
            "labs_share_of_purchases": c["labs_share_of_purchases"],
            "roundtrip_share_of_purchases": c["roundtrip_share_of_purchases"],
            "roundtrip_share_of_investments": c["roundtrip_share_of_investments"],
            "investments_with_trade_share": c["investments_with_trade_share"],
            "fci_all_money": c["fci_all_money"],
            "leontief_roundtrip_share": c["leontief_roundtrip_share"],
            "leontief_multiplier": c["leontief_multiplier"],
            "effective_buyers": c["effective_buyers"],
            "openai_coverage_all": c["lab_coverage"]["openai"]["coverage_all"],
            "anthropic_coverage_all": c["lab_coverage"]["anthropic"]["coverage_all"],
            "openai_coverage_same_firms": c["lab_coverage"]["openai"]["coverage_same_firms"],
            "anthropic_coverage_same_firms": c["lab_coverage"]["anthropic"]["coverage_same_firms"],
            **{f"effective_buyers_{s}": x for s, x in c["seller_effective_buyers"].items()},
        })
    return pd.DataFrame(rows)


def summarize(mc: pd.DataFrame) -> dict:
    """Summarize each column of the Monte Carlo draws by its 5th percentile, median and 95th percentile.

    Parameters
    ----------
    mc : pandas.DataFrame
        The draws, as returned by :func:`monte_carlo`.

    Returns
    -------
    dict
        Column name to ``{"p05": ..., "median": ..., "p95": ...}``, each rounded by :func:`num`.
    """
    # Fifth percentile, median and 95th percentile: the 90 % band of each measure over the draws.
    return {k: {"p05": num(mc[k].quantile(0.05)), "median": num(mc[k].median()), "p95": num(mc[k].quantile(0.95))}
            for k in mc.columns}


# --------------------------------------------------------------------------- the descriptive tables
def node_inventory(nodes: pd.DataFrame, fc: pd.DataFrame, as_of: str = STUDY_DATE) -> pd.DataFrame:
    """Tabulate, for each company of ``nodes.csv``, how many flows between companies name it and how old its value is.

    Parameters
    ----------
    nodes : pandas.DataFrame
        The companies, with ``id``, ``label``, ``layer``, ``region``, ``country``, ``value_measure``,
        ``value_bn_usd`` and ``value_date``.
    fc : pandas.DataFrame
        Flows between companies, with ``source``, ``target`` and ``current``.
    as_of : str, default STUDY_DATE
        The date the age of each value is measured at, ``YYYY-MM-DD``.

    Returns
    -------
    pandas.DataFrame
        One row per company, in the order of ``nodes``: ``id``, ``label``, ``layer``, ``region``, ``country``,
        ``value_measure``, ``value_bn_usd``, ``value_date``, ``value_stale`` (True when ``value_date`` is more
        than ``STALE_YEARS`` years before ``as_of``; False when the value has no date), ``n_flows`` (flows of
        ``fc``, any status, in which the company pays or is paid) and ``n_flows_current`` (the current ones).

    Notes
    -----
    A flow from a company to itself counts once for that company. A company with ``n_flows`` at 0 passed the
    census threshold, yet no sourced flow links it to another company of the dataset: its money, if any, goes
    through ``flows_states.csv`` or the debt layer.
    """
    # Each flow counted once per company it names: the source, plus the target when it differs from the source.
    named = pd.concat([fc[["source", "current"]].rename(columns={"source": "id"}),
                       fc.loc[fc.source != fc.target, ["target", "current"]].rename(columns={"target": "id"})])
    n_all = named.groupby("id").size()
    n_cur = named[named.current.astype(bool)].groupby("id").size()
    t = nodes[["id", "label", "layer", "region", "country", "value_measure", "value_bn_usd", "value_date"]].copy()
    t["n_flows"] = t.id.map(n_all).fillna(0).astype(int)
    t["n_flows_current"] = t.id.map(n_cur).fillna(0).astype(int)
    # Stale: the value is dated before as_of minus STALE_YEARS years; a missing or unreadable date gives NaT, which
    # compares False.
    limit = pd.Timestamp(as_of) - pd.DateOffset(years=STALE_YEARS)
    t["value_stale"] = pd.to_datetime(t.value_date, errors="coerce") < limit
    return t[["id", "label", "layer", "region", "country", "value_measure", "value_bn_usd", "value_date",
              "value_stale", "n_flows", "n_flows_current"]]


def layer_matrix(fc: pd.DataFrame, v: pd.Series, layers: list[str], kind: str) -> pd.DataFrame:
    """Sum the flows of one kind from each layer to each layer.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows with ``kind``, ``source_layer`` and ``target_layer`` columns.
    v : pandas.Series
        Dollar value of each flow, aligned on ``fc``; undisclosed (NaN) flows are left out.
    layers : list of str
        The layers, in the order of the rows and columns.
    kind : {"purchase", "investment"}
        The kind of flow summed.

    Returns
    -------
    pandas.DataFrame
        Source layer in rows, target layer in columns, billions of US dollars, 0 where no flow.
    """
    # Undisclosed flows (NaN) are left out; a missing layer pair stays 0 after the reindex.
    d = fc.assign(v=v)[(fc.kind == kind) & v.notna()]
    m = d.pivot_table(index="source_layer", columns="target_layer", values="v", aggfunc="sum", fill_value=0.0)
    return m.reindex(index=layers, columns=layers, fill_value=0.0)


def exposure_table(fc: pd.DataFrame, nodes: pd.DataFrame, cur: pd.Series, H: float) -> pd.DataFrame:
    """Tabulate, for each seller, what the two labs promise it, what everyone promises it, and both over its value.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies.
    nodes : pandas.DataFrame
        The companies, with ``id``, ``label``, ``layer``, ``region``, ``value_bn_usd`` and ``value_measure``.
    cur : pandas.Series of bool
        True for current flows, aligned on ``fc``.
    H : float
        Number of years a yearly flow counts for.

    Returns
    -------
    pandas.DataFrame
        One row per seller of a current purchase, sorted by ``labs_over_value_mid`` (largest first): the
        inflows from all buyers and from the labs (mid and low), the number of flows and of undisclosed
        flows, the seller's label, layer, region and value, and the ratios to that value.
    """
    # Current purchases only, valued at the mid and low readings, billions of US dollars.
    d = fc[cur & (fc.kind == "purchase")].copy()
    d["v_mid"] = value(d, "mid", H)
    d["v_low"] = value(d, "low", H)
    d["from_labs"] = d.source.isin(LABS)
    g = d.groupby("target")
    t = pd.DataFrame({
        # min_count=1: a seller whose purchases are all undisclosed gets NaN, not 0. A seller that sells nothing to the
        # labs gets 0 from the fillna below.
        "inflow_all_mid": g.v_mid.sum(min_count=1),
        "inflow_all_low": g.v_low.sum(min_count=1),
        "inflow_labs_mid": d[d.from_labs].groupby("target").v_mid.sum(min_count=1),
        "inflow_labs_low": d[d.from_labs].groupby("target").v_low.sum(min_count=1),
        "n_flows": g.size(),
        "n_undisclosed": g.disclosed.apply(lambda s: int((~s).sum())),
    }).fillna({"inflow_labs_mid": 0.0, "inflow_labs_low": 0.0})
    # Company attributes, and each inflow divided by the company's own value (value_bn_usd, billions of US dollars;
    # value_measure says which value: market cap, valuation, last round, or none, which leaves the ratios NaN).
    nd = nodes.set_index("id")
    t["label"] = nd.label.reindex(t.index)
    t["layer"] = nd.layer.reindex(t.index)
    t["region"] = nd.region.reindex(t.index)
    t["value_bn_usd"] = nd.value_bn_usd.reindex(t.index)
    t["value_measure"] = nd.value_measure.reindex(t.index)
    t["labs_over_value_mid"] = t.inflow_labs_mid / t.value_bn_usd
    t["labs_over_value_low"] = t.inflow_labs_low / t.value_bn_usd
    t["all_over_value_mid"] = t.inflow_all_mid / t.value_bn_usd
    t["labs_share_of_inflow"] = t.inflow_labs_mid / t.inflow_all_mid
    return t.sort_values("labs_over_value_mid", ascending=False, kind="stable")


def lab_chain_table(fcc: pd.DataFrame, ex: pd.DataFrame, H: float) -> pd.DataFrame:
    """Tabulate what each lab promises each seller it buys from, against that seller's inflow and value.

    For each lab and each seller it buys from: what the lab promises, its share of everything promised to that
    seller, and the promise over the seller's own value (the chain a lab that stopped paying would pull).

    Parameters
    ----------
    fcc : pandas.DataFrame
        Current flows between companies, with the amount columns of ``csai.amounts`` and ``flow_id``,
        ``kind``, ``source`` and ``target``.
    ex : pandas.DataFrame
        Exposure table of the sellers, indexed by company id, as returned by ``exposure_table``
        (``inflow_all_mid``, ``value_bn_usd`` and ``layer`` are read).
    H : float
        Number of years a yearly flow counts for.

    Returns
    -------
    pandas.DataFrame
        One row per (lab, seller) pair of purchases by a lab in ``LABS``, sorted by ``lab`` then by
        ``promised_mid`` (largest first), with the columns ``lab``, ``seller``, ``promised_mid`` and
        ``promised_low`` (billions of US dollars), ``n_flows``, ``seller_inflow_all_mid``, ``value_bn_usd``,
        ``layer``, ``share_of_seller_inflow`` and ``promised_over_value``.
    """
    # Current purchases by the two labs, summed per (lab, seller) pair.
    d = fcc[(fcc.kind == "purchase") & fcc.source.isin(LABS)].copy()
    d["v_mid"], d["v_low"] = value(d, "mid", H), value(d, "low", H)
    t = d.groupby(["source", "target"]).agg(promised_mid=("v_mid", "sum"), promised_low=("v_low", "sum"),
                                            n_flows=("flow_id", "size")).reset_index()
    t = t.rename(columns={"source": "lab", "target": "seller"})
    # Seller attributes read from the exposure table, aligned on the seller of each row.
    t["seller_inflow_all_mid"] = ex.inflow_all_mid.reindex(t.seller).to_numpy()
    t["value_bn_usd"] = ex.value_bn_usd.reindex(t.seller).to_numpy()
    t["layer"] = ex.layer.reindex(t.seller).to_numpy()
    t["share_of_seller_inflow"] = t.promised_mid / t.seller_inflow_all_mid
    t["promised_over_value"] = t.promised_mid / t.value_bn_usd
    return t.sort_values(["lab", "promised_mid"], ascending=[True, False], kind="stable")


def concentration_table(fc: pd.DataFrame, v: pd.Series) -> pd.DataFrame:
    """Tabulate the customer concentration of each seller.

    For each seller: its buyers in the dataset, the HHI of their shares of its sales, the number of equal buyers
    that would concentrate them as much (1 / HHI), and its largest buyer with that buyer's share.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies.
    v : pandas.Series
        Dollar value of each flow, aligned on ``fc``; undisclosed (NaN) flows are left out of the shares.

    Returns
    -------
    pandas.DataFrame
        One row per seller with priced sales, sorted by ``sales_bn`` (largest first), with the columns
        ``buyers``, ``sales_bn``, ``hhi``, ``effective_buyers``, ``top_buyer`` and ``top_share``.

    Notes
    -----
    ``buyers`` counts every distinct buyer of a purchase flow in ``fc``, disclosed or not.
    """
    # Priced purchases only; for each seller, its buyers' shares of its sales and their HHI.
    d = fc.assign(v=v)[(fc.kind == "purchase") & v.notna()]
    rows = {}
    for s, g in d.groupby("target"):
        k = g.groupby("source").v.sum()
        # A seller whose priced sales sum to zero has no shares to concentrate.
        if k.sum() <= 0:
            continue
        sh = k / k.sum()
        rows[s] = {"buyers": fc[(fc.kind == "purchase") & (fc.target == s)].source.nunique(), "sales_bn": k.sum(),
                   "hhi": (sh ** 2).sum(), "effective_buyers": 1 / (sh ** 2).sum(), "top_buyer": sh.idxmax(),
                   "top_share": sh.max()}
    # The transpose leaves every column of dtype object, which to_csv writes without its float_format.
    return pd.DataFrame(rows).T.infer_objects().sort_values("sales_bn", ascending=False, kind="stable")


def region_matrix(fc: pd.DataFrame, v: pd.Series) -> pd.DataFrame:
    """Sum every priced flow, of both kinds, from each region to each region.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows with ``source_region`` and ``target_region`` columns.
    v : pandas.Series
        Dollar value of each flow, aligned on ``fc``; undisclosed (NaN) flows are left out.

    Returns
    -------
    pandas.DataFrame
        Source region in rows, target region in columns, billions of US dollars, 0 where no flow.
    """
    # Both kinds of flow, priced ones only, summed from region to region.
    d = fc.assign(v=v)[v.notna()]
    return d.pivot_table(index="source_region", columns="target_region", values="v", aggfunc="sum", fill_value=0.0)


def network_stats(fc: pd.DataFrame, cur: pd.Series) -> dict:
    """Describe the directed graph of the current flows, whatever their amount.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows with ``source`` and ``target`` columns.
    cur : pandas.Series of bool
        True for current flows, aligned on ``fc``.

    Returns
    -------
    dict
        ``nodes``, ``edges_distinct_pairs``, ``density``, ``reciprocity``, ``largest_scc_size``,
        ``largest_scc`` (sorted ids of the largest strongly connected component), ``components_undirected``,
        ``top_degree`` and ``top_betweenness`` (the eight highest, id to value).

    Notes
    -----
    One edge per ordered pair of companies: several flows between the same pair, of either kind, make one edge.
    """
    d = fc[cur]
    # Directed graph of the current flows, amounts ignored: one edge per (payer, payee) pair, whatever the number of
    # flows between them.
    G = nx.DiGraph()
    G.add_edges_from(zip(d.source, d.target))
    # Largest strongly connected component: the companies between which money goes round by some path.
    scc = max(nx.strongly_connected_components(G), key=len)
    und = G.to_undirected()
    deg = pd.Series(dict(G.degree())).sort_values(ascending=False, kind="stable")
    btw = pd.Series(nx.betweenness_centrality(G)).sort_values(ascending=False, kind="stable")
    return {
        "nodes": G.number_of_nodes(), "edges_distinct_pairs": G.number_of_edges(),
        "density": nx.density(G), "reciprocity": nx.reciprocity(G),
        "largest_scc_size": len(scc), "largest_scc": sorted(scc),
        "components_undirected": nx.number_connected_components(und),
        "top_degree": {k: int(v) for k, v in deg.head(8).items()},
        "top_betweenness": {k: round(float(v), 3) for k, v in btw.head(8).items()},
    }


def undisclosed_breakeven(fc: pd.DataFrame, cur: pd.Series, H: float) -> dict:
    """Find how large the undisclosed purchases would have to be for the labs to fall below half.

    How large would each undisclosed current purchase by a non-lab buyer have to be, on average, for the two
    labs to fall below half of all purchase money? Compared with the median disclosed purchase by a non-lab.

    Parameters
    ----------
    fc : pandas.DataFrame
        Flows between companies.
    cur : pandas.Series of bool
        True for current flows, aligned on ``fc``.
    H : float
        Number of years a yearly flow counts for.

    Returns
    -------
    dict
        ``H``, ``labs_bn``, ``others_bn``, ``undisclosed_nonlab_purchases``, ``mean_needed_per_undisclosed_bn``
        (NaN when there is no undisclosed non-lab purchase, 0 when the labs are already at half or below),
        ``median_disclosed_nonlab_bn`` and ``p90_disclosed_nonlab_bn``.
    """
    d = fc[cur & (fc.kind == "purchase")]
    v = value(d, "mid", H)
    # Undisclosed purchases count as 0 in both sums. The break-even is the mean amount each undisclosed non-lab purchase
    # would need for the other buyers to match the labs, so that the labs fall to half of the purchases; 0 when they are
    # there already.
    labs = v[d.source.isin(LABS)].sum()
    other = v[~d.source.isin(LABS)].sum()
    n_und = int(((~d.disclosed) & ~d.source.isin(LABS)).sum())
    need = max(0.0, labs - other) / n_und if n_und else np.nan
    # Typical size of a disclosed non-lab purchase, to compare with the amount needed.
    med = float(v[d.disclosed & ~d.source.isin(LABS)].median())
    p90 = float(v[d.disclosed & ~d.source.isin(LABS)].quantile(0.9))
    return {"H": H, "labs_bn": labs, "others_bn": other, "undisclosed_nonlab_purchases": n_und,
            "mean_needed_per_undisclosed_bn": need, "median_disclosed_nonlab_bn": med, "p90_disclosed_nonlab_bn": p90}


# a state flow that is a tranche of another one: Japan's 33.3 for SB Energy's gas plants (S061) is part of its
# $550 bn pledge to the United States (S057). Each keeps its own row and cell; a total by country counts it once.
TRANCHE_OF = {"S061": "S057"}


def net_of_tranches(s: pd.DataFrame, col: str) -> pd.DataFrame:
    """Return ``s`` with each pledge in ``col`` reduced by the tranches the dataset also records on their own row.

    Parameters
    ----------
    s : pandas.DataFrame
        State flows with a ``flow_id`` column.
    col : str
        The value column to net, for example ``v_mid``.

    Returns
    -------
    pandas.DataFrame
        A copy of ``s``; a pledge of ``TRANCHE_OF`` is reduced only when both it and its tranche are in ``s``.
    """
    # Subtract each tranche from its whole, when both rows are present, so that a total by country counts the money
    # once; the copy leaves the caller's table untouched.
    s = s.copy()
    ids = s.flow_id.tolist()
    for part, whole in TRANCHE_OF.items():
        if part in ids and whole in ids:
            s.loc[s.flow_id == whole, col] -= float(s.loc[s.flow_id == part, col].fillna(0).sum())
    return s


def state_fund_investments(fs: pd.DataFrame, nodes: pd.DataFrame) -> dict:
    """Sum the current investments of the funds held by a state, written under their vehicle in ``flows_states.csv``.

    A fund held by a state (Temasek, GIC, QIA, MGX, the Chinese Big Fund…) keeps its money in ``flows_states.csv``, its
    node id being its vehicle id, and never a second time in ``flows_companies.csv`` (decision 90 of the census). These
    rows stay in the public-money measures as before; this function only adds them to the ``finance`` block.

    Parameters
    ----------
    fs : pandas.DataFrame
        Flows between states and companies (``flows_states.csv``).
    nodes : pandas.DataFrame
        The companies, with ``id`` and ``layer``.

    Returns
    -------
    dict
        ``state_fund_investments_current`` (count of current investments from a state to a company whose vehicle is a
        node of the finance layer), ``state_fund_investments_disclosed`` (how many of them are disclosed) and
        ``state_fund_bn_mid_H1`` (their mid value at H = 1, billions of US dollars).
    """
    funds = set(nodes.loc[nodes.layer == FINANCE, "id"])
    r = fs[(fs.kind == "investment") & fs.current & (fs.direction == "pays_vers_entreprise") & fs.vehicle.isin(funds)]
    return {"state_fund_investments_current": len(r), "state_fund_investments_disclosed": int(r.disclosed.sum()),
            "state_fund_bn_mid_H1": float(value(r, "mid", 1).sum())}


def states(fs: pd.DataFrame, nodes: pd.DataFrame, exposed: list[str]) -> dict:
    """Tabulate the current public money: by type, by type and layer, by country, and to the exposed firms.

    Parameters
    ----------
    fs : pandas.DataFrame
        Flows between states and companies (``flows_states.csv``).
    nodes : pandas.DataFrame
        The companies, with ``id`` and ``layer``.
    exposed : list of str
        Ids of the companies whose public money is listed apart.

    Returns
    -------
    dict
        ``by_type`` (count, disclosed count, mid and low billions per money type), ``by_type_layer`` (mid
        billions per money type and target layer), ``count_type_layer`` (flow counts, same shape),
        ``by_country`` (count and mid billions per country, tranches counted once, largest first) and
        ``to_exposed`` (the current flows to ``exposed``), all pandas.DataFrame.

    Notes
    -----
    Values are at H = 1. Money to a company outside ``nodes``, to ``campus``, ``etats_unis`` or ``investai`` goes to the
    ``public`` layer. Rows where a company pays a state (``direction`` = ``entreprise_vers_pays``) are left out.
    """
    # Only money a state pays out counts as public money: the rows where a company pays a state
    # (direction entreprise_vers_pays, such as SMIC buying back a state stake) leave the measure.
    s = fs[fs.direction != "entreprise_vers_pays"].copy()
    # State flows at H = 1, billions of US dollars.
    s["v_mid"] = value(s, "mid", 1.0)
    s["v_low"] = value(s, "low", 1.0)
    lay = nodes.set_index("id").layer
    # Layer of the receiving company; a recipient that is not a company (the United States government, etats_unis,
    # the Paris AI campus, campus, or the projects InvestAI will choose, investai) counts as public.
    s["target_layer"] = s.company.map(lay).fillna("public")
    s.loc[s.company.isin(["campus", "etats_unis", "investai"]), "target_layer"] = "public"
    cur = s[s.current]
    by_type = cur.groupby("money_type").agg(n=("flow_id", "size"), disclosed=("disclosed", "sum"),
                                            bn_mid=("v_mid", "sum"), bn_low=("v_low", "sum"))
    by_type_layer = cur.pivot_table(index="money_type", columns="target_layer", values="v_mid",
                                    aggfunc="sum", fill_value=0.0)
    cnt_type_layer = cur.pivot_table(index="money_type", columns="target_layer", values="flow_id",
                                     aggfunc="count", fill_value=0)
    # Totals by country count a tranche once (see TRANCHE_OF).
    by_country = net_of_tranches(cur, "v_mid").groupby("country_en").agg(n=("flow_id", "size"), bn_mid=("v_mid", "sum")).sort_values(
        "bn_mid", ascending=False, kind="stable")
    to_exposed = cur[cur.company.isin(exposed)]
    return {"by_type": by_type, "by_type_layer": by_type_layer, "count_type_layer": cnt_type_layer,
            "by_country": by_country, "to_exposed": to_exposed}


# --------------------------------------------------------------------------- main
def main() -> None:
    """Compute every measure and write ``results/measures.json`` and ``results/tables/*.csv``.

    Notes
    -----
    ``results/tables/inventory_nodes.csv`` (:func:`node_inventory`) gives one row per company of ``nodes.csv``
    with its number of flows and whether its value is stale. Also prints the headline sections of
    ``measures.json`` (inventory, investment links, break-even, labs' balance), the Monte Carlo summaries and the
    deterministic measures.
    """
    osh.make_directory(TAB)
    nodes, fc, fs, anchors = load()
    # Every company that appears in a flow, sorted so that the matrices have a stable order; the measures run on the
    # current flows only (status active, reduced or announced).
    ids = sorted(set(fc.source) | set(fc.target))
    cur = fc.current
    fcc = fc[cur].reset_index(drop=True)
    out: dict = {"conventions": {"labs": LABS, "current_status": ["active", "reduced", "announced"],
                                 "n_draws": N_DRAWS, "seed": RNG_SEED}}

    # inventory
    inv = fc.assign(v=value(fc, "mid", 1)).groupby(["kind", "status"]).agg(
        n=("flow_id", "size"), disclosed=("disclosed", "sum"), bn_mid_H1=("v", "sum"))
    inv.to_csv(TAB / "inventory_companies.csv", float_format="%.12g")
    # One row per company of nodes.csv: its number of flows between companies and whether its value is stale.
    node_inventory(nodes, fc).to_csv(TAB / "inventory_nodes.csv", index=False, float_format="%.12g")
    out["inventory"] = {
        "flows": len(fc), "current": int(cur.sum()), "companies": len(ids),
        "current_disclosed": int((cur & fc.disclosed).sum()),
        "proof_counts_current": fcc.proof.value_counts().to_dict(),
        "cross_border_current": int(fcc.cross_border.sum()),
    }

    # nature, periodicity and horizon of every amount (csai.nature), written once for the figures and the book
    nat = nature.table(fc)
    # Twelve significant digits, so that the last bit of a midpoint does not change the file between macOS and Linux
    nat.to_csv(TAB / "flows_nature.csv", index=False, float_format="%.12g")

    # deterministic measures at three valuations and two horizons
    det = {}
    # Deterministic measures at the low, mid and high readings, for H = 1 and H = 5; nested dictionaries (lab coverage,
    # seller concentration) are rounded level by level.
    for H in (1, 5):
        for which in ("low", "mid", "high"):
            v = value(fcc, which, H)
            c = core(fcc, v, ids)
            det[f"H{H}_{which}"] = {k: (num(x) if not isinstance(x, dict) else
                                        {l: ({kk: num(vv) for kk, vv in d.items()} if isinstance(d, dict)
                                             else num(d)) for l, d in x.items()})
                                    for k, x in c.items()}
    out["deterministic"] = det
    # Proof mix: the shares of each total that rest on reported versus estimated amounts (mid reading, H = 1).
    v1 = value(fcc, "mid", 1)
    out["proof_mix_current_purchases_H1"] = proof_mix(fcc[fcc.kind == "purchase"], v1[fcc.kind == "purchase"])
    out["proof_mix_current_investments"] = proof_mix(fcc[fcc.kind == "investment"], v1[fcc.kind == "investment"])
    labp = fcc[(fcc.kind == "purchase") & fcc.source.isin(LABS)]
    out["proof_mix_lab_purchases"] = proof_mix(labp, value(labp, "mid", 1))

    # round-trip pairs, listed (mid, H = 1)
    P, I = matrices(fcc, v1, ids)
    back = round_trips(P, I)
    # One row per (investor, investee) pair whose money came back as purchases; np.nonzero lists the nonzero cells of
    # the bound.
    pairs = [{"investor": ids[a], "investee": ids[b], "investment_bn": I[a, b], "purchases_back_bn": P[b, a],
              "roundtrip_bn": back[a, b]} for a, b in zip(*np.nonzero(back))]
    rt = pd.DataFrame(pairs).sort_values("roundtrip_bn", ascending=False, kind="stable")
    rt.to_csv(TAB / "roundtrip_pairs.csv", index=False, float_format="%.12g")
    # the same share on the published amounts alone (stakes and purchases marked reported), estimates counting zero
    roundtrip_published_only(fcc, ids).to_csv(TAB / "roundtrip_published_only.csv", index=False, float_format="%.12g")
    # Leontief: each seller's sales paid, by any path, with the money it invested itself (mid, H = 1)
    leo = leontief_money(P, I)
    lt = pd.DataFrame({"seller": ids, "sales_bn": leo["sales"], "own_money_back_bn": leo["seller_roundtrip"]})
    # Sellers without sales are dropped; share is the part of each seller's sales paid with its own invested money.
    lt = lt[lt.sales_bn > 0].assign(share=lambda d: d.own_money_back_bn / d.sales_bn)
    lt.sort_values("own_money_back_bn", ascending=False, kind="stable").round(6).to_csv(
        TAB / "leontief_sellers_H1.csv", index=False, float_format="%.12g")
    # count-based circularity (comparable with the BIS ratio): investments whose investee also trades with investor;
    # the investments of the funds (finance layer) are given apart, since a fund sells nothing to its investee
    inv_e = fcc[(fcc.kind == "investment") & in_system(fcc)]
    # BIS here is the Bank for International Settlements, whose ratio counts deals; a pair is linked when a purchase
    # runs between the two companies in either direction.
    trade_pairs = set(zip(fcc[fcc.kind == "purchase"].source, fcc[fcc.kind == "purchase"].target))
    linked = inv_e.apply(lambda r: (r.target, r.source) in trade_pairs or (r.source, r.target) in trade_pairs, axis=1)
    vi = value(inv_e, "mid", 1)
    out["investment_links"] = {"investments_current": len(inv_e), "linked_by_trade": int(linked.sum()),
                               "linked_share_count": num(linked.mean()),
                               "linked_share_dollars": num(vi[linked].sum() / vi.sum())}
    # the funds and asset managers (decision 82): their current investments in the companies of the four layers
    inv_f = fcc[(fcc.kind == "investment") & (fcc.source_layer == FINANCE)]
    out["finance"] = {"nodes": int((nodes.layer == FINANCE).sum()), "investments_current": len(inv_f),
                      "investments_disclosed": int(inv_f.disclosed.sum()),
                      "bn_mid_H1": num(value(inv_f, "mid", 1).sum())}
    # the funds held by a state keep their rows in flows_states.csv under their vehicle (decision 90): added here only
    sf = state_fund_investments(fs, nodes)
    out["finance"].update({k: num(v) if isinstance(v, float) else v for k, v in sf.items()})
    out["finance"]["bn_mid_H1_all"] = num(value(inv_f, "mid", 1).sum() + sf["state_fund_bn_mid_H1"])

    # Monte Carlo
    mcs = {}
    for H in (1, 5):
        for imp in (False, True):
            # Four settings: H = 1 or 5, undisclosed flows at 0 (zero) or imputed from donors (impute). Every draw goes
            # to a CSV; the JSON keeps the 5th, 50th and 95th percentiles.
            mc = monte_carlo(fcc, ids, H, imp)
            key = f"H{H}_{'impute' if imp else 'zero'}"
            # Twelve significant digits: the draws go through exp and log, whose last bit differs between the libm
            # of macOS and of Linux, so the full precision would change the file from one machine to the next.
            mc.to_csv(TAB / f"montecarlo_{key}.csv", index=False, float_format="%.12g")
            mcs[key] = summarize(mc)
    out["montecarlo"] = mcs

    # layer matrices, regions
    for kind in ("purchase", "investment"):
        layer_matrix(fcc, v1, LAYERS, kind).to_csv(TAB / f"layers_{kind}_H1_mid.csv", float_format="%.12g")
        layer_matrix(fcc, value(fcc, "mid", 5), LAYERS, kind).to_csv(TAB / f"layers_{kind}_H5_mid.csv", float_format="%.12g")
    region_matrix(fcc, v1).to_csv(TAB / "regions_all_H1_mid.csv", float_format="%.12g")
    # The graph statistics take every flow and the current mask: network_stats keeps the current ones itself.
    out["network"] = network_stats(fc, cur)

    # exposure
    # Exposure, concentration and lab chains at H = 1; the JSON keeps the 15 most exposed sellers.
    ex = exposure_table(fc, nodes, cur, 1.0)
    ex.to_csv(TAB / "exposure_sellers_H1.csv", float_format="%.12g")
    concentration_table(fcc, v1).to_csv(TAB / "seller_concentration.csv", float_format="%.12g")
    lab_chain_table(fcc, ex, 1.0).to_csv(TAB / "lab_chain_H1.csv", index=False, float_format="%.12g")
    out["exposure_top"] = {i: {k: num(r[k]) for k in ("inflow_labs_mid", "inflow_labs_low", "value_bn_usd",
                                                      "labs_over_value_mid", "labs_over_value_low",
                                                      "labs_share_of_inflow", "all_over_value_mid")}
                           for i, r in ex.head(15).iterrows()}
    # Break-even of the undisclosed purchases, at H = 1 and H = 5.
    out["breakeven"] = {f"H{H}": {k: num(v) for k, v in undisclosed_breakeven(fc, cur, H).items()} for H in (1, 5)}

    # buyers table
    # Buyers: what each one promises at H = 1 and H = 5, how many purchases, how many undisclosed, and its share of all
    # purchases.
    d = fcc[fcc.kind == "purchase"].assign(v1=value(fcc[fcc.kind == "purchase"], "mid", 1),
                                           v5=value(fcc[fcc.kind == "purchase"], "mid", 5))
    buyers = d.groupby("source").agg(bn_H1=("v1", "sum"), bn_H5=("v5", "sum"), n=("flow_id", "size"),
                                     undisclosed=("disclosed", lambda s: int((~s).sum())))
    buyers["share_H1"] = buyers.bn_H1 / buyers.bn_H1.sum()
    buyers["share_H5"] = buyers.bn_H5 / buyers.bn_H5.sum()
    buyers.sort_values("bn_H1", ascending=False, kind="stable").to_csv(TAB / "buyers.csv", float_format="%.12g")

    # external anchors: the two labs' own declared totals against what the dataset sees
    a = anchors.set_index("key")
    # What the dataset sees of each lab's purchases, mid and low readings, H = 1, billions of US dollars.
    led = {x: float(value(fcc[(fcc.kind == "purchase") & (fcc.source == x)], "mid", 1).sum()) for x in LABS}
    led_low = {x: float(value(fcc[(fcc.kind == "purchase") & (fcc.source == x)], "low", 1).sum()) for x in LABS}
    # Value of one external anchor, in the unit of data/external_anchors.csv (billions of US dollars for every key read
    # here).
    A = lambda k: float(a.loc[k, "value"])
    # OpenAI's "over $300bn" Stargate promise to Oracle, read from its flow (C183), not typed
    oa_oracle = float(fc.loc[fc.flow_id == "C183", "stock_mid"].iloc[0])
    out["labs_balance"] = {
        "anthropic": {
            "declared_commitments_bn": A("anthropic_commitments_total"),
            "due_next_12m_bn": A("anthropic_commitments_12m"),
            "due_before_2031_bn": A("anthropic_commitments_before_2031"),
            "run_rate_revenue_bn": A("anthropic_run_rate"),
            "liquidity_bn": A("anthropic_cash") + A("anthropic_short_term"),
            "ipo_net_proceeds_bn": A("anthropic_ipo_net"),
            "dataset_commitments_mid_bn": led["anthropic"], "dataset_commitments_low_bn": led_low["anthropic"],
            "dataset_share_of_declared": led["anthropic"] / A("anthropic_commitments_total"),
            "years_of_run_rate": A("anthropic_commitments_total") / A("anthropic_run_rate"),
            "due_12m_over_run_rate": A("anthropic_commitments_12m") / A("anthropic_run_rate"),
            # 4.25 years: from the S-1 date (2026-09-30) to the end of 2030, the horizon of the commitments due before
            # 2031.
            "before_2031_per_year_over_run_rate": (A("anthropic_commitments_before_2031") / 4.25) / A("anthropic_run_rate"),
            "liquidity_plus_ipo_over_commitments": (A("anthropic_cash") + A("anthropic_short_term") + A("anthropic_ipo_net"))
            / A("anthropic_commitments_total"),
            # Revenue actually booked from January to September 2026, brought to a year (times 12 / 9).
            "revenue_9m_bn": A("anthropic_revenue_9m_2026"),
            "revenue_9m_annualised_bn": A("anthropic_revenue_9m_2026") * 12 / 9,
            "due_12m_over_revenue_9m_annualised": A("anthropic_commitments_12m") / (A("anthropic_revenue_9m_2026") * 12 / 9),
        },
        "openai": {
            "declared_commitments_bn": A("openai_commitments_total"),
            "run_rate_revenue_bn": A("openai_run_rate"),
            "dataset_commitments_mid_bn": led["openai"], "dataset_commitments_low_bn": led_low["openai"],
            "dataset_share_of_declared": led["openai"] / A("openai_commitments_total"),
            "years_of_run_rate": A("openai_commitments_total") / A("openai_run_rate"),
            # 8 years: Sam Altman's "about $1.4 trillion over the next eight years" (see the note of
            # openai_commitments_total).
            "yearly_commitment_over_run_rate": (A("openai_commitments_total") / 8) / A("openai_run_rate"),
        },
        "oracle": {"rpo_bn": A("oracle_rpo"), "openai_floor_over_rpo": oa_oracle / A("oracle_rpo"),
                   "quarter_revenue_bn": A("oracle_q1fy27_revenue"),
                   # Flow C183 runs over 5 years (4.5 GW over 5 years); four quarters of Oracle's revenue make a year.
                   "openai_floor_per_year_over_revenue": (oa_oracle / 5) / (4 * A("oracle_q1fy27_revenue"))},
    }
    out["labs_balance"] = {k: {kk: num(vv) for kk, vv in d.items()} for k, d in out["labs_balance"].items()}

    # Two readings of the round-trip share. A yearly one: each purchase promise spread over its duration, published or
    # up to an end date (csai.nature, read the same way by csai.cascade), or over a default duration (3, 5 or 8 years),
    # while stakes count in full.
    # A guarantee one: Nvidia's guarantee of the leases an OpenAI affiliate owes SB Energy subsidiaries (land, power,
    # shell; debt row D086) counted as money Nvidia already paid in.
    v1 = value(fcc, "mid", 1)
    pur = fcc.index[fcc.kind == "purchase"]
    # the horizon of each purchase, published or up to an end date, read once by csai.nature; NaN when none is
    pub = fcc.loc[pur, "flow_id"].map(nature.cascade_years(nat)).astype(float)
    yearly = {"published_duration_promises_bn": num(float(fcc.loc[pub[pub.notna()].index, "stock_mid"].fillna(0).sum()))}
    for D in (3, 5, 8):
        vy = v1.copy()
        vy.loc[pur] = fcc.loc[pur, "stock_mid"] / pub.fillna(D) + fcc.loc[pur, "yearly_mid"]
        yearly[f"roundtrip_share_default_{D}y"] = num(core(fcc, vy, ids)["roundtrip_share_of_purchases"])
        if D == 5:
            # What each seller receives in a year on that reading (five years when no duration is published, as in
            # csai.cascade), the fifteen largest, billions of US dollars per year.
            rec = vy.loc[pur].groupby(fcc.loc[pur, "target"]).sum().sort_values(ascending=False)
            yearly["receipts_per_year_bn"] = {k: num(float(x)) for k, x in rec.head(15).items()}
            yearly["receipts_per_year_bn"]["asml"] = num(float(rec.get("asml", 0.0)))
    ins =pd.read_csv(CUR / "debt" / "instruments.csv").set_index("debt_id")
    guarantee = float(str(ins.loc["D086", "amount_text"]).replace("up to", "").strip())
    P, I = matrices(fcc, v1, ids)
    I[ids.index("nvidia"), ids.index("openai")] += guarantee
    out["roundtrip_variants"] = {
        "yearly": yearly,
        "nvidia_guarantee_bn": guarantee,
        "roundtrip_share_with_nvidia_guarantee": num(float(round_trips(P, I).sum() / P.sum())),
    }

    # states
    # Exposed firms: the labs' promises reach half of the firm's own value or more. Nebius and CoreWeave are added by
    # name to the list of state money to exposed firms.
    exposed = list(ex[(ex.labs_over_value_mid >= 0.5)].index)
    st = states(fs, nodes, exposed + ["nebius", "coreweave"])
    st["by_type"].to_csv(TAB / "states_by_type.csv", float_format="%.12g")
    st["by_type_layer"].to_csv(TAB / "states_by_type_layer.csv", float_format="%.12g")
    st["count_type_layer"].to_csv(TAB / "states_count_type_layer.csv", float_format="%.12g")
    st["by_country"].to_csv(TAB / "states_by_country.csv", float_format="%.12g")
    st["to_exposed"].to_csv(TAB / "states_to_exposed.csv", index=False, float_format="%.12g")
    bt = st["by_type"]
    out["states"] = {
        "flows": len(fs), "current": int(fs.current.sum()),
        "by_type_bn_mid": {k: num(v) for k, v in bt.bn_mid.items()},
        "by_type_n": {k: int(v) for k, v in bt.n.items()},
        "by_type_disclosed": {k: int(v) for k, v in bt.disclosed.items()},
        "to_exposed_firms_n": len(st["to_exposed"]),
        "to_exposed_firms": st["to_exposed"][["vehicle_en", "company", "nature_en", "amount_text_en"]].to_dict("records"),
        "exposed_firms": exposed,
    }
    # Nature of the current amounts: what is paid, promised or only announced; how much rests on a ceiling, an
    # estimate or a yearly flow (mid reading, a yearly amount counted one year), billions of US dollars.
    natc = nat[nat.current.astype(bool)].reset_index(drop=True)
    summ = nature.summary(natc, value(fcc, "mid", 1))
    rnd = lambda d: {k: (rnd(x) if isinstance(x, dict) else x if isinstance(x, int) else num(x)) for k, x in d.items()}
    out["amount_nature"] = rnd(summ)
    # default=lambda o: None writes any value JSON cannot encode as null; ensure_ascii=False keeps « ≈ » and accented
    # names readable.
    (RES / "measures.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: None))
    logger.info(json.dumps({k: out[k] for k in ("inventory", "investment_links", "breakeven", "labs_balance")}, indent=1,
                        ensure_ascii=False))
    logger.info(json.dumps(out["montecarlo"], indent=1))
    logger.info(json.dumps({k: {kk: vv for kk, vv in d.items() if kk != "lab_coverage"} for k, d in det.items()}, indent=1))


if __name__ == "__main__":
    init_logging()
    main()
