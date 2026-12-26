"""Phone variant of ``fig_chaine``: if a lab stopped paying, who is waiting for its money and what each one owes.

The desktop figure fans bands from the lab to its sellers. At 360 units the fan leaves no room for the numbers, so
the lab's logo and total head the figure; each seller takes two lines: its logo with what the lab promises it,
the lab's share and the promise over its value, then its AI-linked debt as a bar split by lender. The last link
(US growth) and the reading note are stacked under it.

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

from .. import svg as S
from ..figures import (
    CHAIN_LAB,
    LABEL,
    LENDER_COL,
    LENDER_TYPES,
    LIGHT,
    NEUTRAL,
    SMALL,
    chain_rows,
    chain_text,
    col_size,
    current_flows,
    fmt,
    logo_or_name,
    mostly_estimated,
    name,
    nature_legend,
    nodes,
    parts_of,
    pct,
)
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
# Side margins of 16 units.
L, R = 16, 344


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of ``fig_chaine``: if a lab stopped paying, who waits for its money and what each owes.

    The lab's logo and total head the figure, then the lender legend and the column heads. Each seller takes two
    lines: its logo with what the lab promises it, the lab's share of its inflow and the promise over its value,
    then its AI-linked debt as a bar split by type of lender. The last link (US growth) and the reading note close
    the column. The canvas height is set at the end.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide.
    """
    nd = nodes()
    ch = chain_rows()
    tx = chain_text(lang, ch, nd)
    cf = current_flows(1.0)
    cf = cf[(cf.kind == "purchase") & (cf.source == CHAIN_LAB)]   # the lab's promises, for the « ≈ » of each amount
    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)

    # the lab and its total
    logo_or_name(s, CHAIN_LAB, name(CHAIN_LAB, lang, nd), L, 8, 120, 30, anchor="start",
                 col=col_size([(CHAIN_LAB, name(CHAIN_LAB, lang, nd))], 30, anchor="start"))
    s.text(R, 29, tx["total"], size=LABEL, anchor="end", bold=True)

    # legend: lender types flowing over several lines
    y = 66
    s.text(L, y, tx["lender"], size=SMALL, bold=True)
    x = L + S.width(tx["lender"], SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        # Each entry: an 18-unit swatch, 5 units of gap, its label. It moves to a new line, 20 units lower, when
        # it would run past R.
        lab = tr(f"common.lender_type.{ty}", lang)
        w = 23 + S.width(lab, SMALL)
        if x + w > R:
            x, y = L, y + 20
        s.rect(x, y - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(x + 23, y, lab, size=SMALL)
        x += w + 14

    # what the bars are, before the first bar
    debt_head = " ".join(tx["heads"][3])
    y = s.lines(L, y + 24, S.wrap(tr("chaine.bars", lang, head=debt_head), R - L, SMALL, "sans"), size=SMALL)

    # column heads
    # x of the three number columns: promised amount (right-aligned), the lab's share of the seller's inflow
    # (centered), promise over value (right-aligned on the margin).
    cA, cS, cR = 196, 254, R
    # The first seller starts 58 units under the bars note; the heads go 30 units above it.
    top = y + 58
    hy = top - 30
    s.lines(cA, hy, tx["heads"][0], size=SMALL, anchor="end", lead=1.1)
    s.lines(cS, hy, tx["heads"][1], size=SMALL, anchor="middle", lead=1.1)
    s.lines(cR, hy, tx["heads"][2], size=SMALL, anchor="end", lead=1.1)

    # Per seller: 30 units for the logo line, a 14-unit bar, then 14 units before the next seller.
    head_h, bar_h, gap = 30, 14, 14
    row_h = head_h + bar_h + gap
    # Bar scale: the largest debt leaves 40 units for its amount.
    sc = (R - L - 40) / ch.debt_mid.max()
    col = col_size([(i, name(i, lang, nd)) for i in ch.index], 24, anchor="start")
    for j, (i, r) in enumerate(ch.iterrows()):
        y = top + j * row_h
        logo_or_name(s, i, name(i, lang, nd), L, y, 120, 24, anchor="start", col=col)
        # Baseline of the three numbers, level with the middle of the logo.
        base = y + 17
        v = r.promised_mid
        s.text(cA, base, fmt(v, lang, 0 if v >= 10 else 1, mostly_estimated(parts_of(cf[cf.target == i]))), size=SMALL,
               role="mono", anchor="end")
        s.text(cS, base, pct(r.share_of_seller_inflow, lang), size=SMALL, role="mono", anchor="middle")
        # Ratio decimals: three below 0.1, two below 1, one above.
        rv = r.promised_over_value
        s.text(cR, base, "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1), size=SMALL, role="mono",
               anchor="end")
        yb = y + head_h
        # Debt bar: one segment per lender type, side by side, in the legend's order; a type with no debt draws
        # nothing.
        xx = L
        for ty in LENDER_TYPES:
            w = r["debt_" + ty] * sc
            if w > 0:
                s.rect(xx, yb, w, bar_h, fill=LENDER_COL[ty])
                xx += w
        # Amount after the bar, or an en dash when the seller has no AI-linked debt.
        dtxt = fmt(r.debt_mid, lang, 0 if r.debt_mid >= 10 else 1) if r.debt_mid > 0 else "–"
        s.text(xx + 5, yb + bar_h - 2, dtxt, size=SMALL, role="mono")
    # ny: bottom of the last bar.
    ny = top + row_h * len(ch) - gap

    # the last link
    y = ny + 30
    s.line(L, y - 16, R, y - 16, stroke=S.RULE_SOFT, sw=0.8)
    y = s.lines(L, y, S.wrap(tx["gdp_head"], R - L, SMALL, "sans", True), size=SMALL, bold=True)
    # Growth bar across the full width: the whole bar stands for tx["g"], the part filled in the hardware
    # colour for tx["it"]; gdp_head and gdp_bar say what they are.
    gw = R - L
    s.rect(L, y + 12, gw, 16, fill=LIGHT[NEUTRAL], stroke=NEUTRAL, sw=0.8)
    s.rect(L, y + 12, gw * tx["it"] / tx["g"], 16, fill=S.LAYER_COLOR["hardware"])
    y = s.lines(L, y + 48, S.wrap(tx["gdp_bar"][0] + ", " + tx["gdp_bar"][1], R - L, SMALL, "sans"), size=SMALL)
    ny = s.lines(L, y + 30, S.wrap(tx["note"], R - L, SMALL, "serif"), size=SMALL, role="serif")
    # the « ≈ » of the promised amounts (the phone figure draws no band, so no swatch)
    ny = nature_legend(s, L, ny + 30, lang, NEUTRAL, R - L, swatches=False)
    # Final height: 14 units under the note.
    s.h = ny + 14
    return s
