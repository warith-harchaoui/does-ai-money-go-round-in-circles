"""Phone variant of ``fig_chaine``: if a lab stopped paying, who is waiting for its money and what each one owes.

The desktop figure fans bands from the lab to its sellers. At 360 units the fan leaves no room for the numbers, so
the lab's logo and total head the figure; each seller takes two lines: its logo with what the lab promises it,
the lab's share and the promise over its value, then its AI-linked debt as a bar split by lender. The last link
(US growth) and the reading note are stacked under it.

Author
------
Warith HARCHAOUI <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith HARCHAOUI"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

from .. import svg as S
from ..figures import (BN, CHAIN_LAB, LABEL, LENDER_COL, LENDER_LAB, LENDER_TYPES, LIGHT, NEUTRAL, SMALL, chain_rows,
                       chain_text, col_size, fmt, logo_or_name, name, nodes, pct)

W = 360
L, R = 16, 344


def figure(lang: str) -> S.Svg:
    nd = nodes()
    ch = chain_rows()
    tx = chain_text(lang, ch, nd)
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)

    # the lab and its total
    logo_or_name(s, CHAIN_LAB, name(CHAIN_LAB, lang, nd), L, 8, 120, 30, anchor="start",
                 col=col_size([(CHAIN_LAB, name(CHAIN_LAB, lang, nd))], 120, 30, anchor="start"))
    s.text(R, 29, tx["total"], size=LABEL, anchor="end", bold=True)

    # legend: lender types flowing over several lines
    y = 66
    s.text(L, y, tx["lender"], size=SMALL, bold=True)
    x = L + S.width(tx["lender"], SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        w = 23 + S.width(LENDER_LAB[lang][ty], SMALL)
        if x + w > R:
            x, y = L, y + 20
        s.rect(x, y - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(x + 23, y, LENDER_LAB[lang][ty], size=SMALL)
        x += w + 14

    # what the bars are, before the first bar
    debt_head = " ".join(tx["heads"][3])
    y = s.lines(L, y + 24, S.wrap({"fr": "Barres : ", "en": "Bars: "}[lang] + debt_head + {"fr": ", par prêteur", "en": ", by lender"}[lang],
                                  R - L, SMALL, "sans"), size=SMALL)

    # column heads
    cA, cS, cR = 196, 254, R
    top = y + 58
    hy = top - 30
    s.lines(cA, hy, tx["heads"][0], size=SMALL, anchor="end", lead=1.1)
    s.lines(cS, hy, tx["heads"][1], size=SMALL, anchor="middle", lead=1.1)
    s.lines(cR, hy, tx["heads"][2], size=SMALL, anchor="end", lead=1.1)

    head_h, bar_h, gap = 30, 14, 14
    row_h = head_h + bar_h + gap
    sc = (R - L - 40) / ch.debt_mid.max()
    col = col_size([(i, name(i, lang, nd)) for i in ch.index], 120, 24, anchor="start")
    for j, (i, r) in enumerate(ch.iterrows()):
        y = top + j * row_h
        logo_or_name(s, i, name(i, lang, nd), L, y, 120, 24, anchor="start", col=col)
        base = y + 17
        v = r.promised_mid
        s.text(cA, base, fmt(v, lang, 0 if v >= 10 else 1), size=SMALL, role="mono", anchor="end")
        s.text(cS, base, pct(r.share_of_seller_inflow, lang), size=SMALL, role="mono", anchor="middle")
        rv = r.promised_over_value
        s.text(cR, base, "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1), size=SMALL, role="mono",
               anchor="end")
        yb = y + head_h
        xx = L
        for ty in LENDER_TYPES:
            w = r["debt_" + ty] * sc
            if w > 0:
                s.rect(xx, yb, w, bar_h, fill=LENDER_COL[ty])
                xx += w
        dtxt = fmt(r.debt_mid, lang, 0 if r.debt_mid >= 10 else 1) if r.debt_mid > 0 else "–"
        s.text(xx + 5, yb + bar_h - 2, dtxt, size=SMALL, role="mono")
    ny = top + row_h * len(ch) - gap

    # the last link
    y = ny + 30
    s.line(L, y - 16, R, y - 16, stroke=S.RULE_SOFT, sw=0.8)
    y = s.lines(L, y, S.wrap(tx["gdp_head"], R - L, SMALL, "sans", True), size=SMALL, bold=True)
    gw = R - L
    s.rect(L, y + 12, gw, 16, fill=LIGHT[NEUTRAL], stroke=NEUTRAL, sw=0.8)
    s.rect(L, y + 12, gw * tx["it"] / tx["g"], 16, fill=S.LAYER_COLOR["hardware"])
    y = s.lines(L, y + 48, S.wrap(tx["gdp_bar"][0] + ", " + tx["gdp_bar"][1], R - L, SMALL, "sans"), size=SMALL)
    ny = s.lines(L, y + 30, S.wrap(tx["note"], R - L, SMALL, "serif"), size=SMALL, role="serif")
    s.h = ny + 14
    return s
