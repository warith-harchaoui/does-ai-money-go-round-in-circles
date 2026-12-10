"""Phone variant of ``fig_asml``: what the hardware makers receive each year, then who pays ASML.

The desktop figure keeps its two panels and its logo column; at 360 units the bars only shorten, and the two
closing sentences wrap to the narrow width.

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
from ..figures import BROWN, LABEL, LIGHT, ORANGE, SMALL, asml_rows, asml_text, col_size, logo_or_name, money, name, nodes

W = 360
L, R = 20, 340            # side margins


def figure(lang: str) -> S.Svg:
    hw, payers = asml_rows()
    nd = nodes()
    t = asml_text(lang)
    row_h, top = 30, 74
    y0 = top + row_h * len(hw) + 54
    none = S.wrap(t["none"], R - L, SMALL, "sans")
    note = S.wrap(" ".join(t["note"]), R - L, SMALL, "serif")
    yn = y0 + row_h * len(payers) + 16
    s = S.Svg(W, yn + 18 * len(none) + 14 + 18 * len(note) + 24, t["title"], t["sub"], lang)
    x0, x1 = 112, 262
    sc = (x1 - x0) / float(hw.max())
    col = col_size([(i, name(i, lang, nd)) for i in list(hw.index) + list(payers.index)], x0 - L - 12, 22)

    def rows(series, ystart, colour_of):
        for n, (i, v) in enumerate(series.items()):
            y = ystart + n * row_h
            c = colour_of(i)
            logo_or_name(s, i, name(i, lang, nd), L, y - 1, x0 - L - 12, 22, anchor="end", col=col)
            s.rect(x0, y + 2, v * sc, 18, fill=LIGHT[c], stroke=c, sw=1.4 if i == "asml" else 1.0)
            s.text(x0 + v * sc + 6, y + 16, money(v, lang, 1), size=SMALL, role="mono", bold=i == "asml")

    s.text(L, top - 26, t["a"], size=LABEL, bold=True)
    rows(hw, top, lambda i: ORANGE if i == "asml" else BROWN)
    s.text(L, y0 - 26, t["b"], size=LABEL, bold=True)
    rows(payers, y0, lambda i: ORANGE)
    s.lines(L, yn, none, size=SMALL)
    s.lines(L, yn + 18 * len(none) + 14, note, size=SMALL, role="serif")
    return s
