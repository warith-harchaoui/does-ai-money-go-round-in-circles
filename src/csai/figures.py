"""The eleven figures of the study, French and English, written as SVG by hand and converted by rsvg-convert.

Run ``python -m csai.figures`` (or ``make figures``) after ``make results``. Writes ``figures/<name>-<lang>.{svg,pdf,png}``.
Every number drawn is read from ``results/`` or ``data/``; none is typed here.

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
import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from . import nature as NAT
from . import svg as S
from .conventions import STUDY_DATE, init_logging
from .i18n import has, tr
from .measures import net_of_tranches
from .svg import (
    BLUE,
    BROWN,
    GREEN,
    INK,
    LIGHT,
    NEUTRAL,
    ORANGE,
    PURPLE,
    RED,
    TURQUOISE,
    fmt,
    pct,
)

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
TAB = RES / "tables"
OUT = ROOT / "figures"
DATA_CLEAN = ROOT / "data"                      # nodes, flows, external anchors, the cloud giants' cash
DEBT_CLEAN = ROOT / "results" / "debt"           # the debt instruments, as csai.debt writes them
# Layout units: every coordinate below is an SVG user unit, one pixel at scale 1; y grows downward.
W = 640                 # width of every desktop figure
LABEL = 14.0            # font size of row labels and amounts on bars
SMALL = 13.5            # font size of legends, axis numbers and notes
# Every printed word (titles, legends, notes, layer names, the unit "Md$" / "$bn") comes from src/csai/i18n.yaml
# through tr(key, lang); the shared ones sit under its `common` section.


def M() -> dict:
    """Read the study's measures from ``results/measures.json``.

    Returns
    -------
    dict[str, object]
        The parsed JSON: deterministic readings, Monte Carlo quantiles, the labs' balance and so on.
    """
    return json.loads((RES / "measures.json").read_text())


def nodes() -> pd.DataFrame:
    """Read the companies of the study from ``data/nodes.csv``.

    Returns
    -------
    pd.DataFrame
        One row per company, indexed by its id, with its label, layer, value in billions of US dollars and so on.
    """
    return pd.read_csv(DATA_CLEAN / "nodes.csv").set_index("id")


def name(i: str, lang: str, nd: pd.DataFrame) -> str:
    """Return the name of an actor as the figures print it.

    The ``common.names`` texts of i18n.yaml come first (such as "Groupe Musk" or "Musk group"), then the ``label``
    column of the nodes, then the id itself.

    Parameters
    ----------
    i : str
        Identifier of the actor, as in ``data/nodes.csv``.
    lang : str
        ``"fr"`` or ``"en"``.
    nd : pd.DataFrame
        The nodes, as ``nodes()`` returns them.

    Returns
    -------
    str
        The printed name.
    """
    if has(f"common.names.{i}"):
        return tr(f"common.names.{i}", lang)
    return nd.label.get(i, i)


def study_date(lang: str) -> str:
    """Write the study date (csai.conventions.STUDY_DATE) in full: "27 décembre 2026", "27 December 2026"."""
    d = pd.Timestamp(STUDY_DATE)
    months = {"fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                     "novembre", "décembre"),
              "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                     "November", "December")}
    day = "1er" if lang == "fr" and d.day == 1 else str(d.day)
    return f"{day} {months[lang][d.month - 1]} {d.year}"


def money(x: float, lang: str, nd: int | None = None, approx=False) -> str:
    """Format an amount in billions of US dollars using compact notation (``2,5G$`` in French, ``$2.5B`` in English).

    Parameters
    ----------
    x : float
        The amount, in billions of US dollars.
    lang : str
        ``"fr"`` or ``"en"``.
    nd : int, optional
        Number of decimals. Default None.
    approx : bool, optional
        True puts ``"≈ "`` in front. Default False.

    Returns
    -------
    str
        The formatted amount with its unit.
    """
    return S.money_compact(x, lang, nd=nd, approx=approx)



# --------------------------------------------------------------------------- nature of the amounts, shared code
def curve(pts: tuple, dy: float) -> str:
    """Return the path data of a chain of cubic curves moved ``dy`` units along the normal of the curve.

    Each point is moved along the normal of the polygon of control points at that point, so a band made of curves
    moved by different amounts keeps a nearly even width. The two ends are moved along the normal of their first and
    last segment, so the band meets its box square.

    Parameters
    ----------
    pts : tuple of (float, float)
        The start point then three points per cubic curve, as in ``M p0 C p1 p2 p3 C p4 p5 p6``.
    dy : float
        The offset, in user units; positive to the right of the direction of travel (down for a band going right).

    Returns
    -------
    str
        The path data.
    """
    n = len(pts)
    out = []
    for i, (x, y) in enumerate(pts):
        # the tangent at a point: from the point before to the point after (one side only at the ends)
        x0, y0 = pts[max(i - 1, 0)]
        x1, y1 = pts[min(i + 1, n - 1)]
        tx, ty = x1 - x0, y1 - y0
        L = math.hypot(tx, ty) or 1.0
        # the normal to the right of the direction of travel, in SVG coordinates (y down)
        out.append((x - ty / L * dy, y + tx / L * dy))
    d = f"M{out[0][0]:.2f},{out[0][1]:.2f}"
    for j in range(1, n, 3):
        d += " C" + " ".join(f"{x:.2f},{y:.2f}" for x, y in out[j:j + 3])
    return d


# the two labs whose promises the exposure figure follows, as in csai.measures.LABS
LABS_CHAIN = ("openai", "anthropic")


def current_flows(H: float = 1.0) -> pd.DataFrame:
    """Return the current company flows with the parts of their mid value: paid, committed, open.

    Parameters
    ----------
    H : float, optional
        Number of years a yearly amount counts for. Default 1.0, the dataset's convention.

    Returns
    -------
    pd.DataFrame
        The current rows of ``data/flows_companies.csv`` with ``amount_nature``, ``horizon_years`` and
        ``horizon_source`` (from ``results/tables/flows_nature.csv``) and the columns of ``csai.nature.firmness``:
        ``paid``, ``committed``, ``open``, ``estimated`` and ``yearly``, billions of US dollars.
    """
    fc = pd.read_csv(DATA_CLEAN / "flows_companies.csv")
    nat = pd.read_csv(TAB / "flows_nature.csv").set_index("flow_id")
    fc = fc[fc.current].reset_index(drop=True)
    for col in ("amount_nature", "horizon_years", "horizon_source"):
        fc[col] = fc.flow_id.map(nat[col]).to_numpy()
    return pd.concat([fc, NAT.firmness(fc, H)], axis=1)


def parts_of(flows: pd.DataFrame) -> dict:
    """Sum the parts of a set of flows.

    Parameters
    ----------
    flows : pd.DataFrame
        Rows of ``current_flows()``.

    Returns
    -------
    dict
        ``paid``, ``committed``, ``open``, ``estimated``, ``yearly`` and ``total`` (paid + committed + open),
        billions of US dollars.
    """
    d = {k: float(flows[k].sum()) for k in ("paid", "committed", "open", "estimated", "yearly")}
    d["total"] = d["paid"] + d["committed"] + d["open"]
    return d


def mostly_estimated(parts: dict) -> bool:
    """Tell whether estimates make up at least half of an amount: its label then carries « ≈ ».

    Parameters
    ----------
    parts : dict
        As ``parts_of`` returns it.

    Returns
    -------
    bool
        True when the estimated part is at least half of the total.
    """
    return parts["total"] > 0 and parts["estimated"] >= 0.5 * parts["total"]


def scaled(parts: dict, k: float) -> dict:
    """Return the paid, committed and open parts multiplied by a scale, for ``S.nature_bar`` and ``S.nature_band``.

    Parameters
    ----------
    parts : dict
        As ``parts_of`` returns it, billions of US dollars.
    k : float
        User units per billion.

    Returns
    -------
    dict
        Part to length or width, in user units.
    """
    return {p: parts[p] * k for p in S.NATURE_PARTS}


def amount_label(v: float, lang: str, approx: bool = False, ceiling: bool = False, floor: bool = False,
                 yearly: bool = False, years: float | None = None, nd: int | None = None, unit: bool = True) -> str:
    """Write an amount with the motifs of its nature: « ≈ », « jusqu'à », « au moins », « /an », « sur N ans ».

    Parameters
    ----------
    v : float
        The amount, billions of US dollars (per year when ``yearly``).
    lang : str
        ``"fr"`` or ``"en"``.
    approx : bool, optional
        True for an estimate (or an amount made mostly of estimates): « ≈ » in front.
    ceiling : bool, optional
        True for a ceiling: « jusqu'à » / « up to » in front.
    floor : bool, optional
        True for a floor: « au moins » / « at least » in front.
    yearly : bool, optional
        True for a yearly flow: « /an » / « /yr » after the unit.
    years : float, optional
        The horizon of the commitment, in years: « sur N ans » / « over N yr » at the end.
    nd : int, optional
        Number of decimals, as in ``money``.
    unit : bool, optional
        False leaves the unit out (a column whose head gives it). Default True.

    Returns
    -------
    str
        The label.
    """
    if unit:
        txt = S.money_compact(v, lang, nd=nd, approx=approx)
    else:
        if nd is None:
            nd = 0 if v >= 10 else 1
        txt = fmt(v, lang, nd, approx)
    if ceiling:
        txt = tr("common.nature.up_to", lang) + " " + txt
    elif floor:
        txt = tr("common.nature.at_least", lang) + " " + txt
    if yearly:
        txt += tr("common.nature.per_year", lang)
    if years:
        # as many decimals as the horizon needs, up to two (4.25 years from the S-1 date to the end of 2030)
        y = float(years)
        yd = 0 if y.is_integer() else 1 if abs(y * 10 - round(y * 10)) < 1e-9 else 2
        txt += " " + tr("common.nature.years", lang, n=fmt(y, lang, yd))
    return txt


def nature_legend(s: S.Svg, x: float, y: float, lang: str, colour: str, maxw: float, size: float = SMALL,
                  motifs: tuple = ("approx",), gap: float = 20.0, swatches: bool = True) -> float:
    """Draw the common legend of the nature of an amount: three swatches, then the motifs of the labels.

    The entries follow one another on a line and wrap when the next one would pass ``x + maxw``; the motifs the
    figure prints (« ≈ », « jusqu'à », « au moins », « /an », « sur N ans ») follow on their own line, wrapped to the
    same width.

    Parameters
    ----------
    s : S.Svg
        The figure.
    x, y : float
        Left end and baseline of the first line, in user units.
    lang : str
        ``"fr"`` or ``"en"``.
    colour : str
        The hue of the swatches (the colour of the flows the figure draws).
    maxw : float
        Width available, in user units.
    size : float, optional
        Font size. Default SMALL.
    motifs : tuple of str, optional
        The motifs to explain, among ``approx``, ``up_to``, ``at_least``, ``per_year`` and ``years`` (keys of
        ``common.nature.motif`` in i18n.yaml); an empty tuple leaves the line out. Default ``("approx",)``.
    gap : float, optional
        Space after each entry, in user units. Default 20.
    swatches : bool, optional
        False draws the motifs alone, at ``y``, for a figure whose shapes do not show the nature. Default True.

    Returns
    -------
    float
        The baseline of the last line drawn.
    """
    xx, yy = x, y
    if not swatches:
        rows = S.wrap(tr("common.nature.joiner", lang).join(tr(f"common.nature.motif.{m}", lang) for m in motifs),
                      maxw, size, "sans")
        return s.lines(x, y, rows, size=size, lead=1.3)
    for part in S.NATURE_PARTS:
        lab = tr(f"common.nature.{part}", lang)
        w = 26 + S.width(lab, size)
        if xx > x and xx + w > x + maxw:
            xx, yy = x, yy + size * 1.6
        S.nature_swatch(s, xx, yy - 10, part, colour)
        s.text(xx + 26, yy, lab, size=size)
        xx += w + gap
    if motifs:
        txt = tr("common.nature.joiner", lang).join(tr(f"common.nature.motif.{m}", lang) for m in motifs)
        rows = S.wrap(txt, maxw, size, "sans")
        yy = s.lines(x, yy + size * 1.6, rows, size=size, lead=1.3)
    return yy


# =========================================================================== 1. the open loop
# three example companies shown as logos inside each layer's box
LOOP_LOGOS = {"models": ["openai", "anthropic", "xai"], "compute": ["microsoft", "amazon", "oracle"],
              "hardware": ["nvidia", "amd", "tsmc"]}
def fig_boucle(lang: str) -> S.Svg:
    """Draw figure 1, the open loop: purchases and stakes between the four layers, and three outside inflows.

    Models, compute and hardware stand as three boxes in a row, uses below models. Blue bands are purchases,
    orange bands stakes; their width is proportional to the amount, the largest flow (models buying compute) being
    56 units wide. Three dashed gray boxes bring the outside money: the two labs' customers (yearly revenue), the
    bonds of 2026 and the current state subsidies. Amounts are in billions of US dollars, read from
    ``results/tables`` and ``data/``.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    # purchases and stakes between layers (row: payer layer, column: receiving layer), billions of US dollars,
    # yearly contracts counted one year (H1), mid estimates
    P = pd.read_csv(TAB / "layers_purchase_H1_mid.csv", index_col=0)
    I = pd.read_csv(TAB / "layers_investment_H1_mid.csv", index_col=0)
    A = pd.read_csv(DATA_CLEAN / "external_anchors.csv").set_index("key").value
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    # current state subsidies paid out by a state, one-off amounts plus one year of yearly ones (H1, as the text
    # reads them); an undisclosed amount counts as zero
    paid = fs[(fs.money_type == "subsidy") & fs.current & (fs.direction != "entreprise_vers_pays")]
    subs = (paid.stock_mid.fillna(0) + paid.yearly_mid.fillna(0)).sum()
    H = 548                             # height before the final 44-unit crop at the top
    s = S.Svg(W, H, tr("boucle.title", lang), tr("boucle.desc", lang, n=S.fmt(len(nodes()), lang)), lang)
    k = 56.0 / P.loc["models", "compute"]          # arrow width per billion: the largest flow is 56 units wide
    X = {"models": (24, 160), "compute": (252, 388), "hardware": (480, 616)}     # left and right edge of each box
    y0, y1 = 170, 312                   # top and bottom of the three boxes
    # one logo size for the three boxes, the largest at which every row fits its box
    loop_size = min(S.row_size(LOOP_LOGOS[lay], (0, 0, b - a - 24, 20)) for lay, (a, b) in X.items())
    # "12 entreprises, dont" / "12 companies, such as": the number of companies in the layer
    count = lambda lay: tr("boucle.count", lang, n=int((nodes().layer == lay).sum()))
    # one text size for the three boxes, the largest that leaves 9 units on each side of every line
    box_size = min([SMALL] + [SMALL * (b - a - 18) / S.width(txt, SMALL) for lay, (a, b) in X.items()
                              for txt in (tr(f"common.layer_sub.{lay}", lang), count(lay))])
    # the purchases among the companies of one layer, split by nature for the « ≈ » of their amount
    cf0 = current_flows(1.0)
    diag = {lay: parts_of(cf0[(cf0.kind == "purchase") & (cf0.source_layer == lay) & (cf0.target_layer == lay)])
            for lay in X}
    for lay, (a, b) in X.items():
        c = S.LAYER_COLOR[lay]
        # box in the layer's light color, outlined in its pure hue; inside, from top to bottom: name, subtitle,
        # count of companies, logos, then the amount the layer's companies pay one another
        s.rect(a, y0, b - a, y1 - y0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
        s.text((a + b) / 2, y0 + 22, tr(f"common.layer.{lay}", lang), size=15, bold=True, anchor="middle")
        s.text((a + b) / 2, y0 + 39, tr(f"common.layer_sub.{lay}", lang), size=round(box_size, 2), anchor="middle")
        s.text((a + b) / 2, y0 + 62, count(lay), size=round(box_size, 2), anchor="middle")
        members = LOOP_LOGOS[lay]
        logo_row(s, members, a + 12, y0 + 76, b - a - 24, 20, nodes(), lang, justify="center", size=loop_size)
        s.text((a + b) / 2, y1 - 28, tr("boucle.among", lang), size=round(box_size, 2), anchor="middle")
        s.text((a + b) / 2, y1 - 11, money(P.loc[lay, lay], lang, approx=mostly_estimated(diag[lay])), size=SMALL,
               role="mono", anchor="middle")
    # uses box, below models, leaving a lane on its left for the end customers' money
    ux0, ux1, uy0, uy1 = 60, 196, 352, 400
    c = S.LAYER_COLOR["uses"]
    s.rect(ux0, uy0, ux1 - ux0, uy1 - uy0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
    s.text((ux0 + ux1) / 2, uy0 + 20, tr("common.layer.uses", lang), size=15, bold=True, anchor="middle")
    s.text((ux0 + ux1) / 2, uy0 + 37, tr("common.layer_sub.uses", lang), size=SMALL, anchor="middle")

    # the parts of every flow between two layers (paid, committed, open), from the flows themselves; their sums
    # are the amounts of the layer tables
    cf = cf0

    def parts(a: str, b: str, kind: str) -> dict:
        """Return the parts of the current flows of one kind from layer ``a`` to layer ``b``.

        Parameters
        ----------
        a, b : str
            Layer of the payer and of the receiver.
        kind : str
            ``"purchase"`` or ``"investment"``.

        Returns
        -------
        dict
            As ``parts_of`` returns it; its total matches the layer table to a millionth of a billion.
        """
        d = parts_of(cf[(cf.kind == kind) & (cf.source_layer == a) & (cf.target_layer == b)])
        ref = (P if kind == "purchase" else I).loc[a, b]
        assert abs(d["total"] - ref) < 1e-6, (a, b, kind, d["total"], ref)
        return d

    def label(pp: dict) -> str:
        """Return the amount of a band, with « ≈ » when estimates make up at least half of it."""
        return money(pp["total"], lang, approx=mostly_estimated(pp))

    def band(x1, x2, yc, pp, colour, above=True):
        """Draw a straight horizontal band with an arrow tip, and its amount above or below it.

        Parameters
        ----------
        x1 : float
            Left end of the band, in user units.
        x2 : float
            Right end, where the arrow tip points, in user units.
        yc : float
            Vertical center of the band, in user units.
        pp : dict
            The parts of the amount, billions of US dollars; the band is ``k`` x total units thick.
        colour : str
            Hue of the band and of its tip.
        above : bool, optional
            True writes the amount above the band, False below it. Default True.
        """
        w = k * pp["total"]             # band thickness, in user units
        # the body stops 9 units short of x2; the tip, 10 units long and 5 units wider on each side, ends at x2
        S.nature_band(s, lambda dy: f"M{x1:.1f},{yc + dy:.2f} L{x2 - 9:.1f},{yc + dy:.2f}", scaled(pp, k), colour)
        s.add(f'<path d="M{x2 - 10:.1f},{yc - w / 2 - 5:.1f} L{x2:.1f},{yc:.1f} L{x2 - 10:.1f},{yc + w / 2 + 5:.1f} Z" fill="{colour}"/>')
        ly = yc - w / 2 - 8 if above else yc + w / 2 + 17       # baseline of the amount, clear of the band
        s.text((x1 + x2) / 2 - 4, ly, label(pp), size=LABEL, role="mono", anchor="middle")

    # purchases flow from the buyer to the seller: models -> compute, compute -> hardware
    band(160, 252, 232, parts("models", "compute", "purchase"), BLUE, above=False)
    band(388, 480, 232, parts("compute", "hardware", "purchase"), BLUE)
    # models -> hardware, arched over the compute box
    pp = parts("models", "hardware", "purchase")
    w = k * pp["total"]
    # two cubic curves through the top point (320, 130), drawn as a band as thick as the amount
    S.nature_band(s, lambda dy: curve(((160, 186), (206, 186), (222, 130), (320, 130), (418, 130), (432, 186), (470, 186)), dy),
                  scaled(pp, k), BLUE)
    s.add(f'<path d="M470,{186 - w / 2 - 5:.1f} L480,186 L470,{186 + w / 2 + 5:.1f} Z" fill="{BLUE}"/>')
    s.text(320, 130 - w / 2 - 8, label(pp), size=LABEL, role="mono", anchor="middle")
    # stakes go back: compute -> models straight, below the purchase band; hardware -> models over everything
    p1 = parts("compute", "models", "investment")
    w1 = k * p1["total"]
    S.nature_band(s, lambda dy: f"M171,{295 + dy:.2f} L252,{295 + dy:.2f}", scaled(p1, k), ORANGE)
    s.add(f'<path d="M171,{295 - w1 / 2 - 5:.1f} L160,295 L171,{295 + w1 / 2 + 5:.1f} Z" fill="{ORANGE}"/>')
    s.text(206, 295 + w1 / 2 + 16, label(p1), size=LABEL, role="mono", anchor="middle")
    p2 = parts("hardware", "models", "investment")
    # a thin stake stays visible: never under 1.6 units
    k2 = max(k, 1.6 / p2["total"])
    # an arch from the top of the hardware box over the compute box down to the models box; the tip points down
    S.nature_band(s, lambda dy: curve(((560, 170), (560, 52), (92, 52), (92, 160)), dy), scaled(p2, k2), ORANGE)
    s.add(S.arrow_head(92, 170, math.pi / 2, 12, ORANGE))
    s.text(326, 72, label(p2), size=LABEL, role="mono", anchor="middle")
    # uses buy compute and hardware
    pu1, pu2 = parts("uses", "compute", "purchase"), parts("uses", "hardware", "purchase")
    S.nature_band(s, lambda dy: curve(((196, 364), (232, 364), (246, 346), (268, 320)), dy), scaled(pu1, k), BLUE)
    s.add(S.arrow_head(274, 313, math.radians(-50), 11, BLUE))
    s.text(282, 343, label(pu1), size=LABEL, role="mono", anchor="start")
    S.nature_band(s, lambda dy: curve(((196, 388), (330, 388), (470, 388), (520, 322)), dy), scaled(pu2, k), BLUE)
    s.add(S.arrow_head(525, 315, math.radians(-53), 11, BLUE))
    s.text(420, 360, label(pu2), size=LABEL, role="mono", anchor="middle")
    # outside money (grey, dashed), each with its own unit
    rev = A["anthropic_run_rate"] + A["openai_run_rate"]       # the two labs' yearly revenue
    # each outside box: left edge, right edge, x of its arrow, two lines of text
    boxes = [
        (18, 204, 38, tr("boucle.customers", lang, amount=money(rev, lang))),
        (227, 413, 360, tr("boucle.debt", lang, amount=money(A["hyperscalers_bonds_2026"], lang))),
        (436, 622, 548, tr("boucle.states", lang, amount=money(subs, lang))),
    ]
    by = 452
    for a, b, ax, rows in boxes:
        # dashed gray box, then a dashed gray arrow up to the bottom of the box it feeds
        s.rect(a, by, b - a, 44, fill="#FFFFFF", stroke=NEUTRAL, sw=1.1, rx=4, extra='stroke-dasharray="4 3"')
        s.text((a + b) / 2, by + 18, rows[0], size=SMALL, anchor="middle")
        s.text((a + b) / 2, by + 35, rows[1], size=SMALL, anchor="middle")
        s.line(ax, by, ax, y1 + 11, stroke=NEUTRAL, sw=1.3, dash="4 3")
        s.add(S.arrow_head(ax, y1 + 2, -math.pi / 2, 10, NEUTRAL))
    ly = 528                            # baseline of the legend
    s.rect(18, ly - 9, 26, 8, fill=BLUE)
    s.text(50, ly, tr("boucle.legend_purchase", lang), size=SMALL)
    s.rect(110, ly - 6, 26, 3, fill=ORANGE)
    s.text(142, ly, tr("boucle.legend_stake", lang), size=SMALL)
    s.line(242, ly - 4, 268, ly - 4, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.text(274, ly, tr("boucle.legend_outside", lang), size=SMALL)
    s.text(622, ly, tr("boucle.legend_width", lang), size=SMALL, anchor="end")
    # the nature of the amounts: fill of the bands and motifs of the labels
    ly = nature_legend(s, 18, ly + 26, lang, BLUE, 604)
    s.h = ly + 14
    # the top 44 units stay empty: shift everything up and crop the figure by as much
    s.parts = ['<g transform="translate(0,-44)">'] + s.parts + ["</g>"]
    s.h -= 44
    return s


# =========================================================================== 2. what each round trip gives back
def fig_aller_retour(lang: str) -> S.Svg:
    """Draw figure 2, what each round trip hands back to the seller.

    One row per pair where a seller holds a stake in its customer and the round trip reaches at least 1 billion
    US dollars, sorted by the customer's purchases from the seller. A light blue bar shows those purchases, an orange
    bar the part the stake covers, with "covered / purchases (share)" written after it. A closing sentence gives the
    share for the whole network.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    rt = pd.read_csv(TAB / "roundtrip_pairs.csv")
    # pairs whose round trip reaches 1 billion US dollars, the largest purchases first
    rt = rt[rt.roundtrip_bn >= 1].sort_values("purchases_back_bn", ascending=False).reset_index(drop=True)
    nd = nodes()
    cf = current_flows(1.0)             # the flows behind each bar, for the parts of their amounts
    m = M()["deterministic"]["H1_mid"]  # network totals: yearly contracts counted one year, mid estimates
    row_h, top = 30, 54                 # row height, and y of the first row under the legend
    H = top + row_h * len(rt) + 104     # rows, then the axis and the two-line total
    s = S.Svg(W, H, tr("aller_retour.title", lang), tr("aller_retour.desc", lang), lang)
    x0, x1 = 226, 520                   # the bars' axis, left of the "covered / purchases" labels
    vmax = rt.purchases_back_bn.max()

    def row_label(r) -> tuple[dict, str]:
        """Return the parts of a row's purchases and its label "covered / purchases (share)"."""
        back = parts_of(cf[(cf.kind == "purchase") & (cf.source == r.investee) & (cf.target == r.investor)])
        txt = (f"{fmt(r.roundtrip_bn, lang, 0 if r.roundtrip_bn >= 10 else 1)} / "
               f"{fmt(r.purchases_back_bn, lang, 0 if r.purchases_back_bn >= 10 else 1, mostly_estimated(back))}  "
               f"({pct(r.roundtrip_bn / r.purchases_back_bn, lang)})")
        return back, txt

    # the axis ends early enough for every row's label, written 8 units after its bar, to stay 8 units inside the
    # figure: a bar a little shorter than the longest can carry a longer label
    for _, r in rt.iterrows():
        room = W - 8 - 8 - S.width(row_label(r)[1], SMALL, "mono") - x0
        x1 = min(x1, x0 + room * vmax / r.purchases_back_bn)
    sc = (x1 - x0) / vmax               # user units per billion US dollars
    # legend: the two bar kinds, and the arrow "investor -> investee" over the logo columns
    s.rect(x0, 12, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 23, tr("aller_retour.legend_purchases", lang), size=SMALL)
    s.rect(x0, 36, 22, 7, fill=ORANGE)
    s.text(x0 + 30, 42, tr("aller_retour.legend_covered", lang), size=SMALL)
    s.text(110, 42, tr("aller_retour.investor", lang), size=SMALL, anchor="end")
    s.text(122, 42, "→", size=SMALL, anchor="middle")
    s.text(134, 42, tr("aller_retour.investee", lang), size=SMALL)
    # vertical grid every 50 billion, up to the largest bar
    for gx in (0, 50, 100, 150, 200, 250):
        if gx <= vmax:
            s.line(x0 + gx * sc, top - 6, x0 + gx * sc, top + row_h * len(rt) - 4, stroke=S.RULE_SOFT, sw=0.8)
    # one size for both columns: a logo of median weight fills 65 % of the 28-unit slot centred on the bar
    col = min(col_size([(i, name(i, lang, nd)) for i in rt.investor], 28, "end"),
              col_size([(i, name(i, lang, nd)) for i in rt.investee], 28, "start"))
    for n, r in rt.iterrows():
        y = top + n * row_h             # top of the row
        logo_or_name(s, r.investor, name(r.investor, lang, nd), 18, y - 3, 92, 28, anchor="end", col=col)
        s.text(122, y + 15, "→", size=LABEL, anchor="middle")
        logo_or_name(s, r.investee, name(r.investee, lang, nd), 134, y - 3, 82, 28, anchor="start", col=col)
        # the purchases, split by nature (paid, committed, open), then the part the stake covers drawn over their
        # lower half, from the same origin, in the composition of the stake
        back, txt = row_label(r)
        stake = parts_of(cf[(cf.kind == "investment") & (cf.source == r.investor) & (cf.target == r.investee)])
        assert abs(back["total"] - r.purchases_back_bn) < 1e-6 and abs(stake["total"] - r.investment_bn) < 1e-6
        S.nature_bar(s, x0, y + 2, 18, scaled(back, sc), BLUE, sw=1.0)
        S.nature_bar(s, x0, y + 11, 9, scaled(stake, sc * r.roundtrip_bn / stake["total"]), ORANGE, sw=1.0)
        s.text(x0 + r.purchases_back_bn * sc + 8, y + 15, txt, size=SMALL, role="mono")
    yb = top + row_h * len(rt) + 2      # the horizontal axis under the last row
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in (0, 50, 100, 150, 200, 250):
        if gx <= vmax:
            s.text(x0 + gx * sc, yb + 16, fmt(gx, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 34, tr("common.bn", lang), size=SMALL, anchor="end")
    # the closing sentence, on two lines: what the stakes cover, out of all current purchases, and the share
    tot = tr("aller_retour.total", lang, covered=money(m["roundtrip_dollars"], lang),
             purchases=money(m["total_purchases"], lang), share=pct(m["roundtrip_share_of_purchases"], lang, 1))
    ny = s.lines(18, yb + 60, tot, size=LABEL, role="serif")
    # the nature of the amounts: fill of the bars and « ≈ » of the labels
    ny = nature_legend(s, 18, ny + 30, lang, BLUE, W - 36)
    s.h = ny + 16
    return s


# =========================================================================== 3. robustness
# the four assumptions: a yearly contract counted 1 year (H1) or 5 years (H5); an undisclosed amount set to zero
# or imputed. Each gets a marker shape and a color, so the figure reads without color too.
SCEN = [("H1_zero", "circle"), ("H1_impute", "square"), ("H5_zero", "diamond"), ("H5_impute", "triangle")]
# Their legend labels are the robustesse.scen texts of i18n.yaml.
SCEN_COL = {"H1_zero": BLUE, "H1_impute": TURQUOISE, "H5_zero": PURPLE, "H5_impute": BROWN}
# the measures, keys of measures.json, one block of the figure each, labeled by the robustesse.metric texts
METRICS = ["roundtrip_share_of_purchases", "fci_all_money", "openai_coverage_all", "anthropic_coverage_all",
           "labs_share_of_purchases"]


def marker(s, shape, x, y, c, r=4.6):
    """Draw a small marker of a given shape centered on (x, y).

    Parameters
    ----------
    s : S.Svg
        The figure to draw on.
    shape : str
        ``"circle"``, ``"square"``, ``"diamond"``; any other value draws a triangle.
    x : float
        Horizontal position of the center, in user units.
    y : float
        Vertical position of the center, in user units.
    c : str
        Fill color.
    r : float, optional
        Size of the marker (the radius of the circle), in user units. Default 4.6.
    """
    # sizes tuned so the four shapes look about as large as the circle of radius r
    if shape == "circle":
        s.circle(x, y, r, fill=c)
    elif shape == "square":
        s.rect(x - r * 0.9, y - r * 0.9, 1.8 * r, 1.8 * r, fill=c)
    elif shape == "diamond":
        s.path(f"M{x},{y - r * 1.2} L{x + r * 1.2},{y} L{x},{y + r * 1.2} L{x - r * 1.2},{y} Z", fill=c, stroke="none")
    else:
        # triangle pointing up
        s.path(f"M{x},{y - r * 1.2} L{x + r * 1.1},{y + r * 0.9} L{x - r * 1.1},{y + r * 0.9} Z", fill=c, stroke="none")


def fig_robustesse(lang: str) -> S.Svg:
    """Draw figure 3, robustness: how each loop measure moves across the four assumptions.

    For each measure of METRICS, four lines (one per assumption of SCEN) show the 90 % interval of the Monte
    Carlo draws, from the 5th to the 95th percentile, with a marker at the median. The axis runs from 0 % to 80 %.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    mc = M()["montecarlo"]              # quantiles of the 2,000 draws, per assumption and per measure
    block = 84                          # height of one measure's block: label plus four interval lines
    top = 30
    H = top + block * len(METRICS) + 64
    s = S.Svg(W, H, tr("robustesse.title", lang), tr("robustesse.desc", lang), lang)
    x0, x1 = 24, 616
    vmax = 0.8                          # the axis stops at 80 %, above every interval
    X = lambda v: x0 + (x1 - x0) * v / vmax     # share (0 to 0.8) to x in user units
    for n, key in enumerate(METRICS):
        y = top + n * block
        if n:
            s.line(x0, y - 22, x1, y - 22, stroke=S.RULE_SOFT, sw=0.8)
        s.text(x0, y, tr(f"robustesse.metric.{key}", lang), size=LABEL)
        base = y + 12
        for j, (sc, shape) in enumerate(SCEN):
            q = mc[sc][key]
            yy = base + 5 + j * 11      # one line per assumption, 11 units apart
            # the line spans the 90 % interval (5th to 95th percentile); the marker shows the median
            s.line(X(q["p05"]), yy, X(q["p95"]), yy, stroke=SCEN_COL[sc], sw=2.0)
            marker(s, shape, X(q["median"]), yy, SCEN_COL[sc])
    yb = top + block * len(METRICS) - 24
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for v in np.arange(0, vmax + 1e-9, 0.1):
        s.line(X(v), yb, X(v), yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(X(v), yb + 18, pct(v, lang), size=SMALL, role="mono", anchor="middle")
    ly = yb + 44
    # legend in two columns of two entries
    for j, (sc, shape) in enumerate(SCEN):
        cx = x0 + (j % 2) * 300
        cy = ly + (j // 2) * 20
        s.line(cx, cy - 4, cx + 22, cy - 4, stroke=SCEN_COL[sc], sw=2.0)
        marker(s, shape, cx + 11, cy - 4, SCEN_COL[sc])
        s.text(cx + 30, cy, tr(f"robustesse.scen.{sc}", lang), size=SMALL)
    return s


# =========================================================================== 4. promises against revenue, per year
def fig_promesses(lang: str) -> S.Svg:
    """Draw figure 4, the two labs' yearly purchase promises against their yearly revenue.

    Three rows: Anthropic's promises due in the 12 months after 30 September 2026, Anthropic's yearly average
    until the end of 2030 (the amount due before 2031 spread over 4.25 years), and OpenAI's yearly average over eight
    years. Each row holds a blue bar (promises per year), a green bar (annualized revenue) and their ratio. Amounts
    are in billions of US dollars per year; the axis runs to 180.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    lb = M()["labs_balance"]
    a, o = lb["anthropic"], lb["openai"]
    # each row: lab, what the promise covers, promises per year, yearly revenue (billions of US dollars).
    # From 30 September 2026 to the end of 2030 is 4.25 years; OpenAI's commitments run over eight years.
    # Each row also gives the nature of the promise: Anthropic's are filed commitments (Form S-1/A), OpenAI's a total
    # its chief executive announced, with no contract behind the sum.
    rows = [
        ("anthropic", tr("promesses.due_12m", lang), a["due_next_12m_bn"], a["run_rate_revenue_bn"], "committed"),
        ("anthropic", tr("promesses.avg_2030", lang), a["due_before_2031_bn"] / 4.25, a["run_rate_revenue_bn"],
         "committed"),
        ("openai", tr("promesses.avg_8y", lang), o["declared_commitments_bn"] / 8, o["run_rate_revenue_bn"], "open"),
    ]
    row_h, top = 74, 70
    H = top + row_h * len(rows) + 116
    s = S.Svg(W, H, tr("promesses.title", lang), tr("promesses.desc", lang), lang)
    x0, x1 = 24, 470
    vmax = 180                          # axis maximum, billions of US dollars a year, above the longest bar
    sc = (x1 - x0) / vmax
    s.text(616, top - 22, tr("promesses.ratio_head", lang), size=SMALL, anchor="end")
    s.rect(x0, 14, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 25, tr("promesses.legend_promises", lang), size=SMALL)
    s.rect(x0 + 250, 14, 22, 12, fill=GREEN, stroke=GREEN, sw=1.0)
    s.text(x0 + 280, 25, tr("promesses.legend_revenue", lang), size=SMALL)
    pcol = col_size([(r[0], r[0]) for r in rows], 22, "start")   # one size for the labs' headings
    for n, (lab, what, prom, rev, part) in enumerate(rows):
        y = top + n * row_h             # baseline of the row's heading
        # the logo's slot is centered on the capitals of the heading text, then the text follows the logo
        lw = s.logo(lab, x0, y - LABEL * S.CAP / 2 - 11, 110, 22, {"anthropic": "Anthropic", "openai": "OpenAI"}[lab],
                    size=pcol)
        s.text(x0 + lw + 10, y, what, size=LABEL)
        # the promise in the style of its nature, the revenue solid: money received
        S.nature_bar(s, x0, y + 8, 20, {part: prom * sc}, BLUE, sw=1.0)
        # the horizon (four and a quarter or eight years) is in the row's heading, the label keeps « /an »
        s.text(x0 + prom * sc + 8, y + 23, amount_label(prom, lang, yearly=True, nd=0), size=SMALL, role="mono")
        S.nature_bar(s, x0, y + 32, 20, {"paid": rev * sc}, GREEN, sw=1.0)
        s.text(x0 + rev * sc + 8, y + 47, amount_label(rev, lang, yearly=True, nd=0), size=SMALL, role="mono")
        ratio = prom / rev              # how many years of revenue one year of promises takes
        # two decimals under 1, one above
        s.text(616, y + 38, "× " + fmt(ratio, lang, 2 if ratio < 1 else 1), size=17, role="mono", bold=True, anchor="end")
    yb = top + row_h * len(rows) - 12
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for v in range(0, vmax + 1, 30):    # a tick every 30 billion
        s.line(x0 + v * sc, yb, x0 + v * sc, yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(x0 + v * sc, yb + 18, fmt(v, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 36, tr("common.bn_per_year", lang), size=SMALL, anchor="end")
    ny = s.lines(x0, yb + 62, tr("promesses.note", lang), size=SMALL, role="serif")
    # the nature of the promises: fill of the blue bars, motifs of the labels
    ny = nature_legend(s, x0, ny + 30, lang, BLUE, W - 2 * x0, motifs=("per_year",))
    s.h = ny + 16
    return s


# =========================================================================== 5. who carries the promise
def fig_exposition(lang: str) -> S.Svg:
    """Draw figure 5, who carries the two labs' promises relative to its own value.

    One row per seller whose promises received from OpenAI and Anthropic reach at least 1 % of its market value
    or last valuation, sorted by that ratio. Bars stand on a logarithmic axis from 0.01 to 10 and take the color of
    the seller's layer; their fill is that of the part holding most of the promise (``csai.svg.nature_style``), hollow
    when nothing firm holds most of it.
    The right column gives "promised / value" in billions of US dollars.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    ex = pd.read_csv(TAB / "exposure_sellers_H1.csv", index_col=0)
    # sellers whose promises from the two labs reach 1 % of their value, the most exposed first
    ex = ex[ex.labs_over_value_mid >= 0.01].sort_values("labs_over_value_mid", ascending=False)
    nd = nodes()
    cf = current_flows(1.0)
    cf = cf[cf.kind == "purchase"]      # the labs' purchase promises, for the nature of each bar
    row_h, top = 28, 60
    H = top + row_h * len(ex) + 96
    s = S.Svg(W, H, tr("exposition.title", lang), tr("exposition.desc", lang), lang)
    x0, x1 = 140, 425
    lo, hi = math.log10(0.01), math.log10(10)  # logarithmic axis from 0.01 to 10
    # ratio to x in user units; a ratio under 0.01 is drawn at the axis' left end
    X = lambda v: x0 + (x1 - x0) * (math.log10(max(v, 0.01)) - lo) / (hi - lo)
    for v in (0.01, 0.1, 1, 10):
        s.line(X(v), top - 8, X(v), top + row_h * len(ex) - 6, stroke=S.RULE_SOFT, sw=0.8)
    s.text(x1 + 12, top - 14, tr("exposition.ratio_head", lang), size=SMALL)
    col = col_size([(i, name(i, lang, nd)) for i in ex.index], 26)   # one size for the column of sellers
    for n, (i, r) in enumerate(ex.iterrows()):
        y = top + n * row_h
        c = S.LAYER_COLOR[r.layer]
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 28, 26, anchor="end", col=col)
        # on a logarithmic axis a bar cannot be split: it takes the style of the part that holds most of the promise
        # (solid paid, light committed, hollow when nothing firm holds most of it, a ceiling « up to » for instance)
        pp = parts_of(cf[cf.source.isin(LABS_CHAIN) & (cf.target == i)])
        assert abs(pp["total"] - r.inflow_labs_mid) < 1e-6, (i, pp["total"], r.inflow_labs_mid)
        st = S.nature_style(S.dominant(pp), c)
        s.rect(X(0.01), y + 2, X(r.labs_over_value_mid) - X(0.01), 17, fill=st["fill"], stroke=c, sw=1.1)
        rv = r.labs_over_value_mid
        # more decimals for small ratios, so that each one keeps two significant figures
        txt = "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1)
        s.text(x1 + 12, y + 15, txt, size=SMALL, role="mono")
        s.text(616, y + 15, f"{fmt(r.inflow_labs_mid, lang, 0 if r.inflow_labs_mid >= 10 else 1, mostly_estimated(pp))} / {fmt(r.value_bn_usd, lang, 0 if r.value_bn_usd >= 10 else 1)}",
               size=SMALL, role="mono", anchor="end")
    yb = top + row_h * len(ex) - 2
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    # tick labels in the language's number format: "0,01" in French, "0.01" in English
    for v, lab in ((0.01, fmt(0.01, lang, 2)), (0.1, fmt(0.1, lang, 1)), (1, "1"), (10, "10")):
        s.text(X(v), yb + 16, lab, size=SMALL, role="mono", anchor="middle")
    s.text(616, top - 32, tr("exposition.value_head", lang), size=SMALL, anchor="end")
    s.text(616, top - 14, tr("common.bn", lang), size=SMALL, anchor="end")
    ly = yb + 40
    xx = 24
    # legend on one line: each entry is placed after the measured width of the previous one
    for lay in ("compute", "hardware", "models"):
        c = S.LAYER_COLOR[lay]
        s.rect(xx, ly - 10, 20, 12, fill=LIGHT[c], stroke=c, sw=1.1)
        s.text(xx + 26, ly, tr(f"common.layer.{lay}", lang), size=SMALL)
        xx += 26 + S.width(tr(f"common.layer.{lay}", lang), SMALL) + 22
    # the nature of the promises, in gray since the hue gives the layer: the fill of each bar is that of the part
    # that holds most of the promise
    ly = nature_legend(s, 24, ly + 24, lang, NEUTRAL, W - 48)
    ny = s.lines(24, ly + 26, S.wrap(tr("exposition.note", lang), W - 48, SMALL, "serif"), size=SMALL, role="serif")
    s.h = ny + 16
    return s


# =========================================================================== 6. public money, by type and by layer
# printed names of the public funds and vehicles, for their logos' titles
VEHICLE_NAMES = {"gic": "GIC", "temasek": "Temasek", "adia": "ADIA", "mgx": "MGX", "pif": "Public Investment Fund",
                 "prosperity7": "Prosperity7 (Aramco)", "bpifrance": "Bpifrance", "qia": "Qatar Investment Authority"}
# compute companies split in two columns: the renters, which rent out computing power, and the rest
RENTERS = ["oracle", "coreweave", "nebius", "nscale", "fluidstack", "crusoe"]
OTHER_COMPUTE = ["amazon", "microsoft", "google", "alibaba", "tencent", "softbank", "g42", "humain"]


def logo_row(s: S.Svg, ids: list[str], x: float, yc: float, wmax: float, hmax: float, nd: pd.DataFrame, lang: str,
             justify: str = "start", size: float | None = None) -> float:
    """Add a row of logos at equal visual weight and even rhythm (csai.marks.row) to the figure.

    The band has width ``wmax`` and height ``hmax`` and is centered on ``yc``.

    Parameters
    ----------
    s : S.Svg
        The figure to draw on.
    ids : list[str]
        Identifiers of the actors, from left to right.
    x : float
        Left edge of the band, in user units.
    yc : float
        Vertical center of the band, in user units.
    wmax : float
        Width of the band, in user units.
    hmax : float
        Height of the band, in user units.
    nd : pd.DataFrame
        The nodes, used to name each logo for screen readers.
    lang : str
        ``"fr"`` or ``"en"``.
    justify : str, optional
        ``"center"`` centers the row in the band; anything else packs it to the left. Default ``"start"``.
    size : float, optional
        A size shared with other rows. Default None computes the row's own.

    Returns
    -------
    float
        The x of the last ink's right edge, in user units.
    """
    mks, end = S.logo_row(ids, (x, yc - hmax / 2, wmax, hmax), [name(i, lang, nd) for i in ids], justify, size=size)
    for mk in mks:
        s.add(mk)
    return end


def priced_count(n: int, k: int, lang: str) -> str:
    """Say how many of a cell's n flows carry an amount, in words when it is all or none of them.

    Parameters
    ----------
    n : int
        Number of flows in the cell.
    k : int
        Number of those flows with a published amount.
    lang : str
        ``"fr"`` or ``"en"``; French agrees "chiffré" in number.

    Returns
    -------
    str
        "priced" when every flow is, "none priced" when none is, else "k priced" (or their French forms).
    """
    # the _one and _many texts differ in French only ("chiffré", "chiffrés")
    if k == n:
        return tr("etats.priced_all_many" if n > 1 else "etats.priced_all_one", lang)
    if k == 0:
        return tr("etats.priced_none", lang)
    return tr("etats.priced_some_many" if k > 1 else "etats.priced_some_one", lang, k=k)


# the table of the paying states keeps two columns of at most ten rows
MAX_STATES = 20


def paid_total(v: float, lang: str) -> str:
    """Write a country's public money in the table of the paying states.

    Parameters
    ----------
    v : float
        The total, in billions of US dollars; 0 when none of the country's flows has a published amount.
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    str
        The total, with one decimal below 10; ``"<0.1"`` for an amount that one decimal would write 0.0; an en dash for 0.
    """
    if v <= 0:
        return "–"
    if v < 0.05:
        return "<" + fmt(0.1, lang, 1)
    return fmt(v, lang, 0 if v >= 10 else 1)


def etats_foot(totals: pd.Series, lang: str) -> str:
    """Write the note under the table of the paying states: the dash, when a row shows one, then the logos.

    Parameters
    ----------
    totals : pandas.Series
        The totals the table prints, in billions of US dollars.
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    str
        The note.
    """
    dash = [tr("etats.foot_dash", lang)] if (totals <= 0).any() else []
    return " ".join([*dash, tr("etats.foot", lang)])


def fig_etats(lang: str) -> S.Svg:
    """Draw figure 6, public money by kind and by layer, then who pays, country by country.

    A grid crosses five kinds of public money (rows) with six columns: hardware, other compute, compute renters
    (framed in dashed red), models, uses and the recipients outside the dataset. Each cell holds a disc whose area is proportional to the
    current amount (stock plus one year of yearly flows, in billions of US dollars), its number of flows and how many
    carry an amount. Below come the logos of the two compute columns, then a two-column table of the countries that
    pay: flag, name, logos of their public funds and vehicles, current amount. China's purchases are not public money
    and stay out of that table. Japan's tranche for SB Energy is netted out, being inside its 550 billion pledge.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.

    Raises
    ------
    AssertionError
        When the vehicles' logos of a country reach into its amount column.
    """
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    nd = nodes()
    # current money paid out by states (a company paying a state, entreprise_vers_pays, is not public money)
    fs = fs[fs.current & (fs.direction != "entreprise_vers_pays")].copy()
    # column of each flow: the receiving company's layer; a receiver outside the nodes is a state or a public
    # project; the renters get their own column
    fs["col"] = fs.company.map(nd.layer).fillna("public")
    fs.loc[fs.company.isin(RENTERS), "col"] = "renters"
    # amount: stock plus one year of yearly money, billions of US dollars; a missing part counts as zero, so a flow
    # that publishes only one of the two still reaches the sums
    fs["v"] = fs.stock_mid.fillna(0) + fs.yearly_mid.fillna(0)
    types = ["subsidy", "public_purchase", "equity_or_commitment", "portfolio", "national_purchases"]
    # the row labels, one or two lines each, are the etats.kind texts of i18n.yaml
    TC = {"subsidy": PURPLE, "public_purchase": BLUE, "equity_or_commitment": ORANGE, "portfolio": BROWN,
          "national_purchases": TURQUOISE}
    cols = ["hardware", "compute", "renters", "models", "uses", "public"]
    # a fund (finance layer) gets its column only when a state pays one, before the column of the recipients outside the dataset
    if (fs.col == "finance").any():
        cols.insert(-1, "finance")
    # the column heads, one or two lines each, are the etats.column texts of i18n.yaml
    x0, cw = 172, 444 / len(cols)       # x of the first column and column width: six columns of 74 fill 444
    top, rh = 96, 88                    # y of the first row and row height
    H = top + rh * len(types) + 78
    s = S.Svg(W, H, tr("etats.title", lang), tr("etats.desc", lang), lang)
    vmax = float(fs.groupby(["money_type", "col"]).v.sum().max())  # the largest cell gets the largest disc
    rmax = 20.0                         # radius of that disc, in user units
    j_r = cols.index("renters")
    # dashed red frame around the renters' column, the one the text discusses
    s.rect(x0 + cw * j_r + 3, top - 62, cw - 6, rh * len(types) + 60, fill="none", stroke=RED, sw=1.2, rx=4,
           extra='stroke-dasharray="5 3"')
    for j, c in enumerate(cols):
        cx = x0 + cw * j + cw / 2
        s.lines(cx, top - 44, tr(f"etats.column.{c}", lang), size=SMALL, bold=True, anchor="middle", lead=1.15)
    for i, ty in enumerate(types):
        y = top + i * rh
        if i:
            s.line(24, y - 4, 616, y - 4, stroke=S.RULE_SOFT, sw=0.8)
        rows = tr(f"etats.kind.{ty}", lang)
        s.lines(x0 - 10, y + rh / 2 - (len(rows) - 1) * 8 + 2, rows, size=LABEL, anchor="end", lead=1.15)
        for j, c in enumerate(cols):
            g = fs[(fs.money_type == ty) & (fs.col == c)]
            if g.empty:
                continue
            # disc center; the number of flows and the priced count go at the bottom of the cell
            cx, cy = x0 + cw * j + cw / 2, y + 32       # room above the largest disc for its label
            tot = g.v.sum()
            if tot > 0:
                # area proportional to the amount, so the radius grows as its square root; never under 2.5
                r = max(2.5, rmax * math.sqrt(tot / vmax))
                s.circle(cx, cy, r, fill=LIGHT[TC[ty]], stroke=TC[ty], sw=1.1)
                lab = money(tot, lang, 0 if tot >= 10 or tot < 1 else 1)   # millions without a decimal
                s.text(cx, cy - r - 5, lab, size=12.5, role="mono", anchor="middle")   # above, as in every cell
            n, k = len(g), int(g.disclosed.sum())
            s.text(cx, y + rh - 22, tr("etats.flows_many" if n > 1 else "etats.flows_one", lang, n=n), size=12.5,
                   anchor="middle")
            s.text(cx, y + rh - 8, priced_count(n, k, lang), size=12.5, anchor="middle")
    yb = top + rh * len(types)
    note = tr("etats.note", lang)
    ny = s.lines(24, yb + 26, S.wrap(note, 592, SMALL, "serif"), size=SMALL, role="serif")
    # who sits in the two compute columns: their logos, not their names
    groups = [(tr("etats.renters", lang), RENTERS), (tr("etats.other_compute", lang), OTHER_COMPUTE)]
    lab_w = max(S.width(g[0], SMALL, "serif") for g in groups) + 10    # logos start after the longer label
    row_sz = min(S.row_size(g[1], (0, 0, 616 - 24 - lab_w, 16)) for g in groups)   # one size for both rows
    for k, (lab, ids) in enumerate(groups):
        gy = ny + 26 + k * 24           # baseline of the row
        s.text(24, gy, lab, size=SMALL, role="serif")
        # the logos' band is centered on the capitals of the label
        logo_row(s, ids, 24 + lab_w, gy - SMALL * S.CAP / 2, 616 - 24 - lab_w, 16, nodes(), lang, size=row_sz)
    ny += 26 + 24 * (len(groups) - 1)
    # who pays: each country's flag, its public vehicles' logos, its current public money
    al = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    al = al[al.current & (al.money_type != "national_purchases") & (al.direction != "entreprise_vers_pays")].copy()
    # here an undisclosed amount counts as zero, so a country with only such flows totals 0 and shows "–"
    al["v"] = al.stock_mid.fillna(0) + al.yearly_mid.fillna(0)
    al = net_of_tranches(al, "v")                     # Japan's tranche for SB Energy is inside its $550 bn pledge
    byc = al.groupby("country").agg(v=("v", "sum"), n=("flow_id", "size"),
                                    label=(f"country_{lang}", "first")).sort_values(["v", "n"], ascending=False)
    # each country's vehicles, in order of first appearance and without repeats
    veh = al.groupby("country").vehicle.agg(lambda x: list(dict.fromkeys(x)))
    # beyond MAX_STATES countries the smallest are summed on one last row, so the table keeps its two columns
    if len(byc) > MAX_STATES:
        rest = byc.iloc[MAX_STATES - 1:]
        byc = byc.iloc[:MAX_STATES - 1].copy()
        byc.loc["_others"] = [rest.v.sum(), rest.n.sum(), tr("etats.others", lang, n=len(rest))]
        veh["_others"] = []
    py = ny + 34
    s.text(24, py, tr("etats.who_pays", lang), size=SMALL, bold=True)
    s.text(616, py, tr("common.bn", lang), size=SMALL, anchor="end")
    cellw, ch, fh = 300, 24, 12.0       # cell width, row height, flag height
    rows_n = (len(byc) + 1) // 2        # two columns: the first one takes the extra row when the count is odd
    for k, (c, r) in enumerate(byc.iterrows()):
        # countries fill the left column top to bottom, then the right one
        cx = 24 + (k // rows_n) * (cellw + 4)
        cy = py + 12 + (k % rows_n) * ch
        if k % rows_n:
            s.line(cx, cy, cx + cellw - 12, cy, stroke=S.RULE_SOFT, sw=0.6)
        # a joint project shows both flags; the row of the smaller countries shows none
        flags = c.split("_") if c == "france_emirats" else [] if c == "_others" else [c]
        fx = cx + 50 - sum(fh * S.flag_ratio(f) for f in flags) - 3 * (len(flags) - 1)   # flags flush right
        for f in flags:
            # the flag's width plus a 3-unit gap
            fx += s.flag(f, fx, cy + 6, fh, tr("etats.flag", lang, country=r.label)) + 3
        tx = cx + 54                          # names aligned, whatever the flags' proportions
        # a short name where i18n.yaml gives one (etats.short), else the country's name from the data
        short = tr(f"etats.short.{c}", lang) if has(f"etats.short.{c}") else r.label
        # a name too long for its cell is cut with an ellipsis: the amount's column stays free
        while S.width(short, SMALL) > cx + cellw - 12 - 32 - 6 - tx and len(short) > 4:
            short = short[:-2].rstrip() + "…"
        s.text(tx if flags else cx, cy + 16.5, short, size=SMALL)
        lx = tx + S.width(short, SMALL) + 8
        room = cx + cellw - 12 - 32 - 6       # the logos stop before the amount's column
        hidden = 0
        for v_ in veh[c]:
            if lx + 60 > room:                # no room for one more logo: count it instead
                hidden += v_ != c and S.has_logo(v_)
                continue
            # a vehicle named after its own country is the state itself: no logo for it
            if v_ != c and S.has_logo(v_):
                # a fund's logo ranks below its country's name: a smaller shared size than a row label's
                fsz, ffl = S.text_size(SMALL, emblem=1.6)        # 1.6 cap heights instead of 2.3
                lx += s.logo(v_, lx, cy + 16.5 - SMALL * S.CAP / 2 - fsz / 2, 60, fsz, VEHICLE_NAMES.get(v_, v_),
                             size=fsz, min_height=ffl) + 6
        if hidden:
            s.text(lx, cy + 16.5, f"+{hidden}", size=SMALL, fill=S.NEUTRAL)
            lx += S.width(f"+{hidden}", SMALL) + 6
        assert lx - 6 < cx + cellw - 12 - 32, (c, lx)  # the logos never reach the amount
        s.text(cx + cellw - 12, cy + 16.5, paid_total(r.v, lang), size=SMALL, role="mono", anchor="end")
    s.h = py + 12 + rows_n * ch + 26    # the figure ends under the table and its one-line note
    s.text(24, s.h - 10, etats_foot(byc.v, lang), size=12.5, role="serif")
    return s


# =========================================================================== 7. two bubbles, two paths of the loss
# the three columns: color and year. In i18n.yaml, bulles.kind.y<year> names the kind of bubble, bulles.rows the
# four box headings and bulles.text.y<year> the four box texts of the column, in the order of bulles.rows.
BUB_COLS = [(BLUE, "2000"), (PURPLE, "2008"), (ORANGE, "2026")]


def fig_bulles(lang: str) -> S.Svg:
    """Draw figure 7, two bubbles and two paths of the loss, and where AI stands.

    Three columns (2000, the industrial bubble; 2008, the financial bubble; AI in 2026) of four boxes each, linked
    by arrows: who finances, who bears the loss, how the loss spreads, what remains. The texts (``bulles.text`` of
    i18n.yaml) are wrapped with the real font; each row of boxes is as tall as its longest text.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    x0, gap, n = 18, 12, len(BUB_COLS)
    cw = (W - 2 * x0 - gap * (n - 1)) / n       # three equal columns across the width, 12 units apart
    pad, lead, size = 9, 16.0, 13.0             # inner padding, distance between baselines, font size
    lab_h = 20                                  # height of a box's bold heading
    texts = [tr(f"bulles.text.y{year}", lang) for _, year in BUB_COLS]    # texts[column][row]
    wrapped = [[S.wrap(texts[c][r], cw - 2 * pad, size, "serif") for r in range(4)] for c in range(n)]
    # every box of one row is as tall as the row's longest text, so the three columns stay aligned
    row_h = [lab_h + pad + max(len(wrapped[c][r]) for c in range(n)) * lead + 2 for r in range(4)]
    head_h, arrow = 52, 22                      # height of the year box, and of the gap holding an arrow
    top = 14
    H = top + head_h + 10 + sum(row_h) + arrow * 3 + 16
    s = S.Svg(W, H, tr("bulles.title", lang), tr("bulles.desc", lang), lang)
    heads = tr("bulles.rows", lang)             # the four box headings
    for c, (col, year) in enumerate(BUB_COLS):
        cx = x0 + c * (cw + gap)
        kind = tr(f"bulles.kind.y{year}", lang)
        s.rect(cx, top, cw, head_h, fill="#FFFFFF", stroke=col, sw=2.6, rx=6)
        s.text(cx + cw / 2, top + 22, year, size=17, bold=True, anchor="middle")
        s.text(cx + cw / 2, top + 41, kind, size=LABEL, anchor="middle")
        y = top + head_h + 10
        for r in range(4):
            if r:
                # an arrow down from the previous box into this one
                s.line(cx + cw / 2, y - arrow + 2, cx + cw / 2, y - 7, stroke=col, sw=1.6)
                s.add(S.arrow_head(cx + cw / 2, y - 1, math.pi / 2, 9, col))
            s.rect(cx, y, cw, row_h[r], fill=LIGHT[col], stroke=col, sw=1.1, rx=5)
            s.text(cx + pad, y + 17, heads[r], size=SMALL, bold=True)
            # lines() takes the lead in multiples of the font size
            s.lines(cx + pad, y + lab_h + pad + 8, wrapped[c][r], size=size, lead=lead / size, role="serif")
            y += row_h[r] + arrow
    return s

# =========================================================================== 8. who borrows for AI, how much, from whom
# kinds of lender, in the order the bars stack them from the left
LENDER_TYPES = ["bond_market", "bank", "private_credit", "supplier", "undisclosed"]
LENDER_COL = {"bond_market": BLUE, "bank": PURPLE, "private_credit": ORANGE, "supplier": BROWN, "undisclosed": NEUTRAL}
DEBT_LENDER_COL = LENDER_COL | {"lessor": "#626f35", "public": TURQUOISE}
# their legend labels are the common.lender_type texts of i18n.yaml
# lenders the sources name, whose logo may stand for them in the strip under the bars
NAMED_LENDERS = ["jpmorgan", "pimco", "goldman_sachs", "citi", "valor", "macquarie", "morgan_stanley", "mufg",
                 "blackstone", "brookfield"]


def debt_name(i: str, lang: str, nd: pd.DataFrame) -> str:
    """Return the name of a borrower as the debt figure prints it.

    The figure's own wording comes first (the ``dette.names`` texts of i18n.yaml, such as "SoftBank"), then
    ``name()``.

    Parameters
    ----------
    i : str
        Identifier of the borrower, as in ``data/nodes.csv``.
    lang : str
        ``"fr"`` or ``"en"``.
    nd : pd.DataFrame
        The nodes, as ``nodes()`` returns them.

    Returns
    -------
    str
        The printed name.
    """
    if has(f"dette.names.{i}"):
        return tr(f"dette.names.{i}", lang)
    return name(i, lang, nd)


def debt_rows() -> pd.DataFrame:
    """Return the AI-linked debt owed today, the headline "mid" reading of csai.debt.

    Only the counted rows whose link to AI is direct or of the AI era are kept.

    Returns
    -------
    pd.DataFrame
        The debt instruments of ``results/debt/instruments.csv``, amounts in billions of US dollars.
    """
    d = pd.read_csv(DEBT_CLEAN / "instruments.csv")
    # counted: not a duplicate of another row; direct or ai_era: the debt finances AI, not older business
    return d[d.counted & d.ai_link.isin(["direct", "ai_era"])]


def logo_entry(nid: str, label: str, anchor: str = "end") -> tuple[str, str | None]:
    """Pair an actor's id with the name to write beside its logo, if any.

    A square emblem alone does not read as a name: at the end of a column (``anchor="end"``), an emblem whose ink is
    less than 1.5 times as wide as tall gets its name drawn in front of it, and the pair is sized as one logo
    (svg.logo_source).

    Parameters
    ----------
    nid : str
        Identifier of the actor, as in ``data/nodes.csv``.
    label : str
        The actor's printed name.
    anchor : str, optional
        Alignment of the logo in its slot: ``"start"``, ``"middle"`` or ``"end"``. Default ``"end"``.

    Returns
    -------
    tuple[str, str or None]
        The id, and the name to write in front of the emblem or None.
    """
    # an ink box less than 1.5 times as wide as tall is an emblem rather than a wordmark
    return nid, (label if anchor == "end" and S.logo_ratio(nid) < 1.5 else None)


def col_size(items: list[tuple[str, str]], h: float, anchor: str = "end",
             *, max_width: float | None = None) -> float:
    """Return the shared size of a column of logos facing bars (svg.column_size), each in a slot of height h.

    Actors without a logo are left out of the computation.

    Parameters
    ----------
    items : list[tuple[str, str]]
        One (actor id, printed name) pair per row of the column.
    h : float
        Height of each slot, in user units.
    anchor : str, optional
        Alignment of the logos in their slots; ``"end"`` lets an emblem carry its name (see ``logo_entry``).
        Default ``"end"``.
    max_width : float, optional
        Width available to every logo.

    Returns
    -------
    float
        The shared size.
    """
    return S.column_size([logo_entry(i, lab, anchor) for i, lab in items if S.has_logo(i)], h, max_width=max_width)


def logo_or_name(s: S.Svg, nid: str, label: str, x: float, y: float, w: float, h: float, anchor="end",
                 size=LABEL, col: float | None = None) -> None:
    """Draw the actor's logo in the slot when it exists, else its name in text; the name is the logo's ``<title>``.

    ``col``: the shared size of a column of logos facing bars (col_size); without it, the size of a logo set in a
    line of text of ``size`` (svg.text_size). Either way the logos of one column weigh alike.

    Parameters
    ----------
    s : S.Svg
        The figure to draw on.
    nid : str
        Identifier of the actor, as in ``data/nodes.csv``.
    label : str
        The actor's printed name.
    x : float
        Left edge of the slot, in user units.
    y : float
        Top edge of the slot, in user units.
    w : float
        Width of the slot, in user units.
    h : float
        Height of the slot, in user units.
    anchor : str, optional
        Aligns the logo or the name to the slot's ``"start"``, ``"middle"`` or ``"end"``. Default ``"end"``.
    size : float, optional
        Font size of the name, and of the text the logo stands beside, in user units. Default LABEL = 14.
    col : float, optional
        The shared size of the column. Default None uses the text size instead.
    """
    if S.has_logo(nid):
        # in a column, no floor height: the column size alone decides; beside text, a wordmark keeps a floor
        sz, floor = (col, 0.0) if col else S.text_size(size)
        _, named = logo_entry(nid, label, anchor)
        s.logo(nid, x, y, w, h, label, anchor=anchor, size=sz, min_height=floor, named=named)
    else:
        tx = x + w if anchor == "end" else x + w / 2 if anchor == "middle" else x
        # baseline 0.35 em below the slot's middle centers the capitals and lowercase letters by eye
        s.text(tx, y + h / 2 + size * 0.35, label, size=size, anchor=anchor)


def debt_total(tot: dict, sh: dict, lang: str) -> list[str]:
    """Return the two lines of the debt figure's total: the amount, its range, and three shares.

    Parameters
    ----------
    tot : dict
        The ``low``, ``mid`` and ``high`` totals of the AI-linked debt, billions of US dollars
        (``totals.ai_debt`` of ``results/debt.json``).
    sh : dict
        The mid shares of ``results/debt.json`` (``shares_mid``): by lender type, secured on chips or data
        centers, off the balance sheet.
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    list[str]
        The two lines; the phone figure joins them with a space.
    """
    return tr("dette.total", lang, mid=money(tot["mid"], lang), low=money(tot["low"], lang),
              high=money(tot["high"], lang), bond=pct(sh["by_lender_type"]["bond_market"], lang),
              secured=pct(sh["gpu_or_data_center"], lang), off_balance=pct(sh["off_balance"], lang))


def debt_note(ab: pd.DataFrame, lang: str, nd: pd.DataFrame) -> str:
    """Return the note on the labs' borrowing: Anthropic and OpenAI borrow through vehicles, not in their own name.

    Parameters
    ----------
    ab : pd.DataFrame
        Every borrower of ``results/tables/debt_by_borrower.csv``, indexed by ``final_borrower``; the note reads
        Anthropic's mid debt and both labs' undrawn lines.
    lang : str
        ``"fr"`` or ``"en"``.
    nd : pd.DataFrame
        The nodes, used to name the labs.

    Returns
    -------
    str
        The note, one paragraph.
    """
    return tr("dette.note", lang, anthropic=name("anthropic", lang, nd), openai=name("openai", lang, nd),
              anthropic_debt=money(ab.loc["anthropic", "debt_mid"], lang),
              anthropic_undrawn=money(ab.loc["anthropic", "undrawn_high"], lang),
              openai_undrawn=money(ab.loc["openai", "undrawn_high"], lang))


def debt_amount(bn: float, lang: str) -> str:
    """Display positive debts in compact notation (millions/billions/trillions)."""
    if bn == 0:
        return "0"
    if bn < 0.001:
        return "<1M$" if lang == "fr" else "<$1M"
    return S.money_compact(bn, lang)


def debt_scale(bb: pd.DataFrame, x0: float, x1: float) -> tuple[Callable[[float], float], list[float]]:
    """Fit the positive debt readings to a log axis, with zero just to its left."""
    bounds = bb[["debt_low", "debt_mid", "debt_high"]]
    lo = math.floor(math.log10(bounds.where(bounds > 0).min().min()))
    hi = max(lo + 1, math.ceil(2 * math.log10(bounds.max().max())) / 2)

    def position(bn: float) -> float:
        return x0 - 20 if bn == 0 else x0 + (x1 - x0) * (math.log10(bn) - lo) / (hi - lo)

    return position, [10.0**p for p in range(lo, math.floor(hi) + 1)]


def debt_grid(s: S.Svg, position: Callable[[float], float], ticks: list[float],
              y0: float, y1: float, lang: str) -> None:
    """Draw the log scale and label the separate zero reference."""
    for bn in [0.0, *ticks]:
        x = position(bn)
        s.line(x, y0, x, y1, stroke=S.RULE_SOFT, sw=0.8)
        tick = "0" if bn == 0 else S.money_compact(bn, lang)
        s.text(x, y0 - 5, tick, size=10, role="mono", anchor="middle")


def debt_interval(s: S.Svg, position: Callable[[float], float], ticks: list[float],
                  y: float, low: float, mid: float, high: float) -> None:
    """Draw the low-to-high range and its central reading on the log scale."""
    a, b = position(low), position(high)
    start = position(ticks[0]) if low == 0 else a
    if low == 0:
        s.line(a, y, start, y, sw=0.9, dash="2 2")
    s.line(start, y, b, y, sw=1.1)
    s.line(a, y - 4, a, y + 4, sw=1.1)
    s.line(b, y - 4, b, y + 4, sw=1.1)
    s.circle(position(mid), y, 3.2, fill=INK, stroke="#fff", sw=0.6)


def debt_mix(s: S.Svg, amounts: pd.Series, total: float, x: float, y: float, width: float) -> None:
    """Show the lender mix as shares of the central debt reading."""
    for kind, colour in DEBT_LENDER_COL.items():
        part = width * amounts.get(kind, 0.0) / total
        if part > 0:
            s.rect(x, y - 4, part, 8, fill=colour)
            x += part


def debt_legend(s: S.Svg, left: float, right: float, lang: str) -> float:
    """Draw the lender key, wrapping it to the space available."""
    y = 20
    heading = tr("dette.lender_head", lang)
    s.text(left, y, heading, size=SMALL, bold=True)
    x = left + S.width(heading, SMALL, "sans", True) + 10
    for kind, colour in DEBT_LENDER_COL.items():
        label = tr(f"common.lender_type.{kind}", lang)
        item_width = 23 + S.width(label, SMALL)
        if x + item_width > right:
            x, y = left, y + 20
        s.rect(x, y - 10, 18, 11, fill=colour)
        s.text(x + 23, y, label, size=SMALL)
        x += item_width + 14
    return y


def fig_dette(lang: str) -> S.Svg:
    """Draw figure 8, who borrows for AI, how much, and from whom.

    One row per final borrower, sorted by its AI-linked debt (mid reading). The log axis shows the debt range
    and its central reading, and a separate bar shows the shares by lender type. Three columns give the amount, the
    share secured on chips or data centers and the share off the balance sheet. A total, a note on the labs'
    borrowing through vehicles, and a strip of the lenders the sources name, with their amounts, close the figure.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.

    Raises
    ------
    AssertionError
        When the bars rebuilt from the debt rows do not add up to the published reading.
    """
    bb = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    dj = json.loads((RES / "debt.json").read_text())
    m = debt_rows()
    # debt per borrower and per kind of lender (a table borrower x lender type), billions of US dollars
    by_type = m.groupby(["final_borrower", "lender_type"]).bn_mid.sum().unstack(fill_value=0.0)
    # debt secured on chips or data centers, per borrower
    secured = m[m.collateral.isin(["gpu", "data_center"])].groupby("final_borrower").bn_mid.sum()
    bb = bb[bb.debt_mid > 0].sort_values("debt_mid", ascending=False)  # borrowers with debt, the largest first
    # the bars are rebuilt from the rows; they must add up to the published reading
    assert np.allclose(by_type.reindex(columns=DEBT_LENDER_COL, fill_value=0).sum(axis=1).reindex(bb.index),
                       bb.debt_mid, atol=1e-6)
    nd = nodes()
    nm = lambda i: debt_name(i, lang, nd)
    row_h = 32
    # the lenders named by the sources, by amount lent, largest first
    lt = pd.read_csv(TAB / "debt_by_lender.csv")
    lt = lt[lt.lender_id.isin(NAMED_LENDERS)].groupby("lender_id", sort=False).bn_mid.sum().sort_values(ascending=False)
    s = S.Svg(W, 100, tr("dette.title", lang), tr("dette.desc", lang), lang)
    x0, x1 = 145, 327
    mix_x, mix_w = 348, 60
    position, ticks = debt_scale(bb, x0, x1)
    # legend: lender types, then the interval
    ly2 = debt_legend(s, 18, W - 18, lang) + 21
    top = ly2 + 75
    # the interval's legend: a horizontal line with a short vertical tick at each end
    s.line(18, ly2 - 4, 44, ly2 - 4, stroke=INK, sw=1.1)
    s.line(18, ly2 - 9, 18, ly2 + 1, stroke=INK, sw=1.1)
    s.line(44, ly2 - 9, 44, ly2 + 1, stroke=INK, sw=1.1)
    s.circle(31, ly2 - 4, 3.2, fill=INK, stroke="#fff", sw=0.6)
    s.lines(52, ly2, tr("dette.interval", lang), size=SMALL, lead=1.2)
    # column heads
    cA, cB, cC = 447, 520, 598
    hy = top - 16
    s.text(x0, hy - 15, tr("dette.scale", lang), size=SMALL)      # on the first line of the two-line heads
    s.text(mix_x + mix_w / 2, hy, tr("dette.mix", lang), size=SMALL, anchor="middle")
    s.text(cA, hy, tr("dette.central", lang), size=SMALL, anchor="middle")
    s.lines(cB, hy - 15, tr("dette.secured_head", lang), size=SMALL, anchor="middle", lead=1.1)
    s.lines(cC, hy - 15, tr("dette.off_balance_head", lang), size=SMALL, anchor="middle", lead=1.1)
    yb = top + row_h * len(bb) - 2
    debt_grid(s, position, ticks, top - 4, yb, lang)
    dash = "–"                          # an en dash, the same in every language
    logo_w = 94
    col = col_size([(i, nm(i)) for i in bb.index], 28, max_width=logo_w)
    for n, (i, r) in enumerate(bb.iterrows()):
        y = top + n * row_h
        logo_or_name(s, i, nm(i), 18, y - 2, logo_w, 28, anchor="end", col=col)
        debt_interval(s, position, ticks, y + 12, r.debt_low, r.debt_mid, r.debt_high)
        debt_mix(s, by_type.loc[i], r.debt_mid, mix_x, y + 12, mix_w)
        s.text(cA, y + 16, debt_amount(r.debt_mid, lang), size=12, role="mono", anchor="middle")
        sec = secured.get(i, 0.0) / r.debt_mid
        off = r.off_balance_mid / r.debt_mid
        # a share under 0.5 % would print as 0 %: an en dash is written instead
        s.text(cB, y + 16, pct(sec, lang) if sec > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        s.text(cC, y + 16, pct(off, lang) if off > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
    tot, sh = dj["totals"]["ai_debt"], dj["shares_mid"]        # totals (low, mid, high) and shares, results/debt.json
    ty = yb + 28
    tot_txt = debt_total(tot, sh, lang)
    s.lines(18, ty, tot_txt, size=LABEL, role="serif")
    ab = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    note = debt_note(ab, lang, nd)
    ny = s.lines(18, ty + 40, S.wrap(note, 604, SMALL, "serif"), size=SMALL, role="serif")
    # the named lenders, by amount lent (logo when one exists, else the name)
    sy = ny + 30
    s.text(18, sy, tr("dette.lenders_head", lang), size=SMALL, bold=True)
    labels = pd.read_csv(TAB / "debt_by_lender.csv").drop_duplicates("lender_id").set_index("lender_id").lender_label
    labels = labels.str.replace(" Asset Management", "", regex=False)    # shorter names for narrow cells
    yy, cellw = sy + 12, 120    # five cells of 120 units per row
    lcol = col_size([(i, labels[i]) for i in lt.index], 30, "start", max_width=cellw - 30)
    for k, (i, v) in enumerate(lt.items()):
        cx = 18 + (k % 5) * cellw       # left to right, then the next row, 50 units lower
        cy = yy + (k // 5) * 50
        logo_or_name(s, i, labels[i], cx, cy, cellw - 30, 30, anchor="start", size=SMALL, col=lcol)
        s.text(cx, cy + 42, debt_amount(v, lang), size=12.5, role="mono")
    s.h = yy + 50 * ((len(lt) + 4) // 5) + 4    # number of lender rows, rounded up
    return s


# =========================================================================== 9. if a lab stopped paying
CHAIN_LAB = "openai"
CHAIN_MIN = 4.0           # sellers promised at least this much (bn USD, one year of yearly contracts)


def anchors() -> pd.Series:
    """Read the external anchors (revenues, bonds, GDP figures) from ``data/external_anchors.csv``.

    Returns
    -------
    pd.Series
        The values, indexed by their key, as floats.
    """
    return pd.read_csv(DATA_CLEAN / "external_anchors.csv").set_index("key").value.astype(float)


def chain_rows(lab: str = CHAIN_LAB) -> pd.DataFrame:
    """Return the sellers a lab promises at least CHAIN_MIN to, with their AI-linked debt split by lender.

    The debt is the mid reading, in billions of US dollars, one column ``debt_<lender type>`` per type of lender and
    their sum in ``debt_mid``.

    Parameters
    ----------
    lab : str, optional
        Identifier of the lab. Default CHAIN_LAB, ``"openai"``.

    Returns
    -------
    pd.DataFrame
        One row per seller, indexed by its id, from ``results/tables/lab_chain_H1.csv`` plus the debt columns.

    Raises
    ------
    AssertionError
        When the debt rebuilt from the instruments does not match ``debt_by_borrower.csv``.
    """
    ch = pd.read_csv(TAB / "lab_chain_H1.csv")
    ch = ch[(ch.lab == lab) & (ch.promised_mid >= CHAIN_MIN)].set_index("seller")
    # each seller's AI-linked debt, one column per kind of lender (0 for a seller without debt)
    m = debt_rows()
    by_type = m.groupby(["final_borrower", "lender_type"]).bn_mid.sum().unstack(fill_value=0.0)
    for ty in LENDER_TYPES:
        ch["debt_" + ty] = by_type.get(ty, pd.Series(dtype=float)).reindex(ch.index).fillna(0.0)
    ch["debt_mid"] = ch[["debt_" + ty for ty in LENDER_TYPES]].sum(axis=1)
    # cross-check against the published table, to a millionth of a billion
    bb = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    assert np.allclose(ch.debt_mid, bb.debt_mid.reindex(ch.index).fillna(0.0), atol=1e-6)
    return ch


def chain_text(lang: str, ch: pd.DataFrame, nd: pd.DataFrame) -> dict:
    """Return the texts of figure 9, shared by the desktop and phone figures.

    These are the title, the description, the reading note and the last link (US growth), read from the ``chaine``
    section of i18n.yaml with the lab's name and the computed amounts filled in.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``.
    ch : pd.DataFrame
        The sellers, as ``chain_rows()`` returns them; the note reads Oracle's row.
    nd : pd.DataFrame
        The nodes, used to name the lab.

    Returns
    -------
    dict[str, object]
        The keys ``title``, ``desc``, ``heads`` (four column heads, two lines each), ``lender``, ``total``,
        ``gdp_head``, ``gdp_bar`` (two labels), ``note``, plus ``g`` (US GDP growth, in percent at an annual rate)
        and ``it`` (the contribution of IT equipment and software to it, in percentage points).
    """
    a = anchors()
    lab = name(CHAIN_LAB, lang, nd)
    # the lab's promises to every seller, including those under CHAIN_MIN left out of the rows
    tot = pd.read_csv(TAB / "lab_chain_H1.csv").query("lab == @CHAIN_LAB").promised_mid.sum()
    o = ch.loc["oracle"]                # the reading note takes Oracle as its example
    # contribution of information processing equipment (ipe) and software to US GDP growth, in percentage
    # points, third quarter of 2026
    it = a["us_ipe_contrib_q3_2026"] + a["us_software_contrib_q3_2026"]
    g = a["us_gdp_growth_q3_2026"]      # US GDP growth, percent at an annual rate
    bn = tr("common.bn", lang)
    d = {
        "title": tr("chaine.title", lang, lab=lab),
        "desc": tr("chaine.desc", lang, lab=lab),
        "heads": (tr("chaine.head_promised", lang, lab=lab, bn=bn), tr("chaine.head_share", lang, lab=lab),
                  tr("chaine.head_ratio", lang), tr("chaine.head_debt", lang, bn=bn)),
        "lender": tr("chaine.lender", lang),
        "total": tr("chaine.total", lang, amount=money(tot, lang)),
        "gdp_head": tr("chaine.gdp_head", lang),
        "gdp_bar": tuple(tr("chaine.gdp_bar", lang, growth=fmt(g, lang, 1), it=fmt(it, lang, 2),
                            share=pct(it / g, lang))),
        "note": tr("chaine.note", lang, lab=lab, promised=money(o.promised_mid, lang),
                   share=pct(o.share_of_seller_inflow, lang), ratio=fmt(o.promised_over_value, lang, 2),
                   debt=money(o.debt_mid, lang), date=study_date(lang)),
    }
    d["g"], d["it"] = g, it
    return d


def fig_chaine(lang: str) -> S.Svg:
    """Draw figure 9, if a lab stopped paying: who waits for its money and what each one already owes.

    The lab's node stands on the left; one band per seller runs from it to the seller's logo, as thick as the
    promise (the largest promise is 24 units thick). Each row gives the amount promised, the lab's share of what all
    buyers promise that seller, the promise over the seller's value, and the seller's AI-linked debt as a bar split by
    lender. A last band shows US GDP growth and the share of IT equipment and software in it. Amounts are in billions
    of US dollars.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    nd = nodes()
    ch = chain_rows()
    tx = chain_text(lang, ch, nd)
    cf = current_flows(1.0)
    cf = cf[cf.kind == "purchase"]      # the lab's purchase promises, for the parts of each ribbon
    row_h, top = 34, 98
    n = len(ch)
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)  # height 100 for now, set at the end
    # legend: lender types, as in the debt figure
    lx, ly = 18, 20
    s.text(lx, ly, tx["lender"], size=SMALL, bold=True)
    lx += S.width(tx["lender"], SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        lab = tr(f"common.lender_type.{ty}", lang)
        # the legend wraps to a new line when the next entry would pass the right margin
        if lx + 23 + S.width(lab, SMALL) > W - 18:
            lx, ly = 18, ly + 20
        s.rect(lx, ly - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(lx + 23, ly, lab, size=SMALL)
        lx += 23 + S.width(lab, SMALL) + 14
    # column heads
    xl0, xl1 = 236, 328                  # seller logos
    cA, cS, cR, xD = 376, 418, 484, 516  # amount (end), share (middle), ratio (middle), debt bar start
    hy = top - 30
    s.lines(cA, hy, tx["heads"][0], size=SMALL, anchor="end", lead=1.1)
    s.lines(cS, hy, tx["heads"][1], size=SMALL, anchor="middle", lead=1.1)
    s.lines(cR, hy, tx["heads"][2], size=SMALL, anchor="middle", lead=1.1)
    s.lines(xD, hy, tx["heads"][3], size=SMALL, lead=1.1)
    # the lab: logo over its node; bands from the node to each seller, as thick as the promise
    k = 24 / ch.promised_mid.max()     # user units per billion: the largest band is 24 units thick
    yc = top + row_h * n / 2 - row_h / 2 + 10  # the node is centered on the rows
    hn = ch.promised_mid.sum() * k      # the node is as tall as all the bands stacked
    xn = 104                            # left edge of the 7-unit-wide node
    s.rect(xn, yc - hn / 2, 7, hn, fill=S.LAYER_COLOR["models"])
    logo_or_name(s, CHAIN_LAB, name(CHAIN_LAB, lang, nd), 10, yc - 42, 90, 34, anchor="end",
                 col=col_size([(CHAIN_LAB, name(CHAIN_LAB, lang, nd))], 34))
    s.lines(59, yc + 14, S.wrap(tx["total"], 84, SMALL, "sans"), size=SMALL, anchor="middle")
    y0 = yc - hn / 2                    # where the next band leaves the node; bands stack from its top
    dmax = ch.debt_mid.max()
    sc = 78 / dmax                      # the largest debt bar is 78 units long
    col = col_size([(i, name(i, lang, nd)) for i in ch.index], 24, anchor="start")
    for j, (i, r) in enumerate(ch.iterrows()):
        y = top + j * row_h
        c = S.LAYER_COLOR[r.layer]
        t = max(r.promised_mid * k, 1.2)   # band thickness, never under 1.2 units
        ym = y + 10
        a0 = y0                                   # band edge at the node
        b0 = ym - t / 2                           # band edge at the seller
        xm = (xn + 7 + xl0 - 6) / 2
        # a ribbon: two cubic curves (control points at mid-distance xm, so each leaves and arrives horizontal)
        # joined by vertical edges at the seller and at the node; it is cut lengthwise into the parts of the promise
        # (paid, committed, open), each as thick as its share and drawn in its style
        pp = parts_of(cf[(cf.source == CHAIN_LAB) & (cf.target == i)])
        assert abs(pp["total"] - r.promised_mid) < 1e-6, (i, pp["total"], r.promised_mid)
        f0 = 0.0
        for part in S.NATURE_PARTS:
            f = pp[part] / pp["total"]
            if f <= 0:
                continue
            p0, p1 = a0 + f0 * t, a0 + (f0 + f) * t
            q0, q1 = b0 + f0 * t, b0 + (f0 + f) * t
            s.path(f"M{xn + 7:.2f},{p0:.2f} C{xm:.2f},{p0:.2f} {xm:.2f},{q0:.2f} {xl0 - 6:.2f},{q0:.2f} "
                   f"L{xl0 - 6:.2f},{q1:.2f} C{xm:.2f},{q1:.2f} {xm:.2f},{p1:.2f} {xn + 7:.2f},{p1:.2f} Z",
                   fill=S.nature_style(part, c)["fill"], stroke=c, sw=0.6)
            f0 += f
        y0 += t
        logo_or_name(s, i, name(i, lang, nd), xl0, y - 2, xl1 - xl0, 24, anchor="start", col=col)
        base = y + 15
        v = r.promised_mid
        s.text(cA, base, fmt(v, lang, 0 if v >= 10 else 1, mostly_estimated(pp)), size=SMALL, role="mono",
               anchor="end")
        s.text(cS, base, pct(r.share_of_seller_inflow, lang), size=SMALL, role="mono", anchor="middle")
        rv = r.promised_over_value
        s.text(cR, base, "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1), size=SMALL, role="mono",
               anchor="middle")
        xx = xD
        # stacked debt bar by kind of lender, then its total after the bar ("–" when the seller owes none)
        for ty in LENDER_TYPES:
            w = r["debt_" + ty] * sc
            if w > 0:
                s.rect(xx, y + 3, w, 15, fill=LENDER_COL[ty])
                xx += w
        dtxt = fmt(r.debt_mid, lang, 0 if r.debt_mid >= 10 else 1) if r.debt_mid > 0 else "–"
        s.text(xx + 5, base, dtxt, size=SMALL, role="mono")
    # the last link: US growth and the share of IT in it
    yb = top + row_h * n + 18
    s.line(18, yb - 14, W - 18, yb - 14, stroke=S.RULE_SOFT, sw=0.8)
    s.text(18, yb + 6, tx["gdp_head"], size=SMALL, bold=True)
    gw = W - 36
    gx = 18
    # the full width stands for all of US GDP growth; the brown part is the share of IT in it
    s.rect(gx, yb + 18, gw, 16, fill=LIGHT[NEUTRAL], stroke=NEUTRAL, sw=0.8)
    s.rect(gx, yb + 18, gw * tx["it"] / tx["g"], 16, fill=S.LAYER_COLOR["hardware"])
    s.text(gx + gw * tx["it"] / tx["g"] + 6, yb + 30.5, tx["gdp_bar"][0], size=SMALL)
    s.text(gx, yb + 52, tx["gdp_bar"][1], size=SMALL)
    ny = s.lines(18, yb + 82, S.wrap(tx["note"], W - 36, SMALL, "serif"), size=SMALL, role="serif")
    # the nature of the promises, in gray since the hue gives the seller's layer
    ny = nature_legend(s, 18, ny + 30, lang, NEUTRAL, W - 36)
    s.h = ny + 14
    return s


# =========================================================================== 10. the cloud giants' cash
def cash_rows() -> pd.DataFrame:
    """Read the quarterly operating cash flow and capital spending of the five cloud giants (tools/sec_cash.py).

    Returns
    -------
    pd.DataFrame
        One row per company and quarter, with ``period_end`` as a date and ``ocf_bn``, ``capex_bn``, ``fcf_bn`` in
        billions of US dollars.
    """
    c = pd.read_csv(DATA_CLEAN / "hyperscaler_cash.csv", parse_dates=["period_end"])
    return c


def cash_order(c: pd.DataFrame) -> list[str]:
    """Order the companies from the deepest gap in their last quarter to the widest margin.

    Parameters
    ----------
    c : pd.DataFrame
        The quarters, as ``cash_rows()`` returns them.

    Returns
    -------
    list[str]
        The company ids, sorted by the free cash flow (``fcf_bn``) of their last quarter, smallest first.
    """
    # free cash flow (operating cash flow minus capital spending) of each company's latest quarter
    last = c.sort_values("period_end").groupby("company").tail(1).set_index("company").fcf_bn
    return list(last.sort_values().index)


def cash_text(lang: str) -> dict:
    """Return the texts of figure 10, shared by the desktop and phone figures.

    They are the ``tresorerie`` section of i18n.yaml, with the unit filled in.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    dict[str, object]
        The keys ``title``, ``desc``, ``legend`` (three entries), ``last`` (a two-line column head) and ``note``.
    """
    return {"title": tr("tresorerie.title", lang), "desc": tr("tresorerie.desc", lang),
            "legend": tuple(tr("tresorerie.legend", lang)),
            "last": tr("tresorerie.last", lang, bn=tr("common.bn", lang)), "note": tr("tresorerie.note", lang)}


def fig_tresorerie(lang: str) -> S.Svg:
    """Draw figure 10, what the cloud giants take in and what they spend to build.

    One panel per company, from the deepest gap to the widest margin. Each quarter since 2024 has a green bar
    (operating cash flow) and a point on a black line (capital spending), with a red bar for the spending beyond what
    came in. The right column gives the gap of the last quarter in billions of US dollars, with a green or red swatch.
    Each bar stands 45 days before its quarter's end, near the quarter's middle.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    nd = nodes()
    c = cash_rows()
    tx = cash_text(lang)
    order = cash_order(c)
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)
    # legend
    lx, ly = 18, 20
    # three legend entries: a green swatch, a black line, a red swatch; w is the symbol's width
    for k, lab in enumerate(tx["legend"]):
        w = 22 if k == 1 else 12
        # the entry would pass the right margin: the whole entry, symbol and label, moves to a new line
        if lx > 18 and lx + w + 6 + S.width(lab, SMALL) > W - 18:
            lx, ly = 18, ly + 20
        if k == 0:
            s.rect(lx, ly - 11, 12, 13, fill=LIGHT[GREEN], stroke=GREEN, sw=1.0)
        elif k == 1:
            s.line(lx, ly - 4, lx + 22, ly - 4, stroke=INK, sw=1.8)
        else:
            s.rect(lx, ly - 11, 12, 13, fill=LIGHT[RED], stroke=RED, sw=1.0)
        s.text(lx + w + 6, ly, lab, size=SMALL)
        lx += w + 6 + S.width(lab, SMALL) + 18
    x0, x1 = 120, 520
    t0, t1 = pd.Timestamp("2023-12-01"), pd.Timestamp("2026-10-15")   # time axis, a little wider than the data
    X = lambda d: x0 + (x1 - x0) * (d - t0).days / (t1 - t0).days        # date to x, in user units
    vmax = 20 * math.ceil(max(c.ocf_bn.max(), c.capex_bn.max()) / 20)  # one scale for every panel, rounded up to 20
    ph, gap, top = 66, 18, 70           # panel height, gap between panels, top of the first panel
    Y = lambda v, yb: yb - ph * v / vmax        # amount to y in a panel whose baseline is yb (y grows downward)
    bw = 0.55 * (x1 - x0) * 91 / (t1 - t0).days  # a bar covers 55 % of a quarter's 91 days
    s.lines(W - 18, top - 26, tx["last"], size=SMALL, anchor="end", lead=1.1)
    col = col_size([(i, name(i, lang, nd)) for i in order], 28)
    for j, co in enumerate(order):
        d = c[c.company == co].sort_values("period_end")
        yb = top + j * (ph + gap) + ph
        logo_or_name(s, co, name(co, lang, nd), 18, yb - ph / 2 - 14, x0 - 30, 28, anchor="end", col=col)
        for v in range(0, int(vmax) + 1, 20):      # a grid line every 20 billion
            s.line(x0, Y(v, yb), x1, Y(v, yb), stroke=S.RULE_SOFT, sw=0.6)
        s.text(x1 + 4, Y(vmax, yb) + 4, fmt(vmax, lang), size=10.5, role="mono")
        s.text(x1 + 4, yb + 4, "0", size=10.5, role="mono")
        pts = []
        for _, r in d.iterrows():
            xc = X(r.period_end - pd.Timedelta(days=45))     # the bar stands in the middle of its quarter
            s.rect(xc - bw / 2, Y(r.ocf_bn, yb), bw, yb - Y(r.ocf_bn, yb), fill=LIGHT[GREEN], stroke=GREEN, sw=0.8)
            # spending above cash in: a red block from the top of the green bar up to the spending
            if r.capex_bn > r.ocf_bn:
                s.rect(xc - bw / 2, Y(r.capex_bn, yb), bw, Y(r.ocf_bn, yb) - Y(r.capex_bn, yb), fill=LIGHT[RED],
                       stroke=RED, sw=0.8)
            pts.append((xc, Y(r.capex_bn, yb)))
        s.path("M" + " L".join(f"{a:.2f},{b:.2f}" for a, b in pts), stroke=INK, sw=1.8)
        for a, b in pts:
            s.circle(a, b, 2.2, fill=INK)
        s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
        f = d.fcf_bn.iloc[-1]           # the last quarter's gap, billions of US dollars
        # an explicit sign, with a true minus sign rather than a hyphen
        sign = "+" if f >= 0 else "−"
        txt = sign + fmt(abs(f), lang, 1)
        s.text(W - 18, yb - ph / 2 + 5, txt, size=LABEL, role="mono", anchor="end", bold=True)
        c_ = GREEN if f >= 0 else RED            # the colour goes to a swatch, the number stays in ink
        s.rect(W - 18 - S.width(txt, LABEL, "mono", True) - 18, yb - ph / 2 - 6, 12, 13, fill=LIGHT[c_], stroke=c_)
    # years under the last panel
    yb = top + len(order) * (ph + gap) - gap
    for yr in (2024, 2025, 2026):
        # the year's span, clipped to the axis; a tick at its start and the year at its middle
        a, b = X(max(pd.Timestamp(f"{yr}-01-01"), t0)), X(min(pd.Timestamp(f"{yr + 1}-01-01"), t1))
        s.line(a, yb + 4, a, yb + 12, stroke=NEUTRAL, sw=0.9)
        s.text((a + b) / 2, yb + 22, str(yr), size=SMALL, role="mono", anchor="middle")
    ny = s.lines(18, yb + 52, S.wrap(tx["note"], W - 36, SMALL, "serif"), size=SMALL, role="serif")
    s.h = ny + 14
    return s


# =========================================================================== 11. ASML: the passage every chip takes


def asml_rows() -> tuple[pd.Series, pd.Series]:
    """Return the current yearly flows around ASML (mid estimates, in billions of US dollars).

    Current flows are those active, reduced or announced.

    Returns
    -------
    tuple[pd.Series, pd.Series]
        What the six best-paid hardware makers receive per year, largest first; then who pays ASML per year,
        positive amounts only, largest first. Both are indexed by actor id.
    """
    fl = pd.read_csv(DATA_CLEAN / "flows_companies.csv")
    cur = fl[fl.status.isin({"active", "reduced", "announced"})]    # current flows only
    nd = nodes()
    inflow = cur.groupby("target").yearly_mid.sum()     # yearly money received, per company
    # the six hardware makers that receive the most
    hw = inflow[[i for i in inflow.index if nd.layer.get(i) == "hardware"]].sort_values(ascending=False).head(6)
    payers = cur[cur.target == "asml"].groupby("source").yearly_mid.sum()
    return hw, payers[payers > 0].sort_values(ascending=False)


def asml_flows() -> pd.DataFrame:
    """Return the current flows with the parts of their yearly amount only, as figure 11 counts them.

    Returns
    -------
    pd.DataFrame
        As ``current_flows()``, the parts (paid, committed, open, estimated) computed on the yearly part alone, the
        one-off parts being left out as in ``asml_rows``.
    """
    cf = current_flows(1.0)
    return pd.concat([cf.drop(columns=list(NAT.PARTS) + ["estimated", "yearly"]),
                      NAT.firmness(cf.assign(stock_low=0.0, stock_mid=0.0, stock_high=0.0), 1.0)], axis=1)


def asml_text(lang: str) -> dict:
    """Return the texts of figure 11, shared by the desktop and phone figures.

    They are the ``asml`` section of i18n.yaml.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    dict[str, object]
        The keys ``title``, ``sub``, ``a`` and ``b`` (the two section heads), ``none`` and ``note`` (two lines).
    """
    return {"title": tr("asml.title", lang), "sub": tr("asml.sub", lang), "a": tr("asml.head_a", lang),
            "b": tr("asml.head_b", lang), "none": tr("asml.pays_nothing", lang), "note": tr("asml.note", lang)}


def fig_asml(lang: str) -> S.Svg:
    """Draw figure 11, ASML: the passage every chip takes, though little of its money does.

    Two bar charts on one scale: what each hardware maker receives per year (ASML in orange, the others in brown),
    then who pays ASML per year. Amounts are in billions of US dollars.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    hw, payers = asml_rows()
    nd = nodes()
    t = asml_text(lang)
    cf = asml_flows()

    def bar(y: float, pp: dict, c: str, sw: float, bold: bool = False) -> None:
        """Draw one bar split by nature and its label, « ≈ » when estimates make up at least half of it."""
        S.nature_bar(s, x0, y + 2, 18, scaled(pp, sc), c, sw=sw)
        s.text(x0 + pp["total"] * sc + 8, y + 16, amount_label(pp["total"], lang, approx=mostly_estimated(pp),
                                                               yearly=True, nd=1), size=SMALL, role="mono", bold=bold)

    row_h, top = 30, 74
    yb_top = top + row_h * len(hw) + 54        # top of the second chart, under the first and its heading
    H = yb_top + row_h * len(payers) + 92
    s = S.Svg(W, H, t["title"], t["sub"], lang)
    x0, x1 = 150, 515
    vmax = float(hw.max())
    sc = (x1 - x0) / vmax               # one scale for both charts, set by the best-paid hardware maker
    s.text(24, top - 26, t["a"], size=LABEL, bold=True)
    col = col_size([(i, name(i, lang, nd)) for i in list(hw.index) + list(payers.index)], 24)
    for n, (i, v) in enumerate(hw.items()):
        y = top + n * row_h
        c = ORANGE if i == "asml" else BROWN      # ASML stands out in orange, with a thicker outline
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 34, 24, anchor="end", col=col)
        pp = parts_of(cf[cf.target == i])
        assert abs(pp["total"] - v) < 1e-6, (i, pp["total"], v)
        bar(y, pp, c, 1.4 if i == "asml" else 1.0, bold=i == "asml")
    y0 = yb_top
    s.text(24, y0 - 26, t["b"], size=LABEL, bold=True)
    for n, (i, v) in enumerate(payers.items()):
        y = y0 + n * row_h
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 34, 24, anchor="end", col=col)
        pp = parts_of(cf[(cf.target == "asml") & (cf.source == i)])
        assert abs(pp["total"] - v) < 1e-6, (i, pp["total"], v)
        bar(y, pp, ORANGE, 1.0)
    yn = y0 + row_h * len(payers) + 16
    s.text(24, yn, t["none"], size=SMALL)
    ny = s.lines(24, yn + 30, t["note"], size=SMALL, role="serif")
    # the nature of the amounts, in gray since the hue picks ASML out
    ny = nature_legend(s, 24, ny + 30, lang, NEUTRAL, W - 48, motifs=("approx", "per_year"))
    s.h = ny + 16
    return s


# output name of each figure (figures/<name>-<lang>.svg) and the function that draws it
FIGS = {"boucle": fig_boucle, "aller-retour": fig_aller_retour, "robustesse": fig_robustesse,
        "promesses": fig_promesses, "exposition": fig_exposition, "etats": fig_etats, "bulles": fig_bulles,
        "dette": fig_dette, "chaine": fig_chaine, "tresorerie": fig_tresorerie, "asml": fig_asml}


def main(only: list[str] | None = None) -> None:
    """Write every figure, or only the named ones, in French and in English, into ``figures/``.

    Parameters
    ----------
    only : list[str], optional
        Names of the figures to write, keys of FIGS (such as ``"boucle"``). Default None reads them from the command
        line, and an empty command line writes them all.
    """
    import sys
    only = only or sys.argv[1:] or list(FIGS)     # argument, else command line, else every figure
    for name_, f in FIGS.items():
        if name_ not in only:
            continue
        for lang in ("fr", "en"):
            S.save(f(lang), OUT / f"{name_}-{lang}")
            logger.info(f"wrote {name_} {lang}")


if __name__ == "__main__":
    init_logging()
    main()
