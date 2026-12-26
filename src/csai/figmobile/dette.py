"""Phone variant of fig_dette (who borrows for AI, how much, and from whom), 360 units wide.

Each borrower takes two lines: its logo and three figures, then a debt interval on the logarithmic scale
beside a bar showing the lender shares. The totals, the note and the strip of named lenders follow.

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

import json

import numpy as np
import pandas as pd

from .. import svg as S
from ..figures import (
    DEBT_LENDER_COL,
    INK,
    LABEL,
    NAMED_LENDERS,
    RES,
    SMALL,
    TAB,
    col_size,
    debt_amount,
    debt_grid,
    debt_interval,
    debt_legend,
    debt_mix,
    debt_name,
    debt_note,
    debt_rows,
    debt_scale,
    debt_total,
    logo_or_name,
    nodes,
    pct,
)
from ..i18n import tr

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
L, R = 16, 344            # side gutters


def _named(nid: str, label: str) -> str | None:
    """Return the name to print beside a logo, or None when the logo reads as a name on its own.

    A square emblem alone is not readable as a name: any logo narrower than 1.5:1 keeps its name beside it.

    Parameters
    ----------
    nid : str
        Identifier of the company, as in the CSV files and the logo file names.
    label : str
        The company's display name.

    Returns
    -------
    str or None
        ``label`` when the logo's width over height is below 1.5, None otherwise.
    """
    return label if S.logo_ratio(nid) < 1.5 else None


def _nb(t: str) -> str:
    """Turn the space before each of : ; ? ! into a no-break space.

    French spaces before : ; ? ! never break (a colon alone on a line); svg.text prints them as word spaces.

    Parameters
    ----------
    t : str
        The text to protect.

    Returns
    -------
    str
        The same text, with U+00A0 in place of each space that precedes : ; ? or !.
    """
    for c in ":;?!":
        t = t.replace(" " + c, "\u00a0" + c)
    return t


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of fig_dette: who borrows for AI, how much, and from whom.

    Only the borrowers with a positive mid debt are drawn, largest first. Each takes a logo line with its three
    numbers (amount, share secured on chips or data centers, share off balance sheet) and a low-to-high interval
    next to a bar split by type of lender. The totals, the note and the named lenders (two
    per row) follow. The canvas height is set at the end.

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
        When the debt split by lender type does not add up to each borrower's mid debt.
    """
    # Debt per final borrower (mid, low, high, off balance sheet, undrawn lines), the overall totals and shares,
    # and the debt instruments one by one.
    bb = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    dj = json.loads((RES / "debt.json").read_text())
    m = debt_rows()
    # Mid debt per borrower (rows) and lender type (columns), and the part secured on GPUs or data centers.
    by_type = m.groupby(["final_borrower", "lender_type"]).bn_mid.sum().unstack(fill_value=0.0)
    secured = m[m.collateral.isin(["gpu", "data_center"])].groupby("final_borrower").bn_mid.sum()
    # ab keeps every borrower for the note (Anthropic and OpenAI owe nothing in their own name); only the
    # borrowers with debt are drawn, largest first.
    ab = bb.copy()
    bb = bb[bb.debt_mid > 0].sort_values("debt_mid", ascending=False)
    # The split by lender type adds up to each borrower's total, within 1e-6 bn.
    assert np.allclose(by_type.reindex(columns=DEBT_LENDER_COL, fill_value=0).sum(axis=1).reindex(bb.index),
                       bb.debt_mid, atol=1e-6)
    nd = nodes()
    # Display name: the debt figure's own wording when it has one, the usual name otherwise.
    nm = lambda i: debt_name(i, lang, nd)
    # Amount lent by each named lender, largest first.
    lt = pd.read_csv(TAB / "debt_by_lender.csv")
    lt = lt[lt.lender_id.isin(NAMED_LENDERS)].groupby("lender_id", sort=False).bn_mid.sum().sort_values(ascending=False)

    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, tr("dette.title", lang), tr("dette.desc", lang), lang)

    # ---- legend: lender types flowing over several lines, then the interval
    y = debt_legend(s, L, R, lang)
    # Interval legend: a 26-unit line with end ticks, like the low-to-high line on each bar, then its wrapped
    # explanation to its right.
    y += 24
    s.line(L, y - 4, L + 26, y - 4, stroke=INK, sw=1.1)
    s.line(L, y - 9, L, y + 1, stroke=INK, sw=1.1)
    s.line(L + 26, y - 9, L + 26, y + 1, stroke=INK, sw=1.1)
    s.circle(L + 13, y - 4, 3.2, fill=INK, stroke="#fff", sw=0.6)
    # The desktop figure's two lines, joined by a space and wrapped to the narrow column.
    itv = " ".join(tr("dette.interval", lang))
    y = s.lines(L + 34, y, S.wrap(itv, R - L - 34, SMALL, "sans"), size=SMALL, lead=1.22)

    # ---- column heads (amount, secured, off balance sheet), right of the logos
    cA, cB, cC = 184, 258, 318
    hb = y + 49                               # baseline of the heads' last line
    s.text(cA, hb, tr("dette.central", lang), size=12, anchor="middle")
    # The phone's own line breaks, narrower than the desktop figure's.
    hB = tr("dette.secured_head_mobile", lang)
    hC = tr("dette.off_balance_head_mobile", lang)
    # Heads of several lines share their last baseline hb, so their first line moves up with the number of
    # lines.
    lead = 1.1
    s.lines(cB, hb - (len(hB) - 1) * SMALL * lead, hB, size=SMALL, anchor="middle", lead=lead)
    s.lines(cC, hb - (len(hC) - 1) * SMALL * lead, hC, size=SMALL, anchor="middle", lead=lead)

    # ---- rows: logo and figures above a log interval and a lender mix bar
    x0, x1 = 36, 231
    mix_x = 254
    position, ticks = debt_scale(bb, x0, x1)
    logo_w, logo_h = 128, 28
    # One logo size for every borrower, with its name included when _named keeps it.
    entries = [(i, _named(i, nm(i))) for i in bb.index if S.has_logo(i)]
    col = S.column_size(entries, logo_h, max_width=logo_w)
    row_h = 59
    top = hb + 52
    yb = top + row_h * len(bb) - 5
    s.text(L, hb + 23, tr("dette.scale", lang), size=12)
    s.text((mix_x + R) / 2, hb + 23, tr("dette.mix", lang), size=12, anchor="middle")
    debt_grid(s, position, ticks, top - 9, top - 5, lang)
    # An en dash stands for a share under 0.5%.
    dash = "–"
    for n, (i, r) in enumerate(bb.iterrows()):
        yr = top + n * row_h
        if S.has_logo(i):
            s.logo(i, L, yr, logo_w, logo_h, nm(i), anchor="start", size=col, named=_named(i, nm(i)))
        else:
            s.text(L, yr + logo_h / 2 + LABEL * 0.35, nm(i), size=LABEL)
        # Baseline of the three numbers, level with the middle of the logo.
        tb = yr + logo_h / 2 + SMALL * 0.35
        s.text(cA, tb, debt_amount(r.debt_mid, lang), size=12, role="mono", anchor="middle")
        # Shares of the mid debt: secured on chips or data centers, and off balance sheet.
        sec = secured.get(i, 0.0) / r.debt_mid
        off = r.off_balance_mid / r.debt_mid
        s.text(cB, tb, pct(sec, lang) if sec > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        s.text(cC, tb, pct(off, lang) if off > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        ym = yr + logo_h + 12
        for bn in ticks:
            x = position(bn)
            s.line(x, ym - 8, x, ym + 8, stroke=S.RULE_SOFT, sw=0.8)
        debt_interval(s, position, ticks, ym, r.debt_low, r.debt_mid, r.debt_high)
        debt_mix(s, by_type.loc[i], r.debt_mid, mix_x, ym, R - mix_x)

    # ---- totals and note
    tot, sh = dj["totals"]["ai_debt"], dj["shares_mid"]
    # The desktop figure's two lines, joined by a space.
    tot_txt = " ".join(debt_total(tot, sh, lang))
    # _nb glues each French colon or semicolon to the word before it, so neither starts a line.
    y = s.lines(L, yb + 28, S.wrap(_nb(tot_txt), R - L, LABEL, "serif"), size=LABEL, role="serif")
    note = debt_note(ab, lang, nd)
    y = s.lines(L, y + 28, S.wrap(_nb(note), R - L, SMALL, "serif"), size=SMALL, role="serif")

    # ---- the named lenders, by amount lent, two per row
    hd = tr("dette.lenders_head", lang)
    y = s.lines(L, y + 32, S.wrap(_nb(hd), R - L, SMALL, "sans", True), size=SMALL, bold=True)
    # Lender labels, shortened by dropping " Asset Management" so they fit the half-width cells.
    labels = pd.read_csv(TAB / "debt_by_lender.csv").drop_duplicates("lender_id").set_index("lender_id").lender_label
    labels = labels.str.replace(" Asset Management", "", regex=False)
    # Two cells per row, 62 units tall: the logo (or the name) on top, the amount lent under it.
    cellw = (R - L) / 2
    yy = y + 12
    lcol = col_size([(i, labels[i]) for i in lt.index], 30, "start", max_width=cellw - 30)
    for k, (i, v) in enumerate(lt.items()):
        cx = L + (k % 2) * cellw
        cy = yy + (k // 2) * 62
        logo_or_name(s, i, labels[i], cx, cy, cellw - 30, 30, anchor="start", size=SMALL, col=lcol)
        s.text(cx, cy + 46, debt_amount(v, lang), size=13, role="mono")
    # Final height: down to the last row of cells.
    s.h = yy + 62 * ((len(lt) + 1) // 2) - 4
    return s
