"""Phone variant of ``fig_tresorerie``: what the cloud giants take in and what they spend to build.

Each company takes a header line (its logo, then the gap of its last quarter with its colour swatch) and a chart
across the whole width under it. The legend sits on top, the years under the last chart, the note at the bottom.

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
    GREEN,
    INK,
    LABEL,
    LIGHT,
    NEUTRAL,
    RED,
    SMALL,
    cash_order,
    cash_rows,
    cash_text,
    col_size,
    fmt,
    logo_or_name,
    name,
    nodes,
)

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
# Side margins of 16 units.
L, R = 16, 344


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of ``fig_tresorerie``: what the cloud giants take in and what they spend to build.

    Each company gets a header line (its logo, then the free cash flow of its last quarter, green when positive,
    red when negative) and a quarterly chart from December 2023 to mid-October 2026: operating cash flow as green
    bars, the part of capital spending above it as red bars, and capital spending as a dark line with dots. The
    canvas height is set at the end.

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
    # Quarterly cash flows per company (bn dollars), the texts, and the order the companies are drawn in.
    c = cash_rows()
    tx = cash_text(lang)
    order = cash_order(c)
    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)

    # legend, one entry per line
    y = 20
    for k, lab in enumerate(tx["legend"]):
        # Entry 1 is the capital spending line; entries 0 and 2 get green and red swatches.
        if k == 1:
            s.line(L, y - 4, L + 22, y - 4, stroke=INK, sw=1.8)
        else:
            col_ = GREEN if k == 0 else RED
            s.rect(L + 5, y - 11, 12, 13, fill=LIGHT[col_], stroke=col_, sw=1.0)
        s.text(L + 30, y, lab, size=SMALL)
        y += 20
    # Head of the right-hand column: the gap of the last quarter.
    s.text(R, y + 8, " ".join(tx["last"]), size=SMALL, anchor="end")

    # Charts stop 22 units short of the margin, which leaves room for the scale labels.
    x0, x1 = L, R - 22
    # Time axis from Dec. 1, 2023 to Oct. 15, 2026 across x0..x1.
    t0, t1 = pd.Timestamp("2023-12-01"), pd.Timestamp("2026-10-15")
    X = lambda d: x0 + (x1 - x0) * (d - t0).days / (t1 - t0).days
    # Vertical scale shared by every chart: the highest cash flow or spending, rounded up to the next 20 bn.
    vmax = 20 * math.ceil(max(c.ocf_bn.max(), c.capex_bn.max()) / 20)
    # Per company: a 34-unit header, a 62-unit chart, then 16 units before the next company.
    head_h, ph, gap = 34, 62, 16
    Y = lambda v, yb: yb - ph * v / vmax
    # Bar width: 55% of a quarter (91 days).
    bw = 0.55 * (x1 - x0) * 91 / (t1 - t0).days
    top = y + 22
    col = col_size([(i, name(i, lang, nd)) for i in order], 26, anchor="start")
    for j, co in enumerate(order):
        d = c[c.company == co].sort_values("period_end")
        y = top + j * (head_h + ph + gap)
        logo_or_name(s, co, name(co, lang, nd), L, y, 120, 26, anchor="start", col=col)
        # Free cash flow of the last quarter, signed, flush right, with a green or red swatch before it.
        f = d.fcf_bn.iloc[-1]
        txt = ("+" if f >= 0 else "−") + fmt(abs(f), lang, 1)
        s.text(R, y + 18, txt, size=LABEL, role="mono", anchor="end", bold=True)
        c_ = GREEN if f >= 0 else RED
        s.rect(R - S.width(txt, LABEL, "mono", True) - 18, y + 7, 12, 13, fill=LIGHT[c_], stroke=c_)
        yb = y + head_h + ph
        # Gridlines every 20 bn; only the top value and 0 get a label.
        for v in range(0, int(vmax) + 1, 20):
            s.line(x0, Y(v, yb), x1, Y(v, yb), stroke=S.RULE_SOFT, sw=0.6)
        s.text(x1 + 3, Y(vmax, yb) + 4, fmt(vmax, lang), size=10.5, role="mono")
        s.text(x1 + 3, yb + 4, "0", size=10.5, role="mono")
        pts = []
        for _, r in d.iterrows():
            # Each bar is centered 45 days before its quarter's end, about its middle.
            xc = X(r.period_end - pd.Timedelta(days=45))
            s.rect(xc - bw / 2, Y(r.ocf_bn, yb), bw, yb - Y(r.ocf_bn, yb), fill=LIGHT[GREEN], stroke=GREEN, sw=0.8)
            # When spending exceeds cash flow, the excess is stacked in red on top of the green bar.
            if r.capex_bn > r.ocf_bn:
                s.rect(xc - bw / 2, Y(r.capex_bn, yb), bw, Y(r.ocf_bn, yb) - Y(r.capex_bn, yb), fill=LIGHT[RED],
                       stroke=RED, sw=0.8)
            pts.append((xc, Y(r.capex_bn, yb)))
        # Capital spending as a dark line through the quarters, with a dot on each.
        s.path("M" + " L".join(f"{a:.2f},{b:.2f}" for a, b in pts), stroke=INK, sw=1.6)
        for a, b in pts:
            s.circle(a, b, 2.0, fill=INK)
        s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    yb = top + len(order) * (head_h + ph + gap) - gap
    # Year labels under the last chart, each centered on its stretch of the axis, clipped to t0..t1.
    for yr in (2024, 2025, 2026):
        a, b = X(max(pd.Timestamp(f"{yr}-01-01"), t0)), X(min(pd.Timestamp(f"{yr + 1}-01-01"), t1))
        s.line(a, yb + 4, a, yb + 12, stroke=NEUTRAL, sw=0.9)
        s.text((a + b) / 2, yb + 22, str(yr), size=SMALL, role="mono", anchor="middle")
    ny = s.lines(L, yb + 52, S.wrap(tx["note"], R - L, SMALL, "serif"), size=SMALL, role="serif")
    # Final height: 14 units under the note.
    s.h = ny + 14
    return s
