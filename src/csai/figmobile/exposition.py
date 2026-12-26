"""Phone variant of ``fig_exposition``: who carries the two labs' promises, relative to its own value.

The desktop figure sets the sellers' logos in a left column facing the bars, with two number columns on the right.
At 360 units that leaves no room, so each seller takes two lines: its logo on the left with the ratio and the
promised / value amounts on the right, then its bar across the full width below. The log-scale gridlines are drawn
only through the bar bands (they would otherwise cross the logos and the numbers); the axis closes the column.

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
    LABS_CHAIN,
    LIGHT,
    NEUTRAL,
    SMALL,
    TAB,
    col_size,
    current_flows,
    fmt,
    logo_or_name,
    mostly_estimated,
    name,
    nature_legend,
    nodes,
    parts_of,
)
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
L, R = 20, 340            # side margins


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of ``fig_exposition``: who carries the two labs' promises, relative to its own value.

    Only the sellers whose promises reach at least 0.01 of their value are drawn, largest ratio first, on a
    logarithmic scale from 0.01 to 10. A bar takes the style of the part that holds most of the promise
    (``csai.svg.nature_style``), hollow when nothing firm holds most of it. The layer legend, the legend of the
    nature and the note close the column. The canvas height is set at the end.

    Parameters
    ----------
    lang : str
        Language of the texts, ``"fr"`` or ``"en"``.

    Returns
    -------
    csai.svg.Svg
        The figure, 360 units wide.

    Raises
    ------
    AssertionError
        When the layer legend runs past the right margin.
    """
    ex = pd.read_csv(TAB / "exposure_sellers_H1.csv", index_col=0)
    # Keep the sellers whose promises reach 1% of their value (the left end of the axis), largest ratio first.
    ex = ex[ex.labs_over_value_mid >= 0.01].sort_values("labs_over_value_mid", ascending=False)
    nd = nodes()
    cf = current_flows(1.0)
    cf = cf[(cf.kind == "purchase") & cf.source.isin(LABS_CHAIN)]   # the labs' promises, for the nature of each bar
    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, tr("exposition.title", lang), tr("exposition.desc", lang), lang)

    logo_w, logo_h = 128, 26          # logo slot of each row
    xr = 172                          # ratio column (start), clear of the « ≈ » of the amounts
    head_h, bar_h, gap = 32, 17, 14   # logo line, bar, space before the next seller
    row_h = head_h + bar_h + gap
    top = 52

    # Log scale from 0.01 to 10 across the full width; X pins any value under 0.01 to the left edge.
    lo, hi = math.log10(0.01), math.log10(10)
    X = lambda v: L + (R - L) * (math.log10(max(v, 0.01)) - lo) / (hi - lo)

    # column headers
    s.text(xr, top - 14, tr("exposition.ratio_head", lang), size=SMALL)
    s.text(R, top - 32, tr("exposition.value_head", lang), size=SMALL, anchor="end")
    s.text(R, top - 14, tr("common.bn", lang), size=SMALL, anchor="end")

    col = col_size([(i, name(i, lang, nd)) for i in ex.index], logo_h, anchor="start")
    for n, (i, r) in enumerate(ex.iterrows()):
        y = top + n * row_h
        c = S.LAYER_COLOR[r.layer]
        logo_or_name(s, i, name(i, lang, nd), L, y, logo_w, logo_h, anchor="start", col=col)
        rv = r.labs_over_value_mid
        pp = parts_of(cf[cf.target == i])
        assert abs(pp["total"] - r.inflow_labs_mid) < 1e-6, (i, pp["total"], r.inflow_labs_mid)
        # Ratio decimals: three below 0.1, two below 1, one above.
        txt = "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1)
        # Baseline of the numbers, level with the middle of the logo.
        base = y + logo_h / 2 + SMALL * 0.35
        s.text(xr, base, txt, size=SMALL, role="mono")
        s.text(R, base, f"{fmt(r.inflow_labs_mid, lang, 0 if r.inflow_labs_mid >= 10 else 1, mostly_estimated(pp))} / "
                        f"{fmt(r.value_bn_usd, lang, 0 if r.value_bn_usd >= 10 else 1)}",
               size=SMALL, role="mono", anchor="end")
        yb = y + head_h
        for v in (0.1, 1, 10):            # gridlines, only through the bar band
            s.line(X(v), yb - 3, X(v), yb + bar_h + 3, stroke=S.RULE_SOFT, sw=0.8)
        # On a logarithmic axis a bar cannot be split: it takes the style of the part holding most of the promise
        # (solid paid, light committed, hollow when nothing firm holds most of it).
        st = S.nature_style(S.dominant(pp), c)
        s.rect(X(0.01), yb, X(rv) - X(0.01), bar_h, fill=st["fill"], stroke=c, sw=1.1)

    # Axis 4 units under the last bar, ticks at 0.01, 0.1, 1 and 10, with a decimal comma in French; the end
    # labels are aligned inward so they stay inside the margins.
    ya = top + row_h * len(ex) - gap + 4
    s.line(L, ya, R, ya, stroke=NEUTRAL, sw=0.9)
    for v, lab in ((0.01, fmt(0.01, lang, 2)), (0.1, fmt(0.1, lang, 1)), (1, "1"), (10, "10")):
        s.line(X(v), ya, X(v), ya + 4, stroke=NEUTRAL, sw=0.9)
        anchor = "start" if v == 0.01 else "end" if v == 10 else "middle"
        s.text(X(v), ya + 18, lab, size=SMALL, role="mono", anchor=anchor)

    # legend: the three layers on one line, the nature of the promises in gray, then the note
    ly = ya + 48
    xx = L
    for lay in ("compute", "hardware", "models"):
        c = S.LAYER_COLOR[lay]
        s.rect(xx, ly - 10, 20, 12, fill=LIGHT[c], stroke=c, sw=1.1)
        s.text(xx + 26, ly, tr(f"common.layer.{lay}", lang), size=SMALL)
        xx += 26 + S.width(tr(f"common.layer.{lay}", lang), SMALL) + 20
    # The three layer entries fit on one line.
    assert xx - 20 <= R, xx
    ly = nature_legend(s, L, ly + 24, lang, NEUTRAL, R - L)
    note = tr("exposition.note", lang)
    ny = s.lines(L, ly + 28, S.wrap(note, R - L, SMALL, "serif"), size=SMALL, role="serif")
    # Final height: 16 units under the note.
    s.h = ny + 16
    return s
