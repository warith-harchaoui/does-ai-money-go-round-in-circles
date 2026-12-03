"""Phone variant of ``fig_tresorerie``: what the cloud giants take in and what they spend to build.

Each company takes a header line (its logo, then the gap of its last quarter with its colour swatch) and a chart
across the whole width under it. The legend sits on top, the years under the last chart, the note at the bottom.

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

import math

import pandas as pd

from .. import svg as S
from ..figures import (GREEN, INK, LABEL, LIGHT, NEUTRAL, RED, SMALL, cash_order, cash_rows, cash_text, col_size, fmt,
                       logo_or_name, name, nodes)

W = 360
L, R = 16, 344


def figure(lang: str) -> S.Svg:
    nd = nodes()
    c = cash_rows()
    tx = cash_text(lang)
    order = cash_order(c)
    s = S.Svg(W, 100, tx["title"], tx["desc"], lang)

    # legend, one entry per line
    y = 20
    for k, lab in enumerate(tx["legend"]):
        if k == 1:
            s.line(L, y - 4, L + 22, y - 4, stroke=INK, sw=1.8)
        else:
            col_ = GREEN if k == 0 else RED
            s.rect(L + 5, y - 11, 12, 13, fill=LIGHT[col_], stroke=col_, sw=1.0)
        s.text(L + 30, y, lab, size=SMALL)
        y += 20
    s.text(R, y + 8, " ".join(tx["last"]), size=SMALL, anchor="end")

    x0, x1 = L, R - 22
    t0, t1 = pd.Timestamp("2023-12-01"), pd.Timestamp("2026-10-15")
    X = lambda d: x0 + (x1 - x0) * (d - t0).days / (t1 - t0).days
    vmax = 20 * math.ceil(max(c.ocf_bn.max(), c.capex_bn.max()) / 20)
    head_h, ph, gap = 34, 62, 16
    Y = lambda v, yb: yb - ph * v / vmax
    bw = 0.55 * (x1 - x0) * 91 / (t1 - t0).days
    top = y + 22
    col = col_size([(i, name(i, lang, nd)) for i in order], 120, 26, anchor="start")
    for j, co in enumerate(order):
        d = c[c.company == co].sort_values("period_end")
        y = top + j * (head_h + ph + gap)
        logo_or_name(s, co, name(co, lang, nd), L, y, 120, 26, anchor="start", col=col)
        f = d.fcf_bn.iloc[-1]
        txt = ("+" if f >= 0 else "−") + fmt(abs(f), lang, 1)
        s.text(R, y + 18, txt, size=LABEL, role="mono", anchor="end", bold=True)
        c_ = GREEN if f >= 0 else RED
        s.rect(R - S.width(txt, LABEL, "mono", True) - 18, y + 7, 12, 13, fill=LIGHT[c_], stroke=c_)
        yb = y + head_h + ph
        for v in range(0, int(vmax) + 1, 20):
            s.line(x0, Y(v, yb), x1, Y(v, yb), stroke=S.RULE_SOFT, sw=0.6)
        s.text(x1 + 3, Y(vmax, yb) + 4, fmt(vmax, lang), size=10.5, role="mono")
        s.text(x1 + 3, yb + 4, "0", size=10.5, role="mono")
        pts = []
        for _, r in d.iterrows():
            xc = X(r.period_end - pd.Timedelta(days=45))
            s.rect(xc - bw / 2, Y(r.ocf_bn, yb), bw, yb - Y(r.ocf_bn, yb), fill=LIGHT[GREEN], stroke=GREEN, sw=0.8)
            if r.capex_bn > r.ocf_bn:
                s.rect(xc - bw / 2, Y(r.capex_bn, yb), bw, Y(r.ocf_bn, yb) - Y(r.capex_bn, yb), fill=LIGHT[RED],
                       stroke=RED, sw=0.8)
            pts.append((xc, Y(r.capex_bn, yb)))
        s.path("M" + " L".join(f"{a:.2f},{b:.2f}" for a, b in pts), stroke=INK, sw=1.6)
        for a, b in pts:
            s.circle(a, b, 2.0, fill=INK)
        s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    yb = top + len(order) * (head_h + ph + gap) - gap
    for yr in (2024, 2025, 2026):
        a, b = X(max(pd.Timestamp(f"{yr}-01-01"), t0)), X(min(pd.Timestamp(f"{yr + 1}-01-01"), t1))
        s.line(a, yb + 4, a, yb + 12, stroke=NEUTRAL, sw=0.9)
        s.text((a + b) / 2, yb + 22, str(yr), size=SMALL, role="mono", anchor="middle")
    ny = s.lines(L, yb + 52, S.wrap(tx["note"], R - L, SMALL, "serif"), size=SMALL, role="serif")
    s.h = ny + 14
    return s
