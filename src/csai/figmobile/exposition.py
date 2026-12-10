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
from ..figures import BN, LAYER, LIGHT, NEUTRAL, SMALL, TAB, col_size, fmt, logo_or_name, name, nodes

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
L, R = 20, 340            # side margins


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of ``fig_exposition``: who carries the two labs' promises, relative to its own value.

    Only the sellers whose promises reach at least 0.01 of their value are drawn, largest ratio first, on a
    logarithmic scale from 0.01 to 10. A bar is dashed when its lower reading is zero (a ceiling only, nothing
    firm). The layer legend, the ceiling legend and the note close the column. The canvas height is set at the end.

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
    t = {"fr": ("Qui porte les promesses des deux laboratoires, rapportées à sa propre valeur",
                "Promesses d'achat d'OpenAI et d'Anthropic reçues par chaque vendeur, divisées par sa capitalisation ou sa dernière valorisation. Échelle logarithmique."),
         "en": ("Who carries the two labs' promises, relative to its own value",
                "OpenAI's and Anthropic's purchase promises received by each seller, divided by its market value or last valuation. Logarithmic scale.")}[lang]
    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, *t, lang)

    logo_w, logo_h = 128, 26          # logo slot of each row
    xr = 186                          # ratio column (start)
    head_h, bar_h, gap = 32, 17, 14   # logo line, bar, space before the next seller
    row_h = head_h + bar_h + gap
    top = 52

    # Log scale from 0.01 to 10 across the full width; X pins any value under 0.01 to the left edge.
    lo, hi = math.log10(0.01), math.log10(10)
    X = lambda v: L + (R - L) * (math.log10(max(v, 0.01)) - lo) / (hi - lo)

    # column headers
    s.text(xr, top - 14, {"fr": "rapport", "en": "ratio"}[lang], size=SMALL)
    s.text(R, top - 32, {"fr": "promis / valeur", "en": "promised / value"}[lang], size=SMALL, anchor="end")
    s.text(R, top - 14, BN[lang], size=SMALL, anchor="end")

    col = col_size([(i, name(i, lang, nd)) for i in ex.index], logo_w, logo_h, anchor="start")
    for n, (i, r) in enumerate(ex.iterrows()):
        y = top + n * row_h
        c = S.LAYER_COLOR[r.layer]
        logo_or_name(s, i, name(i, lang, nd), L, y, logo_w, logo_h, anchor="start", col=col)
        rv = r.labs_over_value_mid
        # Ratio decimals: three below 0.1, two below 1, one above.
        txt = "× " + fmt(rv, lang, 3 if rv < 0.1 else 2 if rv < 1 else 1)
        # Baseline of the numbers, level with the middle of the logo.
        base = y + logo_h / 2 + SMALL * 0.35
        s.text(xr, base, txt, size=SMALL, role="mono")
        s.text(R, base, f"{fmt(r.inflow_labs_mid, lang, 0 if r.inflow_labs_mid >= 10 else 1)} / "
                        f"{fmt(r.value_bn_usd, lang, 0 if r.value_bn_usd >= 10 else 1)}",
               size=SMALL, role="mono", anchor="end")
        yb = y + head_h
        for v in (0.1, 1, 10):            # gridlines, only through the bar band
            s.line(X(v), yb - 3, X(v), yb + bar_h + 3, stroke=S.RULE_SOFT, sw=0.8)
        # A bar is dashed when its low reading is zero: the promise is only a ceiling ("up to"), nothing firm.
        ceiling_only = r.labs_over_value_low < 1e-9
        extra = 'stroke-dasharray="4 2"' if ceiling_only else ""
        s.rect(X(0.01), yb, X(rv) - X(0.01), bar_h, fill=LIGHT[c], stroke=c, sw=1.1, extra=extra)

    # Axis 4 units under the last bar, ticks at 0.01, 0.1, 1 and 10, with a decimal comma in French; the end
    # labels are aligned inward so they stay inside the margins.
    ya = top + row_h * len(ex) - gap + 4
    s.line(L, ya, R, ya, stroke=NEUTRAL, sw=0.9)
    for v, lab in ((0.01, "0,01" if lang == "fr" else "0.01"), (0.1, "0,1" if lang == "fr" else "0.1"), (1, "1"), (10, "10")):
        s.line(X(v), ya, X(v), ya + 4, stroke=NEUTRAL, sw=0.9)
        anchor = "start" if v == 0.01 else "end" if v == 10 else "middle"
        s.text(X(v), ya + 18, lab, size=SMALL, role="mono", anchor=anchor)

    # legend: the three layers on one line, the dashed ceiling on its own, then the note
    ly = ya + 48
    xx = L
    for lay in ("compute", "hardware", "models"):
        c = S.LAYER_COLOR[lay]
        s.rect(xx, ly - 10, 20, 12, fill=LIGHT[c], stroke=c, sw=1.1)
        s.text(xx + 26, ly, LAYER[lang][lay], size=SMALL)
        xx += 26 + S.width(LAYER[lang][lay], SMALL) + 20
    # The three layer entries fit on one line.
    assert xx - 20 <= R, xx
    ly += 24
    s.rect(L, ly - 10, 20, 12, fill="#FFFFFF", stroke=NEUTRAL, sw=1.1, extra='stroke-dasharray="4 2"')
    ceil = {"fr": "plafond seul (« jusqu'à »), rien de ferme", "en": "ceiling only (“up to”), nothing firm"}[lang]
    rows = S.wrap(ceil, R - L - 26, SMALL, "sans")
    ly = s.lines(L + 26, ly, rows, size=SMALL)
    note = {"fr": "Amazon, Microsoft et Google sont rangés au calcul ; le groupe Musk loue ses puces à Anthropic.",
            "en": "Amazon, Microsoft and Google sit in compute; the Musk group rents its chips to Anthropic."}[lang]
    ny = s.lines(L, ly + 28, S.wrap(note, R - L, SMALL, "serif"), size=SMALL, role="serif")
    # Final height: 16 units under the note.
    s.h = ny + 16
    return s
