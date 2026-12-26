"""Phone variant of « aller-retour » (figures.fig_aller_retour): 360 units wide, text at full size.

Each pair takes two lines: investor logo → investee logo on the left with « covered / purchases (share) » flush right,
then its bar across the whole width. Legend stacked above, axis below, the closing sentence wrapped.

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

import pandas as pd

from .. import svg as S
from ..figures import (
    BLUE,
    LABEL,
    LIGHT,
    NEUTRAL,
    ORANGE,
    SMALL,
    TAB,
    M,
    col_size,
    current_flows,
    fmt,
    logo_or_name,
    money,
    mostly_estimated,
    name,
    nature_legend,
    nodes,
    parts_of,
    pct,
    scaled,
)
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of « aller-retour »: what each round trip hands back to the seller.

    Only the pairs whose round trip reaches at least 1 bn are kept, sorted by the investee's purchases from its
    investor, largest first. Each pair gets its logo line and its bar; the closing sentence gives the share of all
    current purchases that the sellers' stakes cover (``H1_mid`` reading of the deterministic measures).

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide, its height set by the number of pairs and the wrapped closing sentence.
    """
    # Seller and investee pairs: keep those whose round trip reaches at least 1 bn, largest purchases first, and
    # renumber the rows 0..n-1 so that the row number sets each pair's vertical position.
    rt = pd.read_csv(TAB / "roundtrip_pairs.csv")
    rt = rt[rt.roundtrip_bn >= 1].sort_values("purchases_back_bn", ascending=False).reset_index(drop=True)
    nd = nodes()
    cf = current_flows(1.0)          # the flows behind each bar, for the parts of their amounts
    # Network-wide totals for the closing sentence: the H1_mid reading of the deterministic measures.
    m = M()["deterministic"]["H1_mid"]
    # Content band: 18-unit margins on each side of the 360-unit canvas.
    x0, x1 = 18, 342
    # Each pair takes 62 units (its logo line, then its bar); the first pair starts at y = 92, under the legend
    # and the column heads.
    row_h, top = 62, 92
    # Closing sentence: the share of all current purchases that the sellers' stakes cover. It is wrapped
    # now, because its number of lines enters the canvas height. The desktop figure's two lines, joined by a space.
    tot = " ".join(tr("aller_retour.total", lang, covered=money(m["roundtrip_dollars"], lang),
                      purchases=money(m["total_purchases"], lang),
                      share=pct(m["roundtrip_share_of_purchases"], lang, 1)))
    tot_rows = S.wrap(tot, x1 - x0, LABEL, "serif")
    # yb is the axis line, just under the last bar. The canvas then adds room for the tick labels, the unit and
    # the wrapped sentence (line spacing 1.25).
    yb = top + row_h * len(rt) - 6
    H = yb + 58 + len(tot_rows) * LABEL * 1.25
    # Title and subtitle, the same as the desktop figure's.
    s = S.Svg(W, H, tr("aller_retour.title", lang), tr("aller_retour.desc", lang), lang)

    # legend, one entry per line
    s.rect(x0, 12, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 23, tr("aller_retour.legend_purchases", lang), size=SMALL)
    s.rect(x0, 37, 22, 7, fill=ORANGE)
    s.text(x0 + 30, 43, tr("aller_retour.legend_covered", lang), size=SMALL)
    # Column heads: the pair on the left, covered amount over purchases on the right, then a thin rule.
    s.text(x0, 68, tr("aller_retour.pair_head", lang), size=SMALL)
    s.text(x1, 68, tr("aller_retour.covered_head", lang), size=SMALL, anchor="end")
    s.line(x0, 76, x1, 76, stroke=S.RULE_SOFT, sw=0.8)

    # Horizontal scale: the largest purchase spans the whole content band. Gridlines every 50 bn up to that
    # maximum, drawn from the first bar down to the axis.
    vmax = rt.purchases_back_bn.max()
    sc = (x1 - x0) / vmax
    ticks = [g for g in (0, 50, 100, 150, 200, 250) if g <= vmax]
    for gx in ticks:
        s.line(x0 + gx * sc, top + 22, x0 + gx * sc, yb, stroke=S.RULE_SOFT, sw=0.8)
    lw, aw = 96, 76             # investor slot (flush right), investee slot (flush left), clear of the « ≈ » labels
    # x of the arrow between the two logos; the investee's logo starts 12 units after it.
    ax = x0 + lw + 12
    # One logo size shared by both columns (the smaller of the two fits), so every logo reads at the same scale.
    col = min(col_size([(i, name(i, lang, nd)) for i in rt.investor], 26, "end"),
              col_size([(i, name(i, lang, nd)) for i in rt.investee], 26, "start"))
    for n, r in rt.iterrows():
        y = top + n * row_h
        logo_or_name(s, r.investor, name(r.investor, lang, nd), x0, y - 4, lw, 26, anchor="end", col=col)
        s.text(ax, y + 14, "→", size=LABEL, anchor="middle")
        logo_or_name(s, r.investee, name(r.investee, lang, nd), ax + 12, y - 4, aw, 26, anchor="start", col=col)
        # The parts (paid, committed, open) of the purchases and of the stake, from the flows themselves.
        back = parts_of(cf[(cf.kind == "purchase") & (cf.source == r.investee) & (cf.target == r.investor)])
        stake = parts_of(cf[(cf.kind == "investment") & (cf.source == r.investor) & (cf.target == r.investee)])
        # Right-hand numbers: covered / purchases in bn (« ≈ » when estimates make up at least half of them), then
        # the covered share; one decimal below 10 bn.
        share = r.roundtrip_bn / r.purchases_back_bn
        s.text(x1, y + 14,
               f"{fmt(r.roundtrip_bn, lang, 0 if r.roundtrip_bn >= 10 else 1)} / "
               f"{fmt(r.purchases_back_bn, lang, 0, mostly_estimated(back))} ({pct(share, lang)})",
               size=SMALL, role="mono", anchor="end")
        # The bar under the logo line: the purchases split by nature, the covered part over their lower half, in
        # the composition of the stake.
        S.nature_bar(s, x0, y + 26, 18, scaled(back, sc), BLUE, sw=1.0)
        S.nature_bar(s, x0, y + 35, 9, scaled(stake, sc * r.roundtrip_bn / stake["total"]), ORANGE, sw=1.0)
    # Axis: the line, the tick labels (the 0 aligned left so it stays inside the margin), the unit, then the
    # closing sentence.
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in ticks:
        anchor = "start" if gx == 0 else "middle"
        s.text(x0 + gx * sc, yb + 16, fmt(gx, lang), size=SMALL, role="mono", anchor=anchor)
    s.text(x1, yb + 34, tr("common.bn", lang), size=SMALL, anchor="end")
    ny = s.lines(x0, yb + 62, tot_rows, size=LABEL, role="serif")
    # the nature of the amounts: fill of the bars and « ≈ » of the labels
    ny = nature_legend(s, x0, ny + 30, lang, BLUE, x1 - x0)
    s.h = ny + 16
    return s
