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
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import svg as S
from .measures import net_of_tranches
from .svg import BLUE, BROWN, GREEN, INK, LIGHT, NEUTRAL, ORANGE, PINK, PURPLE, RED, RULE, TURQUOISE, fmt, pct

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
TAB = RES / "tables"
OUT = ROOT / "figures"
DATA_CLEAN = ROOT / "data"                      # nodes and flows
DATA_CUR = ROOT / "data"                        # external anchors, the cloud giants' cash
DEBT_CLEAN = ROOT / "results" / "debt"           # the debt instruments, as csai.debt writes them
# Layout units: every coordinate below is an SVG user unit, one pixel at scale 1; y grows downward.
W = 640                 # width of every desktop figure
LABEL = 14.0            # font size of row labels and amounts on bars
SMALL = 13.5            # font size of legends, axis numbers and notes

# printed names that differ from the label of data/nodes.csv, per language
NAMES = {"musk": {"fr": "Groupe Musk", "en": "Musk group"}, "alibaba": {"fr": "Alibaba", "en": "Alibaba"},
         "bfl": {"fr": "Black Forest", "en": "Black Forest"}, "xai": {"fr": "xAI", "en": "xAI"}}
# name of each layer of the AI chain, and its short subtitle
LAYER = {"fr": {"hardware": "Matériel", "compute": "Calcul", "models": "Modèles", "uses": "Usages",
                "public": "État ou projet public"},
         "en": {"hardware": "Hardware", "compute": "Compute", "models": "Models", "uses": "Uses",
                "public": "State or public project"}}
LAYER_SUB = {"fr": {"hardware": "puces, mémoire, usines", "compute": "location de calcul",
                    "models": "laboratoires d'IA", "uses": "logiciels, plateformes"},
             "en": {"hardware": "chips, memory, fabs", "compute": "cloud, compute rental",
                    "models": "AI labs", "uses": "software, platforms"}}
BN = {"fr": "Md$", "en": "$bn"}     # unit of every amount: billions of US dollars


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

    The NAMES table comes first (such as "Groupe Musk" or "Musk group"), then the ``label`` column of the nodes,
    then the id itself.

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
    return NAMES.get(i, {}).get(lang) or nd.label.get(i, i)


def money(x: float, lang: str, nd: int | None = None, approx=False) -> str:
    """Format an amount in billions of US dollars, with its unit: "1 400 Md$" in French, "1,400 $bn" in English.

    Parameters
    ----------
    x : float
        The amount, in billions of US dollars.
    lang : str
        ``"fr"`` or ``"en"``.
    nd : int, optional
        Number of decimals. Default None: none from 10 upward, one below 10.
    approx : bool, optional
        True puts ``"≈ "`` in front. Default False.

    Returns
    -------
    str
        The formatted amount with its unit.
    """
    if nd is None:
        nd = 0 if x >= 10 else 1        # no decimal from 10 up (121), one below (4.5)
    return f"{fmt(x, lang, nd, approx)} {BN[lang]}"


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
    A = pd.read_csv(DATA_CUR / "external_anchors.csv").set_index("key").value
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    # current state subsidies; an undisclosed amount counts as zero
    subs = (fs[(fs.money_type == "subsidy") & fs.current].stock_mid.fillna(0)).sum()
    H = 548                             # height before the final 44-unit crop at the top
    t = {"fr": ("La boucle de l'argent de l'IA est ouverte",
                "Achats et participations entre 80 entreprises, regroupés en quatre couches, avec trois entrées d'argent extérieur."),
         "en": ("The AI money loop is open",
                "Purchases and stakes among 80 companies, grouped in four layers, with three inflows of outside money.")}[lang]
    s = S.Svg(W, H, *t, lang)
    k = 56.0 / P.loc["models", "compute"]          # arrow width per billion: the largest flow is 56 units wide
    X = {"models": (24, 160), "compute": (252, 388), "hardware": (480, 616)}     # left and right edge of each box
    y0, y1 = 170, 312                   # top and bottom of the three boxes
    # one logo size for the three boxes, the largest at which every row fits its box
    loop_size = min(S.row_size(LOOP_LOGOS[lay], (0, 0, b - a - 24, 20)) for lay, (a, b) in X.items())
    count = lambda lay: {"fr": f"{int((nodes().layer == lay).sum())} entreprises, dont",
                         "en": f"{int((nodes().layer == lay).sum())} companies, such as"}[lang]
    # one text size for the three boxes, the largest that leaves 9 units on each side of every line
    box_size = min([SMALL] + [SMALL * (b - a - 18) / S.width(txt, SMALL) for lay, (a, b) in X.items()
                              for txt in (LAYER_SUB[lang][lay], count(lay))])
    for lay, (a, b) in X.items():
        c = S.LAYER_COLOR[lay]
        # box in the layer's light color, outlined in its pure hue; inside, from top to bottom: name, subtitle,
        # count of companies, logos, then the amount the layer's companies pay one another
        s.rect(a, y0, b - a, y1 - y0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
        s.text((a + b) / 2, y0 + 22, LAYER[lang][lay], size=15, bold=True, anchor="middle")
        s.text((a + b) / 2, y0 + 39, LAYER_SUB[lang][lay], size=round(box_size, 2), anchor="middle")
        s.text((a + b) / 2, y0 + 62, count(lay), size=round(box_size, 2), anchor="middle")
        members = LOOP_LOGOS[lay]
        logo_row(s, members, a + 12, y0 + 76, b - a - 24, 20, nodes(), lang, justify="center", size=loop_size)
        s.text((a + b) / 2, y1 - 28, {"fr": "entre elles :", "en": "among themselves:"}[lang], size=round(box_size, 2), anchor="middle")
        s.text((a + b) / 2, y1 - 11, money(P.loc[lay, lay], lang), size=SMALL, role="mono", anchor="middle")
    # uses box, below models, leaving a lane on its left for the end customers' money
    ux0, ux1, uy0, uy1 = 60, 196, 352, 400
    c = S.LAYER_COLOR["uses"]
    s.rect(ux0, uy0, ux1 - ux0, uy1 - uy0, fill=LIGHT[c], stroke=c, sw=1.4, rx=6)
    s.text((ux0 + ux1) / 2, uy0 + 20, LAYER[lang]["uses"], size=15, bold=True, anchor="middle")
    s.text((ux0 + ux1) / 2, uy0 + 37, LAYER_SUB[lang]["uses"], size=SMALL, anchor="middle")

    def band(x1, x2, yc, v, colour, above=True):
        """Draw a straight horizontal band with an arrow tip, and its amount above or below it.

        Parameters
        ----------
        x1 : float
            Left end of the band, in user units.
        x2 : float
            Right end, where the arrow tip points, in user units.
        yc : float
            Vertical center of the band, in user units.
        v : float
            The amount, in billions of US dollars; the band is ``k`` x v units thick.
        colour : str
            Fill color of the band and its tip.
        above : bool, optional
            True writes the amount above the band, False below it. Default True.
        """
        w = k * v                       # band thickness, in user units
        # the body stops 9 units short of x2; the tip, 10 units long and 5 units wider on each side, ends at x2
        s.rect(x1, yc - w / 2, x2 - x1 - 9, w, fill=colour)
        s.add(f'<path d="M{x2 - 10:.1f},{yc - w / 2 - 5:.1f} L{x2:.1f},{yc:.1f} L{x2 - 10:.1f},{yc + w / 2 + 5:.1f} Z" fill="{colour}"/>')
        ly = yc - w / 2 - 8 if above else yc + w / 2 + 17       # baseline of the amount, clear of the band
        s.text((x1 + x2) / 2 - 4, ly, money(v, lang), size=LABEL, role="mono", anchor="middle")

    # purchases flow from the buyer to the seller: models -> compute, compute -> hardware
    band(160, 252, 232, P.loc["models", "compute"], BLUE, above=False)
    band(388, 480, 232, P.loc["compute", "hardware"], BLUE)
    # models -> hardware, arched over the compute box
    v = P.loc["models", "hardware"]
    w = k * v
    # two cubic curves through the top point (320, 130), drawn as a stroke as thick as the band
    s.path("M160,186 C206,186 222,130 320,130 C418,130 432,186 470,186", stroke=BLUE, sw=w)
    s.add(f'<path d="M470,{186 - w / 2 - 5:.1f} L480,186 L470,{186 + w / 2 + 5:.1f} Z" fill="{BLUE}"/>')
    s.text(320, 130 - w / 2 - 8, money(v, lang), size=LABEL, role="mono", anchor="middle")
    # stakes go back: compute -> models straight, below the purchase band; hardware -> models over everything
    v1 = I.loc["compute", "models"]
    w1 = k * v1
    s.rect(170, 295 - w1 / 2, 82, w1, fill=ORANGE)
    s.add(f'<path d="M171,{295 - w1 / 2 - 5:.1f} L160,295 L171,{295 + w1 / 2 + 5:.1f} Z" fill="{ORANGE}"/>')
    s.text(206, 295 + w1 / 2 + 16, money(v1, lang), size=LABEL, role="mono", anchor="middle")
    v2 = I.loc["hardware", "models"]
    w2 = max(k * v2, 1.6)              # a thin stake stays visible: never under 1.6 units
    # an arch from the top of the hardware box over the compute box down to the models box; the tip points down
    s.path("M560,170 C560,52 92,52 92,160", stroke=ORANGE, sw=w2)
    s.add(S.arrow_head(92, 170, math.pi / 2, 12, ORANGE))
    s.text(326, 72, money(v2, lang), size=LABEL, role="mono", anchor="middle")
    # uses buy compute and hardware
    vu1, vu2 = P.loc["uses", "compute"], P.loc["uses", "hardware"]
    s.path("M196,364 C232,364 246,346 268,320", stroke=BLUE, sw=k * vu1)
    s.add(S.arrow_head(274, 313, math.radians(-50), 11, BLUE))
    s.text(282, 343, money(vu1, lang), size=LABEL, role="mono", anchor="start")
    s.path("M196,388 C330,388 470,388 520,322", stroke=BLUE, sw=k * vu2)
    s.add(S.arrow_head(525, 315, math.radians(-53), 11, BLUE))
    s.text(420, 360, money(vu2, lang), size=LABEL, role="mono", anchor="middle")
    # outside money (grey, dashed), each with its own unit
    rev = A["anthropic_run_rate"] + A["openai_run_rate"]       # the two labs' yearly revenue
    # each outside box: left edge, right edge, x of its arrow, two lines of text
    boxes = [
        (18, 204, 38, {"fr": ["Clients des deux labos :", money(rev, lang) + " par an"],
                       "en": ["The two labs' customers:", money(rev, lang) + " a year"]}[lang]),
        (227, 413, 360, {"fr": ["Dette : " + money(A["hyperscalers_bonds_2026"], lang), "d'obligations en 2026"],
                         "en": ["Debt: " + money(A["hyperscalers_bonds_2026"], lang), "of bonds in 2026"]}[lang]),
        (436, 622, 548, {"fr": ["États : " + money(subs, lang), "de subventions en cours"],
                         "en": ["States: " + money(subs, lang), "of current subsidies"]}[lang]),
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
    s.text(50, ly, {"fr": "achat", "en": "purchase"}[lang], size=SMALL)
    s.rect(110, ly - 6, 26, 3, fill=ORANGE)
    s.text(142, ly, {"fr": "participation", "en": "stake"}[lang], size=SMALL)
    s.line(242, ly - 4, 268, ly - 4, stroke=NEUTRAL, sw=1.3, dash="4 3")
    s.text(274, ly, {"fr": "argent extérieur", "en": "outside money"}[lang], size=SMALL)
    s.text(622, ly, {"fr": "largeur proportionnelle au montant", "en": "width proportional to amount"}[lang], size=SMALL, anchor="end")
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
    m = M()["deterministic"]["H1_mid"]  # network totals: yearly contracts counted one year, mid estimates
    row_h, top = 30, 54                 # row height, and y of the first row under the legend
    H = top + row_h * len(rt) + 104     # rows, then the axis and the two-line total
    t = {"fr": ("Ce que chaque aller-retour rend au vendeur",
                "Pour chaque paire où un vendeur détient une participation chez son client : l'achat du client au vendeur, et la part que la participation couvre."),
         "en": ("What each round trip hands back to the seller",
                "For each pair where a seller holds a stake in its customer: the customer's purchases from the seller, and the share the stake covers.")}[lang]
    s = S.Svg(W, H, *t, lang)
    x0, x1 = 226, 520                   # the bars' axis, left of the "covered / purchases" labels
    vmax = rt.purchases_back_bn.max()
    sc = (x1 - x0) / vmax               # user units per billion US dollars
    # legend: the two bar kinds, and the arrow "investor -> investee" over the logo columns
    s.rect(x0, 12, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 23, {"fr": "achats du client à l'investisseur", "en": "the investee's purchases from its investor"}[lang], size=SMALL)
    s.rect(x0, 31, 22, 12, fill=ORANGE)
    s.text(x0 + 30, 42, {"fr": "dont couverts par la participation reçue", "en": "of which covered by the stake received"}[lang], size=SMALL)
    s.text(110, 42, {"fr": "investisseur", "en": "investor"}[lang], size=SMALL, anchor="end")
    s.text(122, 42, "→", size=SMALL, anchor="middle")
    s.text(134, 42, {"fr": "client", "en": "investee"}[lang], size=SMALL)
    # vertical grid every 50 billion, up to the largest bar
    for gx in (0, 50, 100, 150, 200, 250):
        if gx <= vmax:
            s.line(x0 + gx * sc, top - 6, x0 + gx * sc, top + row_h * len(rt) - 4, stroke=S.RULE_SOFT, sw=0.8)
    # one size for both columns: a logo of median weight fills 65 % of the 28-unit slot centred on the bar
    col = min(col_size([(i, name(i, lang, nd)) for i in rt.investor], 92, 28, "end"),
              col_size([(i, name(i, lang, nd)) for i in rt.investee], 82, 28, "start"))
    for n, r in rt.iterrows():
        y = top + n * row_h             # top of the row
        logo_or_name(s, r.investor, name(r.investor, lang, nd), 18, y - 3, 92, 28, anchor="end", col=col)
        s.text(122, y + 15, "→", size=LABEL, anchor="middle")
        logo_or_name(s, r.investee, name(r.investee, lang, nd), 134, y - 3, 82, 28, anchor="start", col=col)
        # the orange part is drawn over the light blue bar, from the same origin
        s.rect(x0, y + 2, r.purchases_back_bn * sc, 18, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
        s.rect(x0, y + 2, r.roundtrip_bn * sc, 18, fill=ORANGE)
        share = r.roundtrip_bn / r.purchases_back_bn
        s.text(x0 + r.purchases_back_bn * sc + 8, y + 15,
               f"{fmt(r.roundtrip_bn, lang, 0 if r.roundtrip_bn >= 10 else 1)} / {fmt(r.purchases_back_bn, lang, 0)}  ({pct(share, lang)})",
               size=SMALL, role="mono")
    yb = top + row_h * len(rt) + 2      # the horizontal axis under the last row
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in (0, 50, 100, 150, 200, 250):
        if gx <= vmax:
            s.text(x0 + gx * sc, yb + 16, fmt(gx, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 34, BN[lang], size=SMALL, anchor="end")
    tot = {"fr": [f"Sur tout le réseau, les participations des vendeurs couvrent {money(m['roundtrip_dollars'], lang)}",
                  f"des {money(m['total_purchases'], lang)} d'achats en cours : {pct(m['roundtrip_share_of_purchases'], lang, 1)}."],
           "en": [f"Across the whole network, sellers' stakes cover {money(m['roundtrip_dollars'], lang)}",
                  f"of the {money(m['total_purchases'], lang)} of current purchases: {pct(m['roundtrip_share_of_purchases'], lang, 1)}."]}[lang]
    s.lines(18, yb + 60, tot, size=LABEL, role="serif")
    return s


# =========================================================================== 3. robustness
# the four assumptions: a yearly contract counted 1 year (H1) or 5 years (H5); an undisclosed amount set to zero
# or imputed. Each gets a marker shape and a color, so the figure reads without color too.
SCEN = [("H1_zero", "circle"), ("H1_impute", "square"), ("H5_zero", "diamond"), ("H5_impute", "triangle")]
SCEN_LAB = {"fr": {"H1_zero": "annuel compté 1 an, non publiés à zéro", "H1_impute": "annuel compté 1 an, non publiés imputés",
                   "H5_zero": "annuel compté 5 ans, non publiés à zéro", "H5_impute": "annuel compté 5 ans, non publiés imputés"},
            "en": {"H1_zero": "yearly counted 1 year, undisclosed at zero", "H1_impute": "yearly counted 1 year, undisclosed imputed",
                   "H5_zero": "yearly counted 5 years, undisclosed at zero", "H5_impute": "yearly counted 5 years, undisclosed imputed"}}
SCEN_COL = {"H1_zero": BLUE, "H1_impute": TURQUOISE, "H5_zero": PURPLE, "H5_impute": BROWN}
# (key in measures.json, unused slot, label per language), one block of the figure each
METRICS = [
    ("roundtrip_share_of_purchases", None,
     {"fr": "Part des achats couverte par une participation du vendeur", "en": "Share of purchases covered by a stake of the seller"}),
    ("fci_all_money", None,
     {"fr": "Indice de recyclage de Finn (argent qui revient à sa source)", "en": "Finn cycling index (money that returns to its source)"}),
    ("openai_coverage_all", None,
     {"fr": "Promesses d'achat d'OpenAI couvertes par les participations reçues", "en": "OpenAI's purchase promises covered by stakes received"}),
    ("anthropic_coverage_all", None,
     {"fr": "Promesses d'achat d'Anthropic couvertes par les participations reçues", "en": "Anthropic's purchase promises covered by stakes received"}),
    ("labs_share_of_purchases", None,
     {"fr": "Part des deux laboratoires dans les achats (mesure fragile)", "en": "Share of the two labs in purchases (fragile measure)"}),
]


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
    t = {"fr": ("Les mesures de la boucle bougent peu d'une hypothèse à l'autre, la concentration beaucoup",
                "Médiane et intervalle à 90 % de 2 000 tirages par hypothèse."),
         "en": ("The loop measures barely move across the four assumptions, concentration swings widely",
                "Median and 90% interval of 2,000 draws per assumption.")}[lang]
    s = S.Svg(W, H, *t, lang)
    x0, x1 = 24, 616
    vmax = 0.8                          # the axis stops at 80 %, above every interval
    X = lambda v: x0 + (x1 - x0) * v / vmax     # share (0 to 0.8) to x in user units
    for n, (key, _, lab) in enumerate(METRICS):
        y = top + n * block
        if n:
            s.line(x0, y - 22, x1, y - 22, stroke=S.RULE_SOFT, sw=0.8)
        s.text(x0, y, lab[lang], size=LABEL)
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
        s.text(cx + 30, cy, SCEN_LAB[lang][sc], size=SMALL)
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
    rows = [
        ("anthropic", {"fr": "dû dans les 12 mois suivant le 30 sept. 2026", "en": "due in the 12 months after Sept. 30, 2026"}[lang],
         a["due_next_12m_bn"], a["run_rate_revenue_bn"]),
        ("anthropic", {"fr": "moyenne annuelle jusqu'à fin 2030", "en": "yearly average until the end of 2030"}[lang],
         a["due_before_2031_bn"] / 4.25, a["run_rate_revenue_bn"]),
        ("openai", {"fr": "moyenne annuelle sur huit ans", "en": "yearly average over eight years"}[lang],
         o["declared_commitments_bn"] / 8, o["run_rate_revenue_bn"]),
    ]
    row_h, top = 74, 70
    H = top + row_h * len(rows) + 116
    t = {"fr": ("Ce que les deux laboratoires promettent de payer chaque année, face à ce qu'ils encaissent",
                "Promesses d'achat de calcul déclarées, ramenées à l'année, et chiffre d'affaires en rythme annuel."),
         "en": ("What the two labs promise to pay each year, against what they take in",
                "Declared compute purchase commitments, per year, and annualized revenue.")}[lang]
    s = S.Svg(W, H, *t, lang)
    x0, x1 = 24, 470
    vmax = 180                          # axis maximum, billions of US dollars a year, above the longest bar
    sc = (x1 - x0) / vmax
    s.text(616, top - 22, {"fr": "promesses / revenus", "en": "promises / revenue"}[lang], size=SMALL, anchor="end")
    s.rect(x0, 14, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 25, {"fr": "promesses d'achat par an", "en": "purchase promises per year"}[lang], size=SMALL)
    s.rect(x0 + 250, 14, 22, 12, fill=LIGHT[GREEN], stroke=GREEN, sw=1.0)
    s.text(x0 + 280, 25, {"fr": "chiffre d'affaires en rythme annuel", "en": "annualized revenue"}[lang], size=SMALL)
    pcol = col_size([(r[0], r[0]) for r in rows], 110, 22, "start")   # one size for the labs' headings
    for n, (lab, what, prom, rev) in enumerate(rows):
        y = top + n * row_h             # baseline of the row's heading
        # the logo's slot is centered on the capitals of the heading text, then the text follows the logo
        lw = s.logo(lab, x0, y - LABEL * S.CAP / 2 - 11, 110, 22, {"anthropic": "Anthropic", "openai": "OpenAI"}[lab],
                    size=pcol)
        s.text(x0 + lw + 10, y, what, size=LABEL)
        s.rect(x0, y + 8, prom * sc, 20, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
        s.text(x0 + prom * sc + 8, y + 23, money(prom, lang, 0), size=SMALL, role="mono")
        s.rect(x0, y + 32, rev * sc, 20, fill=LIGHT[GREEN], stroke=GREEN, sw=1.0)
        s.text(x0 + rev * sc + 8, y + 47, money(rev, lang, 0), size=SMALL, role="mono")
        ratio = prom / rev              # how many years of revenue one year of promises takes
        # two decimals under 1, one above
        s.text(616, y + 38, "× " + fmt(ratio, lang, 2 if ratio < 1 else 1), size=17, role="mono", bold=True, anchor="end")
    yb = top + row_h * len(rows) - 12
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for v in range(0, vmax + 1, 30):    # a tick every 30 billion
        s.line(x0 + v * sc, yb, x0 + v * sc, yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(x0 + v * sc, yb + 18, fmt(v, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 36, BN[lang] + {"fr": " par an", "en": " a year"}[lang], size=SMALL, anchor="end")
    note = {"fr": ["Anthropic : document déposé auprès du régulateur boursier américain (S-1/A du 10 nov. 2026).",
                   "OpenAI : 1 400 Md$ sur huit ans annoncés par son patron (nov. 2025) ; rythme annuel",
                   "de 40 Md$ rapporté par Bloomberg (août 2026). OpenAI ne publie aucun compte audité."],
            "en": ["Anthropic: filing with the US securities regulator (Form S-1/A, Nov. 10, 2026).",
                   "OpenAI: $1,400bn over eight years announced by its chief executive (Nov. 2025); annualized",
                   "revenue of $40bn reported by Bloomberg (Aug. 2026). OpenAI publishes no audited accounts."]}[lang]
    s.lines(x0, yb + 62, note, size=SMALL, role="serif")
    return s


# =========================================================================== 5. who carries the promise
def fig_exposition(lang: str) -> S.Svg:
    """Draw figure 5, who carries the two labs' promises relative to its own value.

    One row per seller whose promises received from OpenAI and Anthropic reach at least 1 % of its market value
    or last valuation, sorted by that ratio. Bars stand on a logarithmic axis from 0.01 to 10 and take the color of
    the seller's layer; a dashed outline marks a seller whose promise is only a ceiling ("up to"), with nothing firm.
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
    row_h, top = 28, 60
    H = top + row_h * len(ex) + 96
    t = {"fr": ("Qui porte les promesses des deux laboratoires, rapportées à sa propre valeur",
                "Promesses d'achat d'OpenAI et d'Anthropic reçues par chaque vendeur, divisées par sa capitalisation ou sa dernière valorisation. Échelle logarithmique."),
         "en": ("Who carries the two labs' promises, relative to its own value",
                "OpenAI's and Anthropic's purchase promises received by each seller, divided by its market value or last valuation. Logarithmic scale.")}[lang]
    s = S.Svg(W, H, *t, lang)
    x0, x1 = 140, 425
    lo, hi = math.log10(0.01), math.log10(10)  # logarithmic axis from 0.01 to 10
    # ratio to x in user units; a ratio under 0.01 is drawn at the axis' left end
    X = lambda v: x0 + (x1 - x0) * (math.log10(max(v, 0.01)) - lo) / (hi - lo)
    for v in (0.01, 0.1, 1, 10):
        s.line(X(v), top - 8, X(v), top + row_h * len(ex) - 6, stroke=S.RULE_SOFT, sw=0.8)
    s.text(x1 + 12, top - 14, {"fr": "rapport", "en": "ratio"}[lang], size=SMALL)
    col = col_size([(i, name(i, lang, nd)) for i in ex.index], x0 - 28, 26)   # one size for the column of sellers
    for n, (i, r) in enumerate(ex.iterrows()):
        y = top + n * row_h
        c = S.LAYER_COLOR[r.layer]
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 28, 26, anchor="end", col=col)
        # a low reading of zero means the promise is only a ceiling ("up to"): its bar gets a dashed outline
        ceiling_only = r.labs_over_value_low < 1e-9
        extra = 'stroke-dasharray="4 2"' if ceiling_only else ""
        s.rect(X(0.01), y + 2, X(r.labs_over_value_mid) - X(0.01), 17, fill=LIGHT[c], stroke=c, sw=1.1, extra=extra)
        rv = r.labs_over_value_mid
        # more decimals for small ratios, so that each one keeps two significant figures
        txt = "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1)
        s.text(x1 + 12, y + 15, txt, size=SMALL, role="mono")
        s.text(616, y + 15, f"{fmt(r.inflow_labs_mid, lang, 0 if r.inflow_labs_mid >= 10 else 1)} / {fmt(r.value_bn_usd, lang, 0 if r.value_bn_usd >= 10 else 1)}",
               size=SMALL, role="mono", anchor="end")
    yb = top + row_h * len(ex) - 2
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for v, lab in ((0.01, "0,01" if lang == "fr" else "0.01"), (0.1, "0,1" if lang == "fr" else "0.1"), (1, "1"), (10, "10")):
        s.text(X(v), yb + 16, lab, size=SMALL, role="mono", anchor="middle")
    s.text(616, top - 32, {"fr": "promis / valeur", "en": "promised / value"}[lang], size=SMALL, anchor="end")
    s.text(616, top - 14, BN[lang], size=SMALL, anchor="end")
    ly = yb + 40
    xx = 24
    # legend on one line: each entry is placed after the measured width of the previous one
    for lay in ("compute", "hardware", "models"):
        c = S.LAYER_COLOR[lay]
        s.rect(xx, ly - 10, 20, 12, fill=LIGHT[c], stroke=c, sw=1.1)
        s.text(xx + 26, ly, LAYER[lang][lay], size=SMALL)
        xx += 26 + S.width(LAYER[lang][lay], SMALL) + 22
    s.rect(xx, ly - 10, 20, 12, fill="#FFFFFF", stroke=NEUTRAL, sw=1.1, extra='stroke-dasharray="4 2"')
    s.text(xx + 26, ly, {"fr": "plafond seul (« jusqu'à »), rien de ferme", "en": "ceiling only (“up to”), nothing firm"}[lang], size=SMALL)
    s.text(24, ly + 24, {"fr": "Amazon, Microsoft et Google sont rangés au calcul ; le groupe Musk loue ses puces à Anthropic.",
                         "en": "Amazon, Microsoft and Google sit in compute; the Musk group rents its chips to Anthropic."}[lang],
           size=SMALL, role="serif")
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
    if k == n:
        return {"fr": "chiffré" + ("s" if n > 1 else ""), "en": "priced"}[lang]
    if k == 0:
        return {"fr": "aucun chiffré", "en": "none priced"}[lang]
    return {"fr": f"{k} chiffré" + ("s" if k > 1 else ""), "en": f"{k} priced"}[lang]


def fig_etats(lang: str) -> S.Svg:
    """Draw figure 6, public money by kind and by layer, then who pays, country by country.

    A grid crosses five kinds of public money (rows) with six columns: hardware, other compute, compute renters
    (framed in dashed red), models, uses and state to state. Each cell holds a disc whose area is proportional to the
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
    fs = fs[fs.current].copy()
    # column of each flow: the receiving company's layer; a receiver outside the nodes is a state or a public
    # project; the renters get their own column
    fs["col"] = fs.company.map(nd.layer).fillna("public")
    fs.loc[fs.company.isin(RENTERS), "col"] = "renters"
    # amount: stock plus one year of yearly money, billions of US dollars (NaN when either part is missing)
    fs["v"] = (fs.stock_mid + fs.yearly_mid)
    types = ["subsidy", "public_purchase", "equity_or_commitment", "portfolio", "national_purchases"]
    TL = {"fr": {"subsidy": ["Subvention"], "public_purchase": ["Achat ou", "contrat public"],
                 "equity_or_commitment": ["Participation", "ou engagement"], "portfolio": ["Portefeuille coté", "d'un fonds"],
                 "national_purchases": ["Achats d'un pays", "(la Chine)"]},
          "en": {"subsidy": ["Subsidy"], "public_purchase": ["Public purchase", "or contract"],
                 "equity_or_commitment": ["Stake or", "commitment"], "portfolio": ["Listed holdings", "of a fund"],
                 "national_purchases": ["A country's", "purchases (China)"]}}[lang]
    TC = {"subsidy": PURPLE, "public_purchase": BLUE, "equity_or_commitment": ORANGE, "portfolio": BROWN,
          "national_purchases": TURQUOISE}
    cols = ["hardware", "compute", "renters", "models", "uses", "public"]
    CL = {"fr": {"hardware": ["Matériel"], "compute": ["Autre", "calcul"], "renters": ["Loueurs", "de calcul"],
                 "models": ["Modèles"], "uses": ["Usages"], "public": ["État", "à État"]},
          "en": {"hardware": ["Hardware"], "compute": ["Other", "compute"], "renters": ["Compute", "renters"],
                 "models": ["Models"], "uses": ["Uses"], "public": ["State", "to state"]}}[lang]
    x0, cw = 172, 74                    # x of the first column and column width
    top, rh = 96, 88                    # y of the first row and row height
    H = top + rh * len(types) + 78
    t = {"fr": ("L'argent public de l'IA entre par les deux extrémités de la chaîne",
                "Flux en cours d'un État ou d'un véhicule public vers une entreprise, par nature d'argent et par couche."),
         "en": ("Public AI money enters at both ends of the chain",
                "Current flows from a state or a public vehicle to a company, by kind of money and by layer.")}[lang]
    s = S.Svg(W, H, *t, lang)
    vmax = float(fs.groupby(["money_type", "col"]).v.sum().max())  # the largest cell gets the largest disc
    rmax = 20.0                         # radius of that disc, in user units
    j_r = cols.index("renters")
    # dashed red frame around the renters' column, the one the text discusses
    s.rect(x0 + cw * j_r + 3, top - 62, cw - 6, rh * len(types) + 60, fill="none", stroke=RED, sw=1.2, rx=4,
           extra='stroke-dasharray="5 3"')
    for j, c in enumerate(cols):
        cx = x0 + cw * j + cw / 2
        s.lines(cx, top - 44, CL[c], size=SMALL, bold=True, anchor="middle", lead=1.15)
    for i, ty in enumerate(types):
        y = top + i * rh
        if i:
            s.line(24, y - 4, 616, y - 4, stroke=S.RULE_SOFT, sw=0.8)
        rows = TL[ty]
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
                lab = money(tot, lang, 0 if tot >= 10 else 1)
                s.text(cx, cy - r - 5, lab, size=12.5, role="mono", anchor="middle")   # above, as in every cell
            n, k = len(g), int(g.disclosed.sum())
            s.text(cx, y + rh - 22, {"fr": f"{n} flux", "en": f"{n} flow" + ("s" if n > 1 else "")}[lang], size=12.5, anchor="middle")
            s.text(cx, y + rh - 8, priced_count(n, k, lang), size=12.5, anchor="middle")
    yb = top + rh * len(types)
    note = {"fr": "Aire du disque proportionnelle au montant publié. Les achats d'un pays ne sont pas de l'argent public : ils sont gardés à part.",
            "en": "Disc area proportional to the published amount. A country's purchases are not public money: they are kept apart."}[lang]
    ny = s.lines(24, yb + 26, S.wrap(note, 592, SMALL, "serif"), size=SMALL, role="serif")
    # who sits in the two compute columns: their logos, not their names
    groups = [({"fr": "Loueurs de calcul :", "en": "Compute renters:"}[lang], RENTERS),
              ({"fr": "Autre calcul :", "en": "Other compute:"}[lang], OTHER_COMPUTE)]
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
    al = al[al.current & (al.money_type != "national_purchases")].copy()
    # here an undisclosed amount counts as zero, so a country with only such flows totals 0 and shows "–"
    al["v"] = al.stock_mid.fillna(0) + al.yearly_mid.fillna(0)
    al = net_of_tranches(al, "v")                     # Japan's tranche for SB Energy is inside its $550 bn pledge
    byc = al.groupby("country").agg(v=("v", "sum"), n=("flow_id", "size"),
                                    label=(f"country_{lang}", "first")).sort_values(["v", "n"], ascending=False)
    # each country's vehicles, in order of first appearance and without repeats
    veh = al.groupby("country").vehicle.agg(lambda x: list(dict.fromkeys(x)))
    py = ny + 34
    s.text(24, py, {"fr": "Qui paie : argent public en cours, par pays (hors achats de la Chine)",
                    "en": "Who pays: current public money, by country (China's purchases left out)"}[lang],
           size=SMALL, bold=True)
    s.text(616, py, BN[lang], size=SMALL, anchor="end")
    cellw, ch, fh = 300, 24, 12.0       # cell width, row height, flag height
    rows_n = (len(byc) + 1) // 2        # two columns: the first one takes the extra row when the count is odd
    for k, (c, r) in enumerate(byc.iterrows()):
        # countries fill the left column top to bottom, then the right one
        cx = 24 + (k // rows_n) * (cellw + 4)
        cy = py + 12 + (k % rows_n) * ch
        if k % rows_n:
            s.line(cx, cy, cx + cellw - 12, cy, stroke=S.RULE_SOFT, sw=0.6)
        flags = c.split("_") if c == "france_emirats" else [c]     # a joint project shows both flags
        fx = cx + 50 - sum(fh * S.flag_ratio(f) for f in flags) - 3 * (len(flags) - 1)   # flags flush right
        for f in flags:
            # the flag's width plus a 3-unit gap
            fx += s.flag(f, fx, cy + 6, fh, {"fr": "drapeau : ", "en": "flag: "}[lang] + r.label) + 3
        tx = cx + 54                          # names aligned, whatever the flags' proportions
        short = {"emirats": {"fr": "Émirats", "en": "UAE"}}.get(c, {}).get(lang, r.label)
        s.text(tx, cy + 16.5, short, size=SMALL)
        lx = tx + S.width(short, SMALL) + 8
        for v_ in veh[c]:
            # a vehicle named after its own country is the state itself: no logo for it
            if v_ != c and S.has_logo(v_):
                # a fund's logo ranks below its country's name: a smaller shared size than a row label's
                fsz, ffl = S.text_size(SMALL, emblem=1.6)        # 1.6 cap heights instead of 2.3
                lx += s.logo(v_, lx, cy + 16.5 - SMALL * S.CAP / 2 - fsz / 2, 60, fsz, VEHICLE_NAMES.get(v_, v_),
                             size=fsz, min_height=ffl) + 6
        assert lx - 6 < cx + cellw - 12 - 32, (c, lx)  # the logos never reach the amount
        # an en dash stands for current flows whose amount is not published
        amt = fmt(r.v, lang, 0 if r.v >= 10 else 1) if r.v > 0 else "–"
        s.text(cx + cellw - 12, cy + 16.5, amt, size=SMALL, role="mono", anchor="end")
    s.h = py + 12 + rows_n * ch + 26    # the figure ends under the table and its one-line note
    s.text(24, s.h - 10, {"fr": "– : flux en cours, aucun montant publié. Logos : fonds et véhicules publics de chaque pays.",
                          "en": "–: current flows, no amount published. Logos: each country's funds and public vehicles."}[lang],
           size=12.5, role="serif")
    return s


# =========================================================================== 7. two bubbles, two paths of the loss
# the three columns: color and (year, kind of bubble) per language
BUB_COLS = [
    (BLUE, {"fr": ("2000", "bulle industrielle"), "en": ("2000", "industrial bubble")}),
    (PURPLE, {"fr": ("2008", "bulle financière"), "en": ("2008", "financial bubble")}),
    (ORANGE, {"fr": ("2026", "l'IA aujourd'hui"), "en": ("2026", "AI today")}),
]
BUB_ROWS = {"fr": ["Qui finance", "Qui porte la perte", "Par où la perte se propage", "Ce qui reste"],
            "en": ["Who finances", "Who bears the loss", "How the loss spreads", "What remains"]}
# BUB_TEXT[lang][column][row]: the text of each box, the rows in the order of BUB_ROWS
BUB_TEXT = {
    "fr": [
        ["Des actionnaires et le capital-risque paient les jeunes pousses. Les opérateurs télécoms empruntent pour poser la fibre.",
         "Les actionnaires, qui peuvent tout perdre sans rien devoir. Les créanciers des télécoms, qui récupèrent peu.",
         "La Bourse chute, les ménages actionnaires dépensent moins. Les fournisseurs qui avaient prêté à leurs clients tombent avec eux.",
         "La fibre, rachetée à bas prix et réutilisée par d'autres. Des survivants comme Amazon."],
        ["Des banques prêtent aux ménages contre leur maison, puis revendent ces prêts en titres. Elles se financent à court terme.",
         "Des banques et des véhicules très endettés. Une petite baisse des prix efface leurs fonds propres.",
         "Ventes forcées, prêts entre banques gelés, crédit coupé aux entreprises saines, chômage, puis nouveaux défauts.",
         "Des maisons saisies, un crédit abîmé pendant des années, des banques renflouées par l'État."],
        ["La trésorerie des géants d'abord. Puis, de plus en plus, la dette : obligations, véhicules hors bilan, crédit privé.",
         "Les actionnaires des géants et des laboratoires. Les obligataires, les fonds de crédit privé, les loueurs de calcul.",
         "Les cours chutent. Les prêteurs des véhicules et des loueurs perdent. Les banques financent ces prêteurs par des lignes de crédit.",
         "Des bâtiments, des raccordements électriques, des modèles. Des puces qui s'usent en quelques années."],
    ],
    "en": [
        ["Shareholders and venture capital fund the start-ups. Telecom carriers borrow to lay fiber.",
         "Shareholders, who can lose everything without owing anything. The carriers' creditors, who recover little.",
         "Share prices fall and shareholding households spend less. Suppliers that lent to their customers fall with them.",
         "The fiber, bought cheap and reused by others. Survivors such as Amazon."],
        ["Banks lend to households against their homes, then sell the loans on as securities. They fund themselves short term.",
         "Banks and vehicles running on borrowed money. A small fall in prices wipes out their capital.",
         "Fire sales, frozen lending between banks, credit cut to healthy firms, job losses, then new defaults.",
         "Repossessed homes, credit damaged for years, banks rescued by the state."],
        ["The giants' cash first. Then, more and more, debt: bonds, off-balance-sheet vehicles, private credit.",
         "Shareholders of the giants and the labs. Bondholders, private credit funds, compute renters.",
         "Share prices fall. Lenders to the vehicles and to the renters lose money. Banks fund these lenders through credit lines.",
         "Buildings, grid connections, models. Chips that wear out within a few years."],
    ],
}


def fig_bulles(lang: str) -> S.Svg:
    """Draw figure 7, two bubbles and two paths of the loss, and where AI stands.

    Three columns (2000, the industrial bubble; 2008, the financial bubble; AI in 2026) of four boxes each, linked
    by arrows: who finances, who bears the loss, how the loss spreads, what remains. The texts come from BUB_TEXT,
    wrapped with the real font; each row of boxes is as tall as its longest text.

    Parameters
    ----------
    lang : str
        Language of the figure: ``"fr"`` for French, ``"en"`` for English.

    Returns
    -------
    S.Svg
        The figure, ready for ``S.save``.
    """
    t = {"fr": ("Deux bulles, deux chemins de la perte : où se place l'IA",
                "Pour 2000, 2008 et l'IA de 2026 : qui finance, qui porte la perte, par où elle se propage, ce qui reste."),
         "en": ("Two bubbles, two paths of the loss: where AI stands",
                "For 2000, 2008 and the AI of 2026: who finances, who bears the loss, how it spreads, what remains.")}[lang]
    x0, gap, n = 18, 12, len(BUB_COLS)
    cw = (W - 2 * x0 - gap * (n - 1)) / n       # three equal columns across the width, 12 units apart
    pad, lead, size = 9, 16.0, 13.0             # inner padding, distance between baselines, font size
    lab_h = 20                                  # height of a box's bold heading
    wrapped = [[S.wrap(BUB_TEXT[lang][c][r], cw - 2 * pad, size, "serif") for r in range(4)] for c in range(n)]
    # every box of one row is as tall as the row's longest text, so the three columns stay aligned
    row_h = [lab_h + pad + max(len(wrapped[c][r]) for c in range(n)) * lead + 2 for r in range(4)]
    head_h, arrow = 52, 22                      # height of the year box, and of the gap holding an arrow
    top = 14
    H = top + head_h + 10 + sum(row_h) + arrow * 3 + 16
    s = S.Svg(W, H, *t, lang)
    for c, (col, head) in enumerate(BUB_COLS):
        cx = x0 + c * (cw + gap)
        year, kind = head[lang]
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
            s.text(cx + pad, y + 17, BUB_ROWS[lang][r], size=SMALL, bold=True)
            # lines() takes the lead in multiples of the font size
            s.lines(cx + pad, y + lab_h + pad + 8, wrapped[c][r], size=size, lead=lead / size, role="serif")
            y += row_h[r] + arrow
    return s

# =========================================================================== 8. who borrows for AI, how much, from whom
# kinds of lender, in the order the bars stack them from the left
LENDER_TYPES = ["bond_market", "bank", "private_credit", "supplier", "undisclosed"]
LENDER_COL = {"bond_market": BLUE, "bank": PURPLE, "private_credit": ORANGE, "supplier": BROWN, "undisclosed": NEUTRAL}
LENDER_LAB = {"fr": {"bond_market": "marché obligataire", "bank": "banques", "private_credit": "crédit privé",
                     "supplier": "fournisseurs", "undisclosed": "non publié"},
              "en": {"bond_market": "bond market", "bank": "banks", "private_credit": "private credit",
                     "supplier": "suppliers", "undisclosed": "not published"}}
# lenders the sources name, whose logo may stand for them in the strip under the bars
NAMED_LENDERS = ["jpmorgan", "pimco", "goldman_sachs", "citi", "valor", "macquarie", "morgan_stanley", "mufg",
                 "blackstone", "brookfield"]
DEBT_NAMES = {"softbank": {"fr": "SoftBank", "en": "SoftBank"}}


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


def col_size(items: list[tuple[str, str]], w: float, h: float, anchor: str = "end") -> float:
    """Return the shared size of a column of logos facing bars (svg.column_size), each in a w x h slot.

    Actors without a logo are left out of the computation.

    Parameters
    ----------
    items : list[tuple[str, str]]
        One (actor id, printed name) pair per row of the column.
    w : float
        Width of each slot, in user units.
    h : float
        Height of each slot, in user units.
    anchor : str, optional
        Alignment of the logos in their slots; ``"end"`` lets an emblem carry its name (see ``logo_entry``).
        Default ``"end"``.

    Returns
    -------
    float
        The shared size.
    """
    return S.column_size([logo_entry(i, lab, anchor) for i, lab in items if S.has_logo(i)], w, h)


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


def fig_dette(lang: str) -> S.Svg:
    """Draw figure 8, who borrows for AI, how much, and from whom.

    One row per final borrower, sorted by its AI-linked debt (mid reading). The bar is split by type of lender;
    a line runs from the low reading to the high one. Three columns give the amount in billions of US dollars, the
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
    assert np.allclose(by_type.sum(axis=1).reindex(bb.index), bb.debt_mid, atol=1e-6)
    nd = nodes()
    nm = lambda i: DEBT_NAMES.get(i, {}).get(lang) or name(i, lang, nd)
    row_h, top = 32, 92
    # the lenders named by the sources, by amount lent, largest first
    lt = pd.read_csv(TAB / "debt_by_lender.csv")
    lt = lt[lt.lender_id.isin(NAMED_LENDERS)].groupby("lender_id", sort=False).bn_mid.sum().sort_values(ascending=False)
    lenders_w_logo = [i for i in lt.index if S.has_logo(i)]
    H = top + row_h * len(bb) + 214
    t = {"fr": ("Qui emprunte pour l'IA, combien, et auprès de qui",
                "Dette liée à l'IA due aujourd'hui, par emprunteur final, découpée par type de prêteur ; trait de la lecture basse à la haute ; part gagée sur des puces ou des centres de données ; part hors bilan."),
         "en": ("Who borrows for AI, how much, and from whom",
                "AI-linked debt owed today, by final borrower, split by type of lender; line from the low to the high reading; share secured on chips or data centers; share off the balance sheet.")}[lang]
    s = S.Svg(W, H, *t, lang)
    x0, x1 = 128, 418
    vmax = 50 * math.ceil(bb.debt_high.max() / 50)     # axis maximum: the highest reading, rounded up to 50
    sc = (x1 - x0) / vmax
    # legend: lender types, then the interval
    lx, ly = 18, 20
    s.text(lx, ly, {"fr": "Prêteur :", "en": "Lender:"}[lang], size=SMALL, bold=True)
    lx += S.width({"fr": "Prêteur :", "en": "Lender:"}[lang], SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        s.rect(lx, ly - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(lx + 23, ly, LENDER_LAB[lang][ty], size=SMALL)
        lx += 23 + S.width(LENDER_LAB[lang][ty], SMALL) + 14
    ly2 = ly + 21
    # the interval's legend: a horizontal line with a short vertical tick at each end
    s.line(18, ly2 - 4, 44, ly2 - 4, stroke=INK, sw=1.1)
    s.line(18, ly2 - 9, 18, ly2 + 1, stroke=INK, sw=1.1)
    s.line(44, ly2 - 9, 44, ly2 + 1, stroke=INK, sw=1.1)
    s.text(52, ly2, {"fr": "de la lecture basse (dette directement liée à l'IA, montants fermes) à la haute",
                     "en": "from the low reading (debt tied directly to AI, firm amounts) to the high one"}[lang], size=SMALL)
    s.text(52, ly2 + 17, {"fr": "(avec la dette plus ancienne des mêmes bilans et les lignes non tirées)",
                          "en": "(with the older debt of the same balance sheets and undrawn lines)"}[lang], size=SMALL)
    # column heads
    cA, cB, cC = 442, 512, 598          # centers of the three right columns: amount, secured share, off-balance
    hy = top - 12
    s.text(cA, hy, BN[lang], size=SMALL, anchor="middle")
    s.lines(cB, hy - 15, {"fr": ["gagée puces", "ou centres"], "en": ["secured on", "chips or DCs"]}[lang], size=SMALL,
            anchor="middle", lead=1.1)
    s.lines(cC, hy - 15, {"fr": ["hors", "bilan"], "en": ["off balance", "sheet"]}[lang], size=SMALL, anchor="middle",
            lead=1.1)
    for gx in range(0, int(vmax) + 1, 50):
        s.line(x0 + gx * sc, top - 4, x0 + gx * sc, top + row_h * len(bb) - 4, stroke=S.RULE_SOFT, sw=0.8)
    dash = {"fr": "–", "en": "–"}[lang]
    col = col_size([(i, nm(i)) for i in bb.index], x0 - 30, 28)      # one size for the column of borrowers
    for n, (i, r) in enumerate(bb.iterrows()):
        y = top + n * row_h
        logo_or_name(s, i, nm(i), 18, y - 2, x0 - 30, 28, anchor="end", col=col)
        xx = x0
        # stacked bar: one segment per kind of lender, each starting where the previous one ended
        for ty in LENDER_TYPES:
            v = by_type.loc[i].get(ty, 0.0) if i in by_type.index else 0.0
            if v > 0:
                s.rect(xx, y + 4, v * sc, 16, fill=LENDER_COL[ty])
                xx += v * sc
        ym = y + 12                     # the interval line crosses the middle of the bar
        a, b = x0 + r.debt_low * sc, x0 + r.debt_high * sc
        s.line(a, ym, b, ym, stroke=INK, sw=1.1)
        s.line(a, ym - 6, a, ym + 6, stroke=INK, sw=1.1)
        s.line(b, ym - 6, b, ym + 6, stroke=INK, sw=1.1)
        s.text(cA, y + 16, fmt(r.debt_mid, lang, 0 if r.debt_mid >= 10 else 1), size=SMALL, role="mono", anchor="middle")
        sec = secured.get(i, 0.0) / r.debt_mid
        off = r.off_balance_mid / r.debt_mid
        # a share under 0.5 % would print as 0 %: an en dash is written instead
        s.text(cB, y + 16, pct(sec, lang) if sec > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        s.text(cC, y + 16, pct(off, lang) if off > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
    yb = top + row_h * len(bb) - 2
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in range(0, int(vmax) + 1, 50):
        s.line(x0 + gx * sc, yb, x0 + gx * sc, yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(x0 + gx * sc, yb + 18, fmt(gx, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 34, BN[lang], size=SMALL, anchor="end")
    tot, sh = dj["totals"]["ai_debt"], dj["shares_mid"]        # totals (low, mid, high) and shares, results/debt.json
    ty = yb + 60
    tot_txt = {"fr": [f"En tout : {money(tot['mid'], lang)} (de {money(tot['low'], lang)} à {money(tot['high'], lang)}). "
                      f"{pct(sh['by_lender_type']['bond_market'], lang)} vient du marché obligataire,",
                      f"{pct(sh['gpu_or_data_center'], lang)} est gagée sur des puces ou des centres de données, "
                      f"{pct(sh['off_balance'], lang)} est hors bilan."],
               "en": [f"In all: {money(tot['mid'], lang)} (from {money(tot['low'], lang)} to {money(tot['high'], lang)}). "
                      f"{pct(sh['by_lender_type']['bond_market'], lang)} comes from the bond market,",
                      f"{pct(sh['gpu_or_data_center'], lang)} is secured on chips or data centers, "
                      f"{pct(sh['off_balance'], lang)} is off the balance sheet."]}[lang]
    s.lines(18, ty, tot_txt, size=LABEL, role="serif")
    ab = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    note = {"fr": f"{name('anthropic', lang, nd)} et {name('openai', lang, nd)} n'empruntent pas en leur nom : les {money(ab.loc['anthropic', 'debt_mid'], lang)} "
                  f"d'{name('anthropic', lang, nd)} sont empruntés par des véhicules qui achètent les puces et bâtissent le campus qu'il loue. Leurs lignes non tirées "
                  f"({money(ab.loc['anthropic', 'undrawn_high'], lang)} et {money(ab.loc['openai', 'undrawn_high'], lang)}) "
                  f"ne comptent que dans la lecture haute. SoftBank emprunte pour financer ses parts dans OpenAI ; le groupe Musk réunit SpaceX, xAI, X et Tesla.",
            "en": f"{name('anthropic', lang, nd)} and {name('openai', lang, nd)} borrow nothing in their own name: {name('anthropic', lang, nd)}'s "
                  f"{money(ab.loc['anthropic', 'debt_mid'], lang)} is borrowed by vehicles that buy the chips and build the campus it rents. Their undrawn lines "
                  f"({money(ab.loc['anthropic', 'undrawn_high'], lang)} and {money(ab.loc['openai', 'undrawn_high'], lang)}) "
                  f"count only in the high reading. SoftBank borrows to fund its OpenAI stake; the Musk group gathers SpaceX, xAI, X and Tesla."}[lang]
    ny = s.lines(18, ty + 40, S.wrap(note, 604, SMALL, "serif"), size=SMALL, role="serif")
    # the named lenders, by amount lent (logo when one exists, else the name)
    sy = ny + 30
    s.text(18, sy, {"fr": "Prêteurs nommés par les sources, par montant prêté :",
                    "en": "Lenders named by the sources, by amount lent:"}[lang], size=SMALL, bold=True)
    labels = pd.read_csv(TAB / "debt_by_lender.csv").drop_duplicates("lender_id").set_index("lender_id").lender_label
    labels = labels.str.replace(" Asset Management", "", regex=False)    # shorter names for narrow cells
    xx, yy, cellw = 18, sy + 12, 120    # five cells of 120 units per row
    lcol = col_size([(i, labels[i]) for i in lt.index], cellw - 30, 30, "start")   # one size for every lender
    for k, (i, v) in enumerate(lt.items()):
        cx = 18 + (k % 5) * cellw       # left to right, then the next row, 50 units lower
        cy = yy + (k // 5) * 50
        logo_or_name(s, i, labels[i], cx, cy, cellw - 30, 30, anchor="start", size=SMALL, col=lcol)
        s.text(cx, cy + 42, money(v, lang, 0 if v >= 10 else 1), size=12.5, role="mono")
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
    return pd.read_csv(DATA_CUR / "external_anchors.csv").set_index("key").value.astype(float)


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

    These are the title, the description, the reading note and the last link (US growth).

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
    d = {"fr": {
        "title": f"Si {lab} cessait de payer : qui attend son argent et ce que chacun doit déjà",
        "desc": (f"Promesses d'achat en cours d'{lab} (un an pour les contrats annuels), vendeur par vendeur ; part "
                 f"d'{lab} dans tout ce que les acheteurs du relevé promettent à ce vendeur ; promesse rapportée à la "
                 f"valeur du vendeur en Bourse ou à sa dernière valorisation ; dette liée à l'IA que le vendeur doit "
                 f"aujourd'hui, par type de prêteur ; part de l'informatique dans la croissance américaine."),
        "heads": (["promis par", f"{lab}, {BN[lang]}"], ["part", f"d'{lab}"], ["promis", "/ valeur"],
                  ["dette liée à l'IA", f"du vendeur, {BN[lang]}"]),
        "lender": "Prêteur de la dette :",
        "total": f"{money(tot, lang)} promis en tout",
        "gdp_head": "Le dernier maillon, l'économie américaine (troisième trimestre 2026, rythme annuel)",
        "gdp_bar": (f"croissance du PIB : {fmt(g, lang, 1)} %",
                    f"dont matériel informatique et logiciel : {fmt(it, lang, 2)} point, {pct(it / g, lang)}"),
        "note": (f"Lecture : {lab} a promis {money(o.promised_mid, lang)} à Oracle, {pct(o.share_of_seller_inflow, lang)} "
                 f"de tout ce que les acheteurs du relevé lui promettent, l'équivalent de {fmt(o.promised_over_value, lang, 2)} "
                 f"fois sa valeur en Bourse ; Oracle doit déjà {money(o.debt_mid, lang)} de dette liée à l'IA. Le relevé "
                 f"ne prédit aucun défaut. Il montre qui attend l'argent d'{lab}, pour quel montant et ce que chacun "
                 f"doit déjà. La part de l'informatique compte aussi le matériel et le logiciel sans lien avec l'IA. "
                 f"Sources : relevé au 1er décembre 2026, base de la dette, Bureau of Economic Analysis.")},
        "en": {
        "title": f"If {lab} stopped paying: who is waiting for its money and what each one already owes",
        "desc": (f"{lab}'s current purchase promises (one year for yearly contracts), seller by seller; {lab}'s share "
                 f"of everything the buyers in the dataset promise that seller; the promise over the seller's market "
                 f"value or last valuation; the AI-linked debt the seller owes today, by type of lender; the share of "
                 f"information technology in US growth."),
        "heads": (["promised by", f"{lab}, {BN[lang]}"], [f"{lab}'s", "share"], ["promised", "/ value"],
                  ["seller's AI-linked", f"debt, {BN[lang]}"]),
        "lender": "Lender of the debt:",
        "total": f"{money(tot, lang)} promised in all",
        "gdp_head": "The last link, the US economy (third quarter of 2026, annual rate)",
        "gdp_bar": (f"GDP growth: {fmt(g, lang, 1)}%",
                    f"of which IT equipment and software: {fmt(it, lang, 2)} points, {pct(it / g, lang)}"),
        "note": (f"Reading: {lab} has promised {money(o.promised_mid, lang)} to Oracle, {pct(o.share_of_seller_inflow, lang)} "
                 f"of everything the buyers in the dataset promise it, the equivalent of {fmt(o.promised_over_value, lang, 2)} "
                 f"times its market value; Oracle already owes {money(o.debt_mid, lang)} of AI-linked debt. The dataset "
                 f"predicts no default. It shows who is waiting for {lab}'s money, how much and what each one already "
                 f"owes. The IT share also counts equipment and software unrelated to AI. Sources: dataset as of "
                 f"1 December 2026, debt database, Bureau of Economic Analysis.")}}[lang]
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
    row_h, top = 34, 98
    n = len(ch)
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)  # height 100 for now, set at the end
    # legend: lender types, as in the debt figure
    lx, ly = 18, 20
    s.text(lx, ly, tx["lender"], size=SMALL, bold=True)
    lx += S.width(tx["lender"], SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        # the legend wraps to a new line when the next entry would pass the right margin
        if lx + 23 + S.width(LENDER_LAB[lang][ty], SMALL) > W - 18:
            lx, ly = 18, ly + 20
        s.rect(lx, ly - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(lx + 23, ly, LENDER_LAB[lang][ty], size=SMALL)
        lx += 23 + S.width(LENDER_LAB[lang][ty], SMALL) + 14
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
                 col=col_size([(CHAIN_LAB, name(CHAIN_LAB, lang, nd))], 90, 34))
    s.lines(59, yc + 14, S.wrap(tx["total"], 84, SMALL, "sans"), size=SMALL, anchor="middle")
    y0 = yc - hn / 2                    # where the next band leaves the node; bands stack from its top
    dmax = ch.debt_mid.max()
    sc = 78 / dmax                      # the largest debt bar is 78 units long
    col = col_size([(i, name(i, lang, nd)) for i in ch.index], xl1 - xl0, 24, anchor="start")
    for j, (i, r) in enumerate(ch.iterrows()):
        y = top + j * row_h
        c = S.LAYER_COLOR[r.layer]
        t = max(r.promised_mid * k, 1.2)   # band thickness, never under 1.2 units
        ym = y + 10
        a0, a1 = y0, y0 + t                       # band edge at the node
        b0, b1 = ym - t / 2, ym + t / 2           # band edge at the seller
        xm = (xn + 7 + xl0 - 6) / 2
        # a ribbon: two cubic curves (control points at mid-distance xm, so each leaves and arrives horizontal)
        # joined by vertical edges at the seller and at the node
        s.path(f"M{xn + 7:.2f},{a0:.2f} C{xm:.2f},{a0:.2f} {xm:.2f},{b0:.2f} {xl0 - 6:.2f},{b0:.2f} "
               f"L{xl0 - 6:.2f},{b1:.2f} C{xm:.2f},{b1:.2f} {xm:.2f},{a1:.2f} {xn + 7:.2f},{a1:.2f} Z",
               fill=LIGHT[c], stroke=c, sw=0.6)
        y0 += t
        logo_or_name(s, i, name(i, lang, nd), xl0, y - 2, xl1 - xl0, 24, anchor="start", col=col)
        base = y + 15
        v = r.promised_mid
        s.text(cA, base, fmt(v, lang, 0 if v >= 10 else 1), size=SMALL, role="mono", anchor="end")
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
    c = pd.read_csv(DATA_CUR / "hyperscaler_cash.csv", parse_dates=["period_end"])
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

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    dict[str, object]
        The keys ``title``, ``desc``, ``legend`` (three entries), ``last`` (a two-line column head) and ``note``.
    """
    return {"fr": {
        "title": "Ce que les géants du cloud encaissent et ce qu'ils dépensent pour bâtir",
        "desc": ("Chaque trimestre depuis 2024, pour Amazon, Alphabet, Oracle, Meta et Microsoft : l'argent que "
                 "l'activité fait rentrer (barres) et l'argent dépensé en terrains, bâtiments et serveurs (trait), en "
                 "milliards de dollars, d'après les comptes déposés auprès du gendarme boursier américain (SEC). En "
                 "rouge, ce que la dépense dépasse."),
        "legend": ("encaissé par l'activité", "dépensé pour bâtir", "dépense au-delà de l'encaissé"),
        "last": ["écart du dernier", f"trimestre, {BN[lang]}"],
        "note": ("Encaissé par l'activité : flux de trésorerie d'exploitation, ce que les ventes rapportent une fois "
                 "payés salaires, fournisseurs et impôts. Dépensé pour bâtir : achats d'immobilisations (terrains, "
                 "bâtiments, serveurs), hors contrats de location. Quand le trait passe au-dessus de la barre, "
                 "l'entreprise bâtit plus que son activité ne lui rapporte et comble l'écart avec sa trésorerie, des "
                 "emprunts ou des actions. Les trimestres d'Oracle finissent en février, mai, août et novembre, ceux "
                 "de Microsoft suivent un exercice qui commence en juillet. Amazon publie un écart un peu moindre : "
                 "il déduit aussi ce que lui rapportent les ventes de matériel et les aides reçues. Sources : 10-Q et "
                 "10-K déposés à la SEC, lus au 3 décembre 2026. Google désigne sa maison mère, Alphabet.")},
        "en": {
        "title": "What the cloud giants take in and what they spend to build",
        "desc": ("Every quarter since 2024, for Amazon, Alphabet, Oracle, Meta and Microsoft: the cash the business "
                 "brings in (bars) and the cash spent on land, buildings and servers (line), in billions of dollars, "
                 "from the accounts filed with the US Securities and Exchange Commission (SEC). In red, what the "
                 "spending exceeds."),
        "legend": ("taken in by the business", "spent to build", "spending beyond what came in"),
        "last": ["gap in the last", f"quarter, {BN[lang]}"],
        "note": ("Taken in by the business: operating cash flow, what sales bring in once wages, suppliers and taxes "
                 "are paid. Spent to build: purchases of property and equipment (land, buildings, servers), leases "
                 "left out. When the line rises above the bar, the company builds more than its business brings in "
                 "and fills the gap with its cash, with loans or with shares. Oracle's quarters end in February, "
                 "May, August and November; Microsoft's fiscal year starts in July. Amazon publishes a slightly "
                 "smaller gap: it also deducts what equipment sales and incentives bring in. Sources: 10-Q and 10-K "
                 "filings with the SEC, read on 3 December 2026. Google stands for its parent company, Alphabet.")}}[lang]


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
        if k == 0:
            s.rect(lx, ly - 11, 12, 13, fill=LIGHT[GREEN], stroke=GREEN, sw=1.0)
            w = 12
        elif k == 1:
            s.line(lx, ly - 4, lx + 22, ly - 4, stroke=INK, sw=1.8)
            w = 22
        else:
            s.rect(lx, ly - 11, 12, 13, fill=LIGHT[RED], stroke=RED, sw=1.0)
            w = 12
        # the entry's label would pass the right margin: move to a new line. The symbol already drawn stays
        # on the old line, and this label is skipped
        if lx + w + 6 + S.width(lab, SMALL) > W - 18:
            lx, ly = 18, ly + 20
            continue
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
    col = col_size([(i, name(i, lang, nd)) for i in order], x0 - 30, 28)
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
# companies the figure states pay ASML nothing directly
ASML_PAYERS_NONE = ["openai", "anthropic", "microsoft", "nvidia"]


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


def asml_text(lang: str) -> dict:
    """Return the texts of figure 11, shared by the desktop and phone figures.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``.

    Returns
    -------
    dict[str, object]
        The keys ``title``, ``sub``, ``a`` and ``b`` (the two section heads), ``none`` and ``note`` (two lines).
    """
    return {"fr": {"title": "Toutes les puces avancées passent par ASML, peu de leur argent",
                   "sub": "Ce que reçoivent chaque année les fabricants de matériel, puis qui paie ASML (flux en cours, milieu des estimations).",
                   "a": "Ce que chaque fabricant de matériel reçoit par an", "b": "Qui paie ASML, par an",
                   "none": "OpenAI, Anthropic, Microsoft et Nvidia ne paient rien à ASML directement.",
                   "note": ["ASML vend ses machines aux fondeurs, qui gravent pendant des années les puces des autres.",
                            "Les dollars des laboratoires lui arrivent par TSMC, une machine à la fois."]},
            "en": {"title": "Every advanced chip goes through ASML, little of its money does",
                   "sub": "What the hardware makers receive each year, then who pays ASML (current flows, mid estimates).",
                   "a": "What each hardware maker receives per year", "b": "Who pays ASML, per year",
                   "none": "OpenAI, Anthropic, Microsoft and Nvidia pay ASML nothing directly.",
                   "note": ["ASML sells its machines to the chipmakers, which print other firms' chips for years.",
                            "The labs' dollars reach it through TSMC, one machine at a time."]}}[lang]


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
    row_h, top = 30, 74
    yb_top = top + row_h * len(hw) + 54        # top of the second chart, under the first and its heading
    H = yb_top + row_h * len(payers) + 92
    s = S.Svg(W, H, t["title"], t["sub"], lang)
    x0, x1 = 150, 540
    vmax = float(hw.max())
    sc = (x1 - x0) / vmax               # one scale for both charts, set by the best-paid hardware maker
    s.text(24, top - 26, t["a"], size=LABEL, bold=True)
    col = col_size([(i, name(i, lang, nd)) for i in list(hw.index) + list(payers.index)], x0 - 34, 24)
    for n, (i, v) in enumerate(hw.items()):
        y = top + n * row_h
        c = ORANGE if i == "asml" else BROWN      # ASML stands out in orange, with a thicker outline
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 34, 24, anchor="end", col=col)
        s.rect(x0, y + 2, v * sc, 18, fill=LIGHT[c], stroke=c, sw=1.4 if i == "asml" else 1.0)
        s.text(x0 + v * sc + 8, y + 16, money(v, lang, 1), size=SMALL, role="mono", bold=i == "asml")
    y0 = yb_top
    s.text(24, y0 - 26, t["b"], size=LABEL, bold=True)
    for n, (i, v) in enumerate(payers.items()):
        y = y0 + n * row_h
        logo_or_name(s, i, name(i, lang, nd), 18, y - 2, x0 - 34, 24, anchor="end", col=col)
        s.rect(x0, y + 2, v * sc, 18, fill=LIGHT[ORANGE], stroke=ORANGE, sw=1.0)
        s.text(x0 + v * sc + 8, y + 16, money(v, lang, 1), size=SMALL, role="mono")
    yn = y0 + row_h * len(payers) + 16
    s.text(24, yn, t["none"], size=SMALL)
    s.lines(24, yn + 30, t["note"], size=SMALL, role="serif")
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
            print("wrote", name_, lang)


if __name__ == "__main__":
    main()
