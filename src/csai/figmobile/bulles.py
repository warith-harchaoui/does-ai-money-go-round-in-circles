"""Phone variant of fig_bulles: the three bubbles stacked, each one a full-width chain read top to bottom.

Desktop sets 2000, 2008 and 2026 side by side; at 360 units three columns would leave ~100 units per text box.
Here each bubble keeps its own chain (header, then who finances -> who bears the loss -> how it spreads -> what
remains, joined by arrows in the bubble's colour), and the three chains follow one another in chronological order.
Same texts, colours and title as the desktop figure (csai.figures.BUB_*).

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

from .. import svg as S
from ..figures import BUB_COLS, BUB_ROWS, BUB_TEXT, LABEL, LIGHT, SMALL

W = 360


def figure(lang: str) -> S.Svg:
    t = {"fr": ("Deux bulles, deux chemins de la perte : où se place l'IA",
                "Pour 2000, 2008 et l'IA de 2026 : qui finance, qui porte la perte, par où elle se propage, ce qui reste."),
         "en": ("Two bubbles, two paths of the loss: where AI stands",
                "For 2000, 2008 and the AI of 2026: who finances, who bears the loss, how it spreads, what remains.")}[lang]
    x0 = 14
    cw = W - 2 * x0
    pad, lead, size = 10, 18.0, 14.0
    lab_h = 21
    head_h, arrow, between = 52, 22, 30
    wrapped = [[S.wrap(BUB_TEXT[lang][c][r], cw - 2 * pad, size, "serif") for r in range(4)] for c in range(len(BUB_COLS))]
    row_h = [[lab_h + pad + len(wrapped[c][r]) * lead + 2 for r in range(4)] for c in range(len(BUB_COLS))]
    H = 14 + sum(head_h + 10 + sum(rh) + arrow * 3 for rh in row_h) + between * (len(BUB_COLS) - 1) + 14
    s = S.Svg(W, H, *t, lang)
    y = 14
    mid = x0 + cw / 2
    for c, (col, head) in enumerate(BUB_COLS):
        year, kind = head[lang]
        s.rect(x0, y, cw, head_h, fill="#FFFFFF", stroke=col, sw=2.6, rx=6)
        s.text(mid, y + 22, year, size=17, bold=True, anchor="middle")
        s.text(mid, y + 41, kind, size=LABEL, anchor="middle")
        y += head_h + 10
        for r in range(4):
            if r:
                s.line(mid, y - arrow + 2, mid, y - 7, stroke=col, sw=1.6)
                s.add(S.arrow_head(mid, y - 1, math.pi / 2, 9, col))
            s.rect(x0, y, cw, row_h[c][r], fill=LIGHT[col], stroke=col, sw=1.1, rx=5)
            s.text(x0 + pad, y + 18, BUB_ROWS[lang][r], size=SMALL, bold=True)
            s.lines(x0 + pad, y + lab_h + pad + 8, wrapped[c][r], size=size, lead=lead / size, role="serif")
            y += row_h[c][r] + (arrow if r < 3 else 0)
        y += between
    return s
