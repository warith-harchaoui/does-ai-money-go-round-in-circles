"""Phone variant of ``fig_asml``: what the hardware makers receive each year, then who pays ASML.

The desktop figure keeps its two panels and its logo column; at 360 units the bars only shorten, and the two
closing sentences wrap to the narrow width.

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
    BROWN,
    LABEL,
    NEUTRAL,
    ORANGE,
    SMALL,
    amount_label,
    asml_flows,
    asml_rows,
    asml_text,
    col_size,
    logo_or_name,
    mostly_estimated,
    name,
    nature_legend,
    nodes,
    parts_of,
    scaled,
)

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
L, R = 20, 340            # side margins


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of ``fig_asml``: what the hardware makers receive each year, then who pays ASML.

    Both panels share one bar scale (set by the largest hardware inflow) and one logo size. In the first panel the
    hardware makers are brown and ASML orange; in the second every payer is orange. ASML's bar has a thicker
    outline and a bold amount.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide, with the two panels and the two wrapped closing sentences.
    """
    hw, payers = asml_rows()
    nd = nodes()
    t = asml_text(lang)
    # 30 units per company row; the first panel starts at y = 74, under its title.
    row_h, top = 30, 74
    # y0: top of the second panel, after the first panel's rows and 54 units for its title.
    y0 = top + row_h * len(hw) + 54
    # The two closing sentences, wrapped now because their number of lines enters the canvas height; each line
    # takes 18 units.
    none = S.wrap(t["none"], R - L, SMALL, "sans")
    note = S.wrap(" ".join(t["note"]), R - L, SMALL, "serif")
    # yn: baseline of the first closing line. The canvas height adds both blocks, the 14-unit gap between them
    # and a 24-unit bottom margin.
    yn = y0 + row_h * len(payers) + 16
    s = S.Svg(W, yn + 18 * len(none) + 14 + 18 * len(note) + 24, t["title"], t["sub"], lang)
    # The yearly part of every current flow split by nature, then the label of each bar (« ≈ » when estimates make up
    # at least half of it, « /an »).
    cf = asml_flows()
    pp = {("hw", i): parts_of(cf[cf.target == i]) for i in hw.index}
    pp.update({("pay", i): parts_of(cf[(cf.target == "asml") & (cf.source == i)]) for i in payers.index})
    label = {k: amount_label(p["total"], lang, approx=mostly_estimated(p), yearly=True, nd=1) for k, p in pp.items()}
    # Bars run from x0 (right of the logo column) to at most x1, which leaves room for the amount after the
    # longest bar.
    x0 = 112
    x1 = min(262, R - 6 - S.width(label[("hw", hw.index[0])], SMALL, "mono"))
    sc = (x1 - x0) / float(hw.max())
    # One logo size for both panels, fitted in the logo column (x0 - L - 12 wide, 22 high).
    col = col_size([(i, name(i, lang, nd)) for i in list(hw.index) + list(payers.index)], 22)

    def rows(series, ystart, colour_of, panel):
        """Draw one panel: a row per company, its logo on the left, its bar and its yearly amount on the right.

        Parameters
        ----------
        series : pandas.Series
            Yearly amounts in bn dollars, indexed by company id, in the order the rows are drawn.
        ystart : float
            Top of the first row, in canvas units.
        colour_of : callable
            Takes a company id and returns the colour of its bar (a hex string).
        panel : str
            ``"hw"`` or ``"pay"``, the key of the panel in ``pp`` and ``label``.
        """
        for n, (i, v) in enumerate(series.items()):
            y = ystart + n * row_h
            c = colour_of(i)
            # Logo (or the name when there is no logo), flush right against the bars.
            logo_or_name(s, i, name(i, lang, nd), L, y - 1, x0 - L - 12, 22, anchor="end", col=col)
            # The bar, its outline thicker for ASML, then its amount 6 units past its end (bold for ASML).
            p = pp[(panel, i)]
            assert abs(p["total"] - v) < 1e-6, (i, p["total"], v)
            S.nature_bar(s, x0, y + 2, 18, scaled(p, sc), c, sw=1.4 if i == "asml" else 1.0)
            s.text(x0 + v * sc + 6, y + 16, label[(panel, i)], size=SMALL, role="mono", bold=i == "asml")

    # Panel a: what each hardware maker receives, ASML in orange among the brown bars.
    s.text(L, top - 26, t["a"], size=LABEL, bold=True)
    rows(hw, top, lambda i: ORANGE if i == "asml" else BROWN, "hw")
    # Panel b: who pays ASML, every bar in orange.
    s.text(L, y0 - 26, t["b"], size=LABEL, bold=True)
    rows(payers, y0, lambda i: ORANGE, "pay")
    # The two closing sentences, the second one in serif.
    s.lines(L, yn, none, size=SMALL)
    ny = s.lines(L, yn + 18 * len(none) + 14, note, size=SMALL, role="serif")
    # the nature of the amounts, in gray since the hue picks ASML out
    ny = nature_legend(s, L, ny + 30, lang, NEUTRAL, R - L, motifs=("approx", "per_year"))
    s.h = ny + 14
    return s
