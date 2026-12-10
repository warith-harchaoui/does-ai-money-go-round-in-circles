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
from ..figures import DATA_CLEAN, DATA_CUR, LABEL, LAYER, LAYER_SUB, LOOP_LOGOS, ROOT, SMALL, TAB, logo_row, money, nodes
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
    A = pd.read_csv(DATA_CUR / "external_anchors.csv").set_index("key").value
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    subs = (fs[(fs.money_type == "subsidy") & fs.current].stock_mid.fillna(0)).sum()
    nd = nodes()
    # Title and description, the same as the desktop figure's.
    t = {"fr": ("La boucle de l'argent de l'IA est ouverte",
                "Achats et participations entre 80 entreprises, regroupés en quatre couches, avec trois entrées d'argent extérieur."),
         "en": ("The AI money loop is open",
                "Purchases and stakes among 80 companies, grouped in four layers, with three inflows of outside money.")}[lang]
    k = 56.0 / P.loc["models", "compute"]          # same scale as the desktop figure: the largest flow is 56 wide
    # Width of an amount set in the monospace font at label size, used to keep labels clear of the bands.
    mono = lambda txt: S.width(txt, LABEL, "mono")

    bx0, bx1, bh = 78, 296, 140                     # layer boxes
    # Top of each layer box. The gaps between boxes hold the vertical bands; the larger gap under compute also
    # holds the uses box.
    Y = {"models": 80, "compute": 316, "hardware": 616}
    lane_o, lane_b = 10, 36                         # left lane: stake (outer), purchase (inner)
    debt_x = 330                                    # right lane: debt line
    # Height 0 for now: it is set at the end, once the legend is placed.
    s = S.Svg(W, 0, *t, lang)

    # ---- layer boxes
    # One logo size for the three rows of logos: the smallest size that fits every row.
    loop_size = min(S.row_size(LOOP_LOGOS[lay], (0, 0, bx1 - bx0 - 40, 22)) for lay in Y)
    # How many companies belong to a layer, as the lead-in to its row of logos.
    count = lambda lay: {"fr": f"{int((nd.layer == lay).sum())} entreprises, dont",
                         "en": f"{int((nd.layer == lay).sum())} companies, such as"}[lang]
    cx = (bx0 + bx1) / 2
    for lay, y0 in Y.items():
        c = S.LAYER_COLOR[lay]
        # Box, layer name, subtitle, count, logos, then what the layer's companies buy from one another.
        s.rect(bx0, y0, bx1 - bx0, bh, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
        s.text(cx, y0 + 23, LAYER[lang][lay], size=15, bold=True, anchor="middle")
        s.text(cx, y0 + 41, LAYER_SUB[lang][lay], size=SMALL, anchor="middle")
        s.text(cx, y0 + 64, count(lay), size=SMALL, anchor="middle")
        logo_row(s, LOOP_LOGOS[lay], bx0 + 20, y0 + 84, bx1 - bx0 - 40, 22, nd, lang, justify="center", size=loop_size)
        s.text(cx, y0 + 112, {"fr": "entre elles :", "en": "among themselves:"}[lang], size=SMALL, anchor="middle")
        s.text(cx, y0 + 129, money(P.loc[lay, lay], lang), size=SMALL, role="mono", anchor="middle")

    def vband(x, ya, yb, v, colour):
        """Draw a straight vertical band of width k*v from ya to yb, its arrow head at yb.

        Parameters
        ----------
        x : float
            Horizontal center of the band.
        ya : float
            Vertical start of the band.
        yb : float
            Vertical end of the band, where the arrow head points; the band runs down when yb > ya, up otherwise.
        v : float
            Amount carried by the flow, in bn dollars; the band is ``k * v`` wide.
        colour : str
            Fill colour of the band and its head (a hex string).

        Returns
        -------
        float
            The band's width, ``k * v``.
        """
        w = k * v
        # d is the direction: +1 when the band runs down, -1 when it runs up. The body stops 9 units short of yb,
        # where the head takes over.
        d = 1 if yb > ya else -1
        s.rect(x - w / 2, min(ya, yb - d * 9), w, abs(yb - d * 9 - ya), fill=colour)
        # Arrow head: a triangle 10 units long, 5 units wider than the band on each side.
        s.add(f'<path d="M{x - w / 2 - 5:.1f},{yb - d * 10:.1f} L{x:.1f},{yb:.1f} L{x + w / 2 + 5:.1f},{yb - d * 10:.1f} Z" '
              f'fill="{colour}"/>')
        return w

    # ---- models -> compute (purchase, down) and compute -> models (stake, up)
    g0, g1 = Y["models"] + bh, Y["compute"]
    gm = (g0 + g1) / 2
    v = P.loc["models", "compute"]
    # the band clears the left lane's label, arrow head included, whatever the label's length in either language
    v_mh = P.loc["models", "hardware"]
    xb = max(138, lane_b + k * v_mh / 2 + 6 + mono(money(v_mh, lang)) + 8 + k * v / 2 + 5)
    w = vband(xb, g0, g1, v, BLUE)
    s.text(xb + w / 2 + 7, gm + 5, money(v, lang), size=LABEL, role="mono")
    v1 = I.loc["compute", "models"]
    # The stake band goes right of the purchase band's label, 18 units clear of it.
    xo = xb + w / 2 + 7 + mono(money(v, lang)) + 18
    w1 = vband(xo, g1, g0, v1, ORANGE)
    s.text(xo + w1 / 2 + 7, gm + 5, money(v1, lang), size=LABEL, role="mono")

    # ---- models -> hardware purchase, bypassing compute in the left lane
    v = P.loc["models", "hardware"]
    w = k * v
    # The band leaves the models box 26 units above its bottom and enters hardware 30 units below its top;
    # r is the radius of its two rounded corners.
    ya, yb = Y["models"] + bh - 26, Y["hardware"] + 30
    r = 22
    # Left along the box, round the corner, down the lane, round the corner, then right to 9 units short of the
    # hardware box, where the arrow head goes.
    s.path(f"M{bx0},{ya} L{lane_b + r},{ya} Q{lane_b},{ya} {lane_b},{ya + r} L{lane_b},{yb - r} "
           f"Q{lane_b},{yb} {lane_b + r},{yb} L{bx0 - 9},{yb}", stroke=BLUE, sw=w)
    s.add(f'<path d="M{bx0 - 10},{yb - w / 2 - 5:.1f} L{bx0},{yb} L{bx0 - 10},{yb + w / 2 + 5:.1f} Z" fill="{BLUE}"/>')
    s.text(lane_b + w / 2 + 6, gm + 5, money(v, lang), size=LABEL, role="mono")
    # ---- hardware -> models stake, outermost in the left lane (enters models above the purchase, leaves hardware below)
    v2 = I.loc["hardware", "models"]
    # A floor of 1.6 units keeps a small stake visible.
    w2 = max(k * v2, 1.6)
    # The stake leaves hardware 22 units above its bottom and enters models 26 units below its top, so it wraps
    # around the purchase band without crossing it.
    ta, tb = Y["hardware"] + bh - 22, Y["models"] + 26
    r = 10
    s.path(f"M{bx0},{ta} L{lane_o + r},{ta} Q{lane_o},{ta} {lane_o},{ta - r} L{lane_o},{tb + r} "
           f"Q{lane_o},{tb} {lane_o + r},{tb} L{bx0 - 10},{tb}", stroke=ORANGE, sw=w2)
    s.add(S.arrow_head(bx0, tb, 0, 11, ORANGE))
    s.text(lane_o + 6, tb - 8, money(v2, lang), size=LABEL, role="mono")

    # ---- compute -> hardware purchase, and the uses box between them
    g0, g1 = Y["compute"] + bh, Y["hardware"]
    v = P.loc["compute", "hardware"]
    w = vband(xb, g0, g1, v, BLUE)
    s.text(xb + w / 2 + 7, g0 + 26, money(v, lang), size=LABEL, role="mono")
    # The uses box goes in the gap between compute and hardware, right of the purchase band, 48 units high.
    ux0, ux1 = 168, bx1
    uy0 = g0 + 62
    uy1 = uy0 + 48
    c = S.LAYER_COLOR["uses"]
    s.rect(ux0, uy0, ux1 - ux0, uy1 - uy0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
    s.text((ux0 + ux1) / 2, uy0 + 20, LAYER[lang]["uses"], size=15, bold=True, anchor="middle")
    s.text((ux0 + ux1) / 2, uy0 + 37, LAYER_SUB[lang]["uses"], size=SMALL, anchor="middle")
    vu1, vu2 = P.loc["uses", "compute"], P.loc["uses", "hardware"]
    # Both arrows out of uses share the vertical line x = 262: up into compute, down into hardware.
    xa = 262
    s.line(xa, uy0, xa, g0 + 10, stroke=BLUE, sw=k * vu1)
    s.add(S.arrow_head(xa, g0 + 1, -math.pi / 2, 11, BLUE))
    s.text(xa + k * vu1 / 2 + 7, (g0 + uy0) / 2 + 5, money(vu1, lang), size=LABEL, role="mono")
    s.line(xa, uy1, xa, g1 - 10, stroke=BLUE, sw=k * vu2)
    s.add(S.arrow_head(xa, g1 - 1, math.pi / 2, 11, BLUE))
    s.text(xa + k * vu2 / 2 + 7, (uy1 + g1) / 2 + 5, money(vu2, lang), size=LABEL, role="mono")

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
    dbox(bx0 + 20, bx1 - 20, 8, {"fr": ["Clients des deux labos :", money(rev, lang) + " par an"],
                                 "en": ["The two labs' customers:", money(rev, lang) + " a year"]}[lang])
    s.line(cx, 52, cx, Y["models"] - 10, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.add(S.arrow_head(cx, Y["models"] - 1, math.pi / 2, 10, NEUTRAL))
    # states (into hardware, from below) and debt (into compute, through the right lane)
    # Top of the two bottom boxes, 44 units under the hardware box.
    by = Y["hardware"] + bh + 44
    dbox(14, 176, by, {"fr": ["États : " + money(subs, lang), "de subventions en cours"],
                       "en": ["States: " + money(subs, lang), "of current subsidies"]}[lang])
    sx = 120
    s.line(sx, by, sx, Y["hardware"] + bh + 10, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.add(S.arrow_head(sx, Y["hardware"] + bh + 1, -math.pi / 2, 10, NEUTRAL))
    dbox(188, 350, by, {"fr": ["Dette : " + money(A["hyperscalers_bonds_2026"], lang), "d'obligations en 2026"],
                        "en": ["Debt: " + money(A["hyperscalers_bonds_2026"], lang), "of bonds in 2026"]}[lang])
    # The debt line climbs the right lane, then turns left into the middle of the compute box.
    dy = Y["compute"] + bh / 2
    s.path(f"M{debt_x},{by} L{debt_x},{dy} L{bx1 + 10},{dy}", stroke=NEUTRAL, sw=1.3, extra='stroke-dasharray="4 3"')
    s.add(S.arrow_head(bx1 + 1, dy, math.pi, 10, NEUTRAL))

    # ---- legend, over two lines
    # First legend baseline: 34 units under the bottom boxes (44 units high).
    ly = by + 44 + 34
    x = 14
    for kind, lab in (("buy", {"fr": "achat", "en": "purchase"}[lang]),
                      ("stake", {"fr": "participation", "en": "stake"}[lang]),
                      ("out", {"fr": "argent extérieur", "en": "outside money"}[lang])):
        # Each swatch copies its mark: a thick blue band, a thin orange band, a dashed grey line.
        if kind == "buy":
            s.rect(x, ly - 9, 26, 8, fill=BLUE)
        elif kind == "stake":
            s.rect(x, ly - 6, 26, 3, fill=ORANGE)
        else:
            s.line(x, ly - 4, x + 26, ly - 4, stroke=NEUTRAL, sw=1.3, dash="4 3")
        s.text(x + 32, ly, lab, size=SMALL)
        # Next entry: after the swatch, a 6-unit gap, the label and 20 units of space.
        x += 32 + S.width(lab, SMALL) + 20
    s.text(14, ly + 22, {"fr": "largeur proportionnelle au montant", "en": "width proportional to amount"}[lang], size=SMALL)
    # Final height: the width note plus a 14-unit bottom margin.
    s.h = ly + 22 + 14
    return s
