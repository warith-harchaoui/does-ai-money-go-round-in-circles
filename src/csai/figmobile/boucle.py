"""Phone variant of « boucle » (the open loop): the three layer boxes stacked top to bottom, 360 units wide.

Models on top, compute in the middle, hardware at the bottom; the big purchase bands run down between them, the
stakes back up. The models -> hardware purchase and the hardware -> models stake bypass compute in the left lane
(nested, so they never cross); the uses box sits between compute and hardware, buying from both; outside money
comes in from the top (the labs' customers), from the bottom (states) and through the right lane (debt).
Same data, colours, title and description as ``fig_boucle``.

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

import pandas as pd

from .. import svg as S
from ..figures import (
    DATA_CLEAN,
    LABEL,
    LOOP_LOGOS,
    SMALL,
    TAB,
    current_flows,
    logo_row,
    money,
    mostly_estimated,
    nature_legend,
    nodes,
    parts_of,
    scaled,
)
from ..i18n import tr
from ..svg import BLUE, LIGHT, NEUTRAL, ORANGE

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of « boucle »: the open loop of AI money, its layer boxes stacked top to bottom.

    Flows are drawn at the desktop figure's scale (the largest flow, models to compute, is 56 units wide). The
    outside money (the two labs' yearly revenue, the states' current subsidies, the hyperscalers' 2026 bonds) is
    drawn grey and dashed, each with its own unit. The canvas height is set at the end, under the legend.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide.
    """
    # Purchases and stakes between layers in bn dollars (H1_mid reading): the row is the layer the money leaves,
    # the column the layer it reaches. Then the outside anchors (the labs' revenue, the hyperscalers' bonds) and
    # the states' current subsidies, blanks counted as 0.
    P = pd.read_csv(TAB / "layers_purchase_H1_mid.csv", index_col=0)
    I = pd.read_csv(TAB / "layers_investment_H1_mid.csv", index_col=0)
    A = pd.read_csv(DATA_CLEAN / "external_anchors.csv").set_index("key").value
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    # as on the desktop figure: paid out by a state, one-off amounts plus one year of yearly ones
    paid = fs[(fs.money_type == "subsidy") & fs.current & (fs.direction != "entreprise_vers_pays")]
    subs = (paid.stock_mid.fillna(0) + paid.yearly_mid.fillna(0)).sum()
    nd = nodes()
    k = 56.0 / P.loc["models", "compute"]          # same scale as the desktop figure: the largest flow is 56 wide
    # Width of an amount set in the monospace font at label size, used to keep labels clear of the bands.
    mono = lambda txt: S.width(txt, LABEL, "mono")
    # The parts of every flow between two layers (paid, committed, open), from the current flows; their totals are
    # the amounts of the layer tables.
    cf = current_flows(1.0)

    def parts(a: str, b: str, kind: str = "purchase") -> dict:
        """Return the parts of the current flows of one kind from layer ``a`` to layer ``b`` (``parts_of``)."""
        d = parts_of(cf[(cf.kind == kind) & (cf.source_layer == a) & (cf.target_layer == b)])
        ref = (P if kind == "purchase" else I).loc[a, b]
        assert abs(d["total"] - ref) < 1e-6, (a, b, kind, d["total"], ref)
        return d

    def lab(pp: dict) -> str:
        """Return the amount of a band, with « ≈ » when estimates make up at least half of it."""
        return money(pp["total"], lang, approx=mostly_estimated(pp))

    bx0, bx1, bh = 78, 296, 140                     # layer boxes
    # Top of each layer box. The gaps between boxes hold the vertical bands; the larger gap under compute also
    # holds the uses box.
    Y = {"models": 80, "compute": 316, "hardware": 616}
    lane_o, lane_b = 10, 36                         # left lane: stake (outer), purchase (inner)
    debt_x = 346                                    # right lane: debt line, clear of the « ≈ » labels of the uses
    # Height 0 for now: it is set at the end, once the legend is placed.
    # Title and description, the same as the desktop figure's.
    s = S.Svg(W, 0, tr("boucle.title", lang), tr("boucle.desc", lang, n=len(nodes())), lang)

    # ---- layer boxes
    # One logo size for the three rows of logos: the smallest size that fits every row.
    loop_size = min(S.row_size(LOOP_LOGOS[lay], (0, 0, bx1 - bx0 - 40, 22)) for lay in Y)
    # How many companies belong to a layer, as the lead-in to its row of logos.
    count = lambda lay: tr("boucle.count", lang, n=int((nd.layer == lay).sum()))
    cx = (bx0 + bx1) / 2
    for lay, y0 in Y.items():
        c = S.LAYER_COLOR[lay]
        # Box, layer name, subtitle, count, logos, then what the layer's companies buy from one another.
        s.rect(bx0, y0, bx1 - bx0, bh, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
        s.text(cx, y0 + 23, tr(f"common.layer.{lay}", lang), size=15, bold=True, anchor="middle")
        s.text(cx, y0 + 41, tr(f"common.layer_sub.{lay}", lang), size=SMALL, anchor="middle")
        s.text(cx, y0 + 64, count(lay), size=SMALL, anchor="middle")
        logo_row(s, LOOP_LOGOS[lay], bx0 + 20, y0 + 84, bx1 - bx0 - 40, 22, nd, lang, justify="center", size=loop_size)
        s.text(cx, y0 + 112, tr("boucle.among", lang), size=SMALL, anchor="middle")
        s.text(cx, y0 + 129, lab(parts(lay, lay)), size=SMALL, role="mono", anchor="middle")

    def vband(x, ya, yb, pp, colour):
        """Draw a straight vertical band of width k*v from ya to yb, its arrow head at yb.

        Parameters
        ----------
        x : float
            Horizontal center of the band.
        ya : float
            Vertical start of the band.
        yb : float
            Vertical end of the band, where the arrow head points; the band runs down when yb > ya, up otherwise.
        pp : dict
            The parts of the amount carried by the flow, in bn dollars (``parts_of``); the band is ``k`` times
            their total wide, cut lengthwise into paid, committed and open strips.
        colour : str
            Fill colour of the band and its head (a hex string).

        Returns
        -------
        float
            The band's width, in user units.
        """
        w = k * pp["total"]
        # d is the direction: +1 when the band runs down, -1 when it runs up. The body stops 9 units short of yb,
        # where the head takes over.
        d = 1 if yb > ya else -1
        S.nature_band(s, lambda o: f"M{x + o:.2f},{ya} L{x + o:.2f},{yb - d * 9}", scaled(pp, k), colour)
        # Arrow head: a triangle 10 units long, 5 units wider than the band on each side.
        s.add(f'<path d="M{x - w / 2 - 5:.1f},{yb - d * 10:.1f} L{x:.1f},{yb:.1f} L{x + w / 2 + 5:.1f},{yb - d * 10:.1f} Z" '
              f'fill="{colour}"/>')
        return w

    # ---- models -> compute (purchase, down) and compute -> models (stake, up)
    g0, g1 = Y["models"] + bh, Y["compute"]
    gm = (g0 + g1) / 2
    pmc, pmh = parts("models", "compute"), parts("models", "hardware")
    v = pmc["total"]
    # the band clears the left lane's label, arrow head included, whatever the label's length in either language
    v_mh = pmh["total"]
    xb = max(138, lane_b + k * v_mh / 2 + 6 + mono(lab(pmh)) + 8 + k * v / 2 + 5)
    w = vband(xb, g0, g1, pmc, BLUE)
    s.text(xb + w / 2 + 7, gm + 5, lab(pmc), size=LABEL, role="mono")
    p1 = parts("compute", "models", "investment")
    # The stake band goes right of the purchase band's label, 18 units clear of it.
    xo = xb + w / 2 + 7 + mono(lab(pmc)) + 18
    w1 = vband(xo, g1, g0, p1, ORANGE)
    s.text(xo + w1 / 2 + 7, gm + 5, lab(p1), size=LABEL, role="mono")

    # ---- models -> hardware purchase, bypassing compute in the left lane
    w = k * pmh["total"]
    # The band leaves the models box 26 units above its bottom and enters hardware 30 units below its top;
    # r is the radius of its two rounded corners.
    ya, yb = Y["models"] + bh - 26, Y["hardware"] + 30
    r = 22
    # Left along the box, round the corner, down the lane, round the corner, then right to 9 units short of the
    # hardware box, where the arrow head goes.
    # Each strip runs parallel to the center line: moved o units outward (up, left, then down), its corners
    # take a radius of r + o.
    S.nature_band(s, lambda o: f"M{bx0},{ya - o:.2f} L{lane_b + r:.2f},{ya - o:.2f} Q{lane_b - o:.2f},{ya - o:.2f} "
                               f"{lane_b - o:.2f},{ya + r:.2f} L{lane_b - o:.2f},{yb - r:.2f} Q{lane_b - o:.2f},{yb + o:.2f} "
                               f"{lane_b + r:.2f},{yb + o:.2f} L{bx0 - 9},{yb + o:.2f}", scaled(pmh, k), BLUE)
    s.add(f'<path d="M{bx0 - 10},{yb - w / 2 - 5:.1f} L{bx0},{yb} L{bx0 - 10},{yb + w / 2 + 5:.1f} Z" fill="{BLUE}"/>')
    s.text(lane_b + w / 2 + 6, gm + 5, lab(pmh), size=LABEL, role="mono")
    # ---- hardware -> models stake, outermost in the left lane (enters models above the purchase, leaves hardware below)
    p2 = parts("hardware", "models", "investment")
    # A floor of 1.6 units keeps a small stake visible.
    k2 = max(k, 1.6 / p2["total"])
    # The stake leaves hardware 22 units above its bottom and enters models 26 units below its top, so it wraps
    # around the purchase band without crossing it.
    ta, tb = Y["hardware"] + bh - 22, Y["models"] + 26
    r = 10
    S.nature_band(s, lambda o: f"M{bx0},{ta + o:.2f} L{lane_o + r:.2f},{ta + o:.2f} Q{lane_o - o:.2f},{ta + o:.2f} "
                               f"{lane_o - o:.2f},{ta - r:.2f} L{lane_o - o:.2f},{tb + r:.2f} Q{lane_o - o:.2f},{tb - o:.2f} "
                               f"{lane_o + r:.2f},{tb - o:.2f} L{bx0 - 10},{tb - o:.2f}", scaled(p2, k2), ORANGE)
    s.add(S.arrow_head(bx0, tb, 0, 11, ORANGE))
    s.text(lane_o + 6, tb - 8, lab(p2), size=LABEL, role="mono")

    # ---- compute -> hardware purchase, and the uses box between them
    g0, g1 = Y["compute"] + bh, Y["hardware"]
    pch = parts("compute", "hardware")
    w = vband(xb, g0, g1, pch, BLUE)
    s.text(xb + w / 2 + 7, g0 + 26, lab(pch), size=LABEL, role="mono")
    # The uses box goes in the gap between compute and hardware, right of the purchase band, 48 units high.
    ux0, ux1 = 168, bx1
    uy0 = g0 + 62
    uy1 = uy0 + 48
    c = S.LAYER_COLOR["uses"]
    s.rect(ux0, uy0, ux1 - ux0, uy1 - uy0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
    s.text((ux0 + ux1) / 2, uy0 + 20, tr("common.layer.uses", lang), size=15, bold=True, anchor="middle")
    s.text((ux0 + ux1) / 2, uy0 + 37, tr("common.layer_sub.uses", lang), size=SMALL, anchor="middle")
    pu1, pu2 = parts("uses", "compute"), parts("uses", "hardware")
    # Both arrows out of uses share the vertical line x = 262: up into compute, down into hardware.
    xa = 262
    S.nature_band(s, lambda o: f"M{xa + o:.2f},{uy0} L{xa + o:.2f},{g0 + 10}", scaled(pu1, k), BLUE)
    s.add(S.arrow_head(xa, g0 + 1, -math.pi / 2, 11, BLUE))
    s.text(xa + k * pu1["total"] / 2 + 7, (g0 + uy0) / 2 + 5, lab(pu1), size=LABEL, role="mono")
    S.nature_band(s, lambda o: f"M{xa + o:.2f},{uy1} L{xa + o:.2f},{g1 - 10}", scaled(pu2, k), BLUE)
    s.add(S.arrow_head(xa, g1 - 1, math.pi / 2, 11, BLUE))
    s.text(xa + k * pu2["total"] / 2 + 7, (uy1 + g1) / 2 + 5, lab(pu2), size=LABEL, role="mono")

    # ---- outside money (grey, dashed), each with its own unit
    # What the two labs' customers pay in a year: the sum of their revenue run rates.
    rev = A["anthropic_run_rate"] + A["openai_run_rate"]

    def dbox(a, b, y, rows):
        """Draw a dashed grey box, 44 units high, holding two centered lines of text about outside money.

        Parameters
        ----------
        a : float
            Left edge of the box.
        b : float
            Right edge of the box.
        y : float
            Top edge of the box.
        rows : list of str
            The two lines of text, top first.
        """
        s.rect(a, y, b - a, 44, fill="#FFFFFF", stroke=NEUTRAL, sw=1.1, rx=4, extra='stroke-dasharray="4 3"')
        s.text((a + b) / 2, y + 18, rows[0], size=SMALL, anchor="middle")
        s.text((a + b) / 2, y + 35, rows[1], size=SMALL, anchor="middle")

    # the labs' customers, above models
    dbox(bx0 + 20, bx1 - 20, 8, tr("boucle.customers", lang, amount=money(rev, lang)))
    s.line(cx, 52, cx, Y["models"] - 10, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.add(S.arrow_head(cx, Y["models"] - 1, math.pi / 2, 10, NEUTRAL))
    # states (into hardware, from below) and debt (into compute, through the right lane)
    # Top of the two bottom boxes, 44 units under the hardware box.
    by = Y["hardware"] + bh + 44
    dbox(14, 176, by, tr("boucle.states", lang, amount=money(subs, lang)))
    sx = 120
    s.line(sx, by, sx, Y["hardware"] + bh + 10, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.add(S.arrow_head(sx, Y["hardware"] + bh + 1, -math.pi / 2, 10, NEUTRAL))
    dbox(188, 350, by, tr("boucle.debt", lang, amount=money(A["hyperscalers_bonds_2026"], lang)))
    # The debt line climbs the right lane, then turns left into the middle of the compute box.
    dy = Y["compute"] + bh / 2
    s.path(f"M{debt_x},{by} L{debt_x},{dy} L{bx1 + 10},{dy}", stroke=NEUTRAL, sw=1.3, extra='stroke-dasharray="4 3"')
    s.add(S.arrow_head(bx1 + 1, dy, math.pi, 10, NEUTRAL))

    # ---- legend, over two lines
    # First legend baseline: 34 units under the bottom boxes (44 units high).
    ly = by + 44 + 34
    x = 14
    for kind, txt in (("buy", tr("boucle.legend_purchase", lang)),
                      ("stake", tr("boucle.legend_stake", lang)),
                      ("out", tr("boucle.legend_outside", lang))):
        # Each swatch copies its mark: a thick blue band, a thin orange band, a dashed grey line.
        if kind == "buy":
            s.rect(x, ly - 9, 26, 8, fill=BLUE)
        elif kind == "stake":
            s.rect(x, ly - 6, 26, 3, fill=ORANGE)
        else:
            s.line(x, ly - 4, x + 26, ly - 4, stroke=NEUTRAL, sw=1.3, dash="4 3")
        s.text(x + 32, ly, txt, size=SMALL)
        # Next entry: after the swatch, a 6-unit gap, the label and 20 units of space.
        x += 32 + S.width(txt, SMALL) + 20
    s.text(14, ly + 22, tr("boucle.legend_width", lang), size=SMALL)
    # the nature of the amounts: fill of the bands and « ≈ » of the labels
    ly = nature_legend(s, 14, ly + 50, lang, BLUE, W - 28)
    # Final height: the last legend line plus a 14-unit bottom margin.
    s.h = ly + 14
    return s
