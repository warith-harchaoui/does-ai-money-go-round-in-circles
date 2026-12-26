"""Phone variant of fig_promesses: 360 units wide, text at full size.

Each row stacks its lab's logo (ratio in a fixed right column on the same line), the row's wording on its own line,
then the two bars; the legend goes over two lines and the sources note is wrapped to the canvas.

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
    BLUE,
    GREEN,
    LABEL,
    LIGHT,
    NEUTRAL,
    SMALL,
    M,
    amount_label,
    col_size,
    fmt,
    nature_legend,
)
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
X0, XR = 16, 344          # side gutters of 16


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of fig_promesses: what the two labs promise to pay each year, against their revenue.

    Three rows: Anthropic's amount due in the 12 months after Sept. 30, 2026, Anthropic's yearly average until the
    end of 2030 (amount due before 2031 over 4.25 years), and OpenAI's yearly average over eight years. Each row
    sets its promise bar against the lab's annualized revenue, with the ratio in bold. The scale runs to 180 bn a
    year, and the canvas height is computed beforehand from the wrapped texts.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide.
    """
    # Balance-sheet figures of the two labs, in bn dollars.
    lb = M()["labs_balance"]
    a, o = lb["anthropic"], lb["openai"]
    # One row per comparison: lab, wording, promise per year, annualized revenue. Anthropic's amount due before
    # 2031 is spread over the 4.25 years from Sept. 30, 2026 to the end of 2030; OpenAI's declared total over
    # eight years.
    # The last field is the nature of the promise: Anthropic's are filed commitments, OpenAI's a total its chief
    # executive announced (hollow bar).
    rows = [
        ("anthropic", tr("promesses.due_12m", lang), a["due_next_12m_bn"], a["run_rate_revenue_bn"], "committed"),
        ("anthropic", tr("promesses.avg_2030", lang), a["due_before_2031_bn"] / 4.25, a["run_rate_revenue_bn"],
         "committed"),
        ("openai", tr("promesses.avg_8y", lang), o["declared_commitments_bn"] / 8, o["run_rate_revenue_bn"], "open"),
    ]
    # Sources: the desktop figure's three lines, the last two joined into one paragraph (OpenAI's).
    lines = tr("promesses.note", lang)
    note = [lines[0], " ".join(lines[1:])]

    # Scale: 180 bn a year spans the bars' full length; ticks every 30 bn.
    vmax = 180
    # Width of the longest amount label, kept free after the longest bar.
    lab_w = max(S.width(amount_label(v, lang, yearly=True, nd=0), SMALL, "mono") for r in rows for v in r[2:4])
    x1 = XR - 8 - lab_w - 2                          # the longest bar keeps room for its amount
    sc = (x1 - X0) / vmax
    # Wrap every text first: the canvas height depends on the number of lines.
    wraps = [S.wrap(r[1], XR - X0, LABEL, role="sans") for r in rows]
    note_rows = [ln for para in note for ln in S.wrap(para, XR - X0, SMALL, role="serif")]

    # vertical budget
    leg_y = 22                                       # first legend baseline
    head_y = leg_y + 24 + 30                         # "promises / revenue" header baseline
    top = head_y + 14                                # first row starts here
    logo_h, lead = 22, LABEL * 1.25
    # Row height: logo, 6-unit gap, the wording's lines, then two 20-unit bars with 4-unit gaps, and 22 units
    # before the next row.
    row_hs = [logo_h + 6 + len(w) * lead + 4 + 20 + 4 + 20 + 22 for w in wraps]
    yb = top + sum(row_hs) - 10
    # Canvas height: tick labels and unit under the axis, the note's lines at 1.25 spacing, a bottom margin.
    H = yb + 36 + 30 + (len(note_rows) - 1) * SMALL * 1.25 + 14

    s = S.Svg(W, H, tr("promesses.title", lang), tr("promesses.desc", lang), lang)
    # Legend over two lines: promises in blue, revenue in green; then the head of the ratio column.
    s.rect(X0, leg_y - 11, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(X0 + 30, leg_y, tr("promesses.legend_promises", lang), size=SMALL)
    s.rect(X0, leg_y + 24 - 11, 22, 12, fill=GREEN, stroke=GREEN, sw=1.0)
    s.text(X0 + 30, leg_y + 24, tr("promesses.legend_revenue", lang), size=SMALL)
    s.text(XR, head_y, tr("promesses.ratio_head", lang), size=SMALL, anchor="end")

    # One logo size for both labs.
    pcol = col_size([(r[0], r[0]) for r in rows], logo_h, "start")
    y = top
    for (lab, what, prom, rev, part), w, rh in zip(rows, wraps, row_hs):
        s.logo(lab, X0, y, 110, logo_h, {"anthropic": "Anthropic", "openai": "OpenAI"}[lab], size=pcol)
        # Ratio, large and bold, flush right on the logo line.
        ratio = prom / rev
        s.text(XR, y + logo_h / 2 + 17 * 0.36, "× " + fmt(ratio, lang, 2 if ratio < 1 else 1), size=17, role="mono",
               bold=True, anchor="end")
        # The wording under the logo, then the promise bar and the revenue bar, each with its amount 8 units past
        # its end.
        ty = y + logo_h + 6 + LABEL * 0.72
        s.lines(X0, ty, w, size=LABEL)
        by = ty + (len(w) - 1) * lead + 8
        S.nature_bar(s, X0, by, 20, {part: prom * sc}, BLUE, sw=1.0)
        s.text(X0 + prom * sc + 8, by + 15, amount_label(prom, lang, yearly=True, nd=0), size=SMALL, role="mono")
        S.nature_bar(s, X0, by + 24, 20, {"paid": rev * sc}, GREEN, sw=1.0)
        s.text(X0 + rev * sc + 8, by + 39, amount_label(rev, lang, yearly=True, nd=0), size=SMALL, role="mono")
        y += rh

    # Axis: ticks every 30 bn, the unit per year at the right end, then the sources note.
    s.line(X0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for v in range(0, vmax + 1, 30):
        s.line(X0 + v * sc, yb, X0 + v * sc, yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(X0 + v * sc, yb + 18, fmt(v, lang), size=SMALL, role="mono", anchor="middle")
    s.text(x1, yb + 36, tr("common.bn_per_year", lang), size=SMALL, anchor="end")
    ny = s.lines(X0, yb + 66, note_rows, size=SMALL, role="serif")
    # the nature of the promises: fill of the blue bars, « /an » of the labels
    ny = nature_legend(s, X0, ny + 30, lang, BLUE, XR - X0, motifs=("per_year",))
    s.h = ny + 14
    return s
