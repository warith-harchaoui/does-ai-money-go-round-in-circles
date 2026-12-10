"""Phone variant of fig_bulles: the three bubbles stacked, each one a full-width chain read top to bottom.

Desktop sets 2000, 2008 and 2026 side by side; at 360 units three columns would leave ~100 units per text box.
Here each bubble keeps its own chain (header, then who finances -> who bears the loss -> how it spreads -> what
remains, joined by arrows in the bubble's colour), and the three chains follow one another in chronological order.
Same texts, colours and title as the desktop figure (csai.figures.BUB_COLS, the ``bulles`` section of i18n.yaml).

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

from .. import svg as S
from ..figures import BUB_COLS, LABEL, LIGHT, SMALL
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of fig_bulles: the three bubbles (2000, 2008, 2026) stacked as full-width chains.

    Each bubble has its header box (year and kind), then its four rows (who finances, who bears the loss, how it
    spreads, what remains) joined by arrows in the bubble's colour. The canvas height is computed beforehand from
    the wrapped texts.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide.
    """
    # 14-unit margins; every box spans the full content width cw.
    x0 = 14
    cw = W - 2 * x0
    # Inner padding, line spacing (18 units) and font size (14) of the row texts.
    pad, lead, size = 10, 18.0, 14.0
    # Room for the row's bold label (who finances, who bears the loss...) above its text.
    lab_h = 21
    # Header box height, gap that holds the arrow between two rows, gap between two bubbles.
    head_h, arrow, between = 52, 22, 30
    # Wrap every text first: the row heights, hence the canvas height, depend on the number of lines.
    # texts[column][row]: the four box texts of each bubble, from i18n.yaml.
    texts = [tr(f"bulles.text.y{year}", lang) for _, year in BUB_COLS]
    wrapped = [[S.wrap(texts[c][r], cw - 2 * pad, size, "serif") for r in range(4)] for c in range(len(BUB_COLS))]
    row_h = [[lab_h + pad + len(wrapped[c][r]) * lead + 2 for r in range(4)] for c in range(len(BUB_COLS))]
    # Canvas height: top margin; per bubble its header, a 10-unit gap, its four rows and three arrows; the gaps
    # between bubbles; a bottom margin.
    H = 14 + sum(head_h + 10 + sum(rh) + arrow * 3 for rh in row_h) + between * (len(BUB_COLS) - 1) + 14
    s = S.Svg(W, H, tr("bulles.title", lang), tr("bulles.desc", lang), lang)
    heads = tr("bulles.rows", lang)             # the four rows' bold labels
    y = 14
    mid = x0 + cw / 2
    for c, (col, year) in enumerate(BUB_COLS):
        # Header box: white, with a thick outline in the bubble's colour, the year above the kind.
        kind = tr(f"bulles.kind.y{year}", lang)
        s.rect(x0, y, cw, head_h, fill="#FFFFFF", stroke=col, sw=2.6, rx=6)
        s.text(mid, y + 22, year, size=17, bold=True, anchor="middle")
        s.text(mid, y + 41, kind, size=LABEL, anchor="middle")
        y += head_h + 10
        for r in range(4):
            # From the second row on, an arrow in the bubble's colour points down into the row.
            if r:
                s.line(mid, y - arrow + 2, mid, y - 7, stroke=col, sw=1.6)
                s.add(S.arrow_head(mid, y - 1, math.pi / 2, 9, col))
            # Row box, its bold label, then its wrapped text in serif.
            s.rect(x0, y, cw, row_h[c][r], fill=LIGHT[col], stroke=col, sw=1.1, rx=5)
            s.text(x0 + pad, y + 18, heads[r], size=SMALL, bold=True)
            s.lines(x0 + pad, y + lab_h + pad + 8, wrapped[c][r], size=size, lead=lead / size, role="serif")
            # No arrow gap after the fourth row.
            y += row_h[c][r] + (arrow if r < 3 else 0)
        y += between
    return s
