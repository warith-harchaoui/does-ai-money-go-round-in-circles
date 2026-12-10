"""Phone variant of fig_dette (who borrows for AI, how much, and from whom), 360 units wide.

Each borrower takes two lines: its logo on the left with its three numbers in columns on the right (amount, share
secured on chips or data centers, share off balance sheet), then its bar across the whole width, split by type of
lender, with the line from the low to the high reading. The legend, the totals, the note and the strip of named
lenders (two per row) are stacked under it.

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

import json
import math

import numpy as np
import pandas as pd

from .. import svg as S
from ..figures import (BN, DEBT_NAMES, INK, LABEL, LENDER_COL, LENDER_LAB, LENDER_TYPES, NAMED_LENDERS, NEUTRAL, RES,
                       SMALL, TAB, col_size, debt_rows, fmt, logo_or_name, money, name, nodes, pct)

W = 360
L, R = 16, 344            # side gutters


def _named(nid: str, label: str) -> str | None:
    """A square emblem alone is not readable as a name: any logo narrower than 1.5:1 keeps its name beside it."""
    return label if S.logo_ratio(nid) < 1.5 else None


def _nb(t: str) -> str:
    """French spaces before : ; ? ! never break (a colon alone on a line); svg.text prints them as word spaces."""
    for c in ":;?!":
        t = t.replace(" " + c, "\u00a0" + c)
    return t


def figure(lang: str) -> S.Svg:
    bb = pd.read_csv(TAB / "debt_by_borrower.csv").set_index("final_borrower")
    dj = json.loads((RES / "debt.json").read_text())
    m = debt_rows()
    by_type = m.groupby(["final_borrower", "lender_type"]).bn_mid.sum().unstack(fill_value=0.0)
    secured = m[m.collateral.isin(["gpu", "data_center"])].groupby("final_borrower").bn_mid.sum()
    ab = bb.copy()
    bb = bb[bb.debt_mid > 0].sort_values("debt_mid", ascending=False)
    assert np.allclose(by_type.sum(axis=1).reindex(bb.index), bb.debt_mid, atol=1e-6)
    nd = nodes()
    nm = lambda i: DEBT_NAMES.get(i, {}).get(lang) or name(i, lang, nd)
    lt = pd.read_csv(TAB / "debt_by_lender.csv")
    lt = lt[lt.lender_id.isin(NAMED_LENDERS)].groupby("lender_id", sort=False).bn_mid.sum().sort_values(ascending=False)

    t = {"fr": ("Qui emprunte pour l'IA, combien, et auprès de qui",
                "Dette liée à l'IA due aujourd'hui, par emprunteur final, découpée par type de prêteur ; trait de la lecture basse à la haute ; part gagée sur des puces ou des centres de données ; part hors bilan."),
         "en": ("Who borrows for AI, how much, and from whom",
                "AI-linked debt owed today, by final borrower, split by type of lender; line from the low to the high reading; share secured on chips or data centers; share off the balance sheet.")}[lang]
    s = S.Svg(W, 100, *t, lang)

    # ---- legend: lender types flowing over several lines, then the interval
    y = 20
    head = {"fr": "Prêteur :", "en": "Lender:"}[lang]
    s.text(L, y, head, size=SMALL, bold=True)
    x = L + S.width(head, SMALL, "sans", True) + 10
    for ty in LENDER_TYPES:
        wd = 23 + S.width(LENDER_LAB[lang][ty], SMALL)
        if x + wd > R:
            x, y = L, y + 20
        s.rect(x, y - 10, 18, 11, fill=LENDER_COL[ty])
        s.text(x + 23, y, LENDER_LAB[lang][ty], size=SMALL)
        x += wd + 14
    y += 24
    s.line(L, y - 4, L + 26, y - 4, stroke=INK, sw=1.1)
    s.line(L, y - 9, L, y + 1, stroke=INK, sw=1.1)
    s.line(L + 26, y - 9, L + 26, y + 1, stroke=INK, sw=1.1)
    itv = {"fr": "de la lecture basse (dette directement liée à l'IA, montants fermes) à la haute "
                 "(avec la dette plus ancienne des mêmes bilans et les lignes non tirées)",
           "en": "from the low reading (debt tied directly to AI, firm amounts) to the high one "
                 "(with the older debt of the same balance sheets and undrawn lines)"}[lang]
    y = s.lines(L + 34, y, S.wrap(itv, R - L - 34, SMALL, "sans"), size=SMALL, lead=1.22)

    # ---- column heads (amount, secured, off balance sheet), right of the logos
    cA, cB, cC = 194, 258, 318
    hb = y + 58                               # baseline of the heads' last line
    s.text(cA, hb, BN[lang], size=SMALL, anchor="middle")
    hB = {"fr": ["gagée sur", "puces ou", "centres"], "en": ["secured", "on chips", "or DCs"]}[lang]
    hC = {"fr": ["hors", "bilan"], "en": ["off", "balance", "sheet"]}[lang]
    lead = 1.1
    s.lines(cB, hb - (len(hB) - 1) * SMALL * lead, hB, size=SMALL, anchor="middle", lead=lead)
    s.lines(cC, hb - (len(hC) - 1) * SMALL * lead, hC, size=SMALL, anchor="middle", lead=lead)

    # ---- rows: logo line, then the bar across the width
    x0, x1 = L, R - 10
    vmax = 50 * math.ceil(bb.debt_high.max() / 50)
    sc = (x1 - x0) / vmax
    logo_w, logo_h = 150, 28
    entries = [(i, _named(i, nm(i))) for i in bb.index if S.has_logo(i)]
    col = S.column_size(entries, logo_w, logo_h)
    row_h = 62
    top = hb + 12
    dash = "–"
    for n, (i, r) in enumerate(bb.iterrows()):
        yr = top + n * row_h
        if S.has_logo(i):
            s.logo(i, L, yr, logo_w, logo_h, nm(i), anchor="start", size=col, named=_named(i, nm(i)))
        else:
            s.text(L, yr + logo_h / 2 + LABEL * 0.35, nm(i), size=LABEL)
        tb = yr + logo_h / 2 + SMALL * 0.35
        s.text(cA, tb, fmt(r.debt_mid, lang, 0 if r.debt_mid >= 10 else 1), size=SMALL, role="mono", anchor="middle")
        sec = secured.get(i, 0.0) / r.debt_mid
        off = r.off_balance_mid / r.debt_mid
        s.text(cB, tb, pct(sec, lang) if sec > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        s.text(cC, tb, pct(off, lang) if off > 0.005 else dash, size=SMALL, role="mono", anchor="middle")
        by = yr + logo_h + 8                      # top of the bar band
        for gx in range(0, int(vmax) + 1, 50):
            s.line(x0 + gx * sc, by - 4, x0 + gx * sc, by + 20, stroke=S.RULE_SOFT, sw=0.8)
        xx = x0
        for ty in LENDER_TYPES:
            v = by_type.loc[i].get(ty, 0.0) if i in by_type.index else 0.0
            if v > 0:
                s.rect(xx, by, v * sc, 16, fill=LENDER_COL[ty])
                xx += v * sc
        ym = by + 8
        a, b = x0 + r.debt_low * sc, x0 + r.debt_high * sc
        s.line(a, ym, b, ym, stroke=INK, sw=1.1)
        s.line(a, ym - 6, a, ym + 6, stroke=INK, sw=1.1)
        s.line(b, ym - 6, b, ym + 6, stroke=INK, sw=1.1)
    yb = top + row_h * len(bb) - 2
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in range(0, int(vmax) + 1, 50):
        s.line(x0 + gx * sc, yb, x0 + gx * sc, yb + 4, stroke=NEUTRAL, sw=0.9)
        s.text(x0 + gx * sc, yb + 18, fmt(gx, lang), size=SMALL, role="mono",
               anchor="start" if gx == 0 else "middle")
    s.text(x1, yb + 34, BN[lang], size=SMALL, anchor="end")

    # ---- totals and note
    tot, sh = dj["totals"]["ai_debt"], dj["shares_mid"]
    tot_txt = {"fr": f"En tout : {money(tot['mid'], lang)} (de {money(tot['low'], lang)} à {money(tot['high'], lang)}). "
                     f"{pct(sh['by_lender_type']['bond_market'], lang)} vient du marché obligataire, "
                     f"{pct(sh['gpu_or_data_center'], lang)} est gagée sur des puces ou des centres de données, "
                     f"{pct(sh['off_balance'], lang)} est hors bilan.",
               "en": f"In all: {money(tot['mid'], lang)} (from {money(tot['low'], lang)} to {money(tot['high'], lang)}). "
                     f"{pct(sh['by_lender_type']['bond_market'], lang)} comes from the bond market, "
                     f"{pct(sh['gpu_or_data_center'], lang)} is secured on chips or data centers, "
                     f"{pct(sh['off_balance'], lang)} is off the balance sheet."}[lang]
    y = s.lines(L, yb + 64, S.wrap(_nb(tot_txt), R - L, LABEL, "serif"), size=LABEL, role="serif")
    note = {"fr": f"{name('anthropic', lang, nd)} et {name('openai', lang, nd)} n'empruntent pas en leur nom : les {money(ab.loc['anthropic', 'debt_mid'], lang)} "
                  f"d'{name('anthropic', lang, nd)} sont empruntés par des véhicules qui achètent les puces et bâtissent le campus qu'il loue. Leurs lignes non tirées "
                  f"({money(ab.loc['anthropic', 'undrawn_high'], lang)} et {money(ab.loc['openai', 'undrawn_high'], lang)}) "
                  f"ne comptent que dans la lecture haute. SoftBank emprunte pour financer ses parts dans OpenAI ; le groupe Musk réunit SpaceX, xAI, X et Tesla.",
            "en": f"{name('anthropic', lang, nd)} and {name('openai', lang, nd)} borrow nothing in their own name: {name('anthropic', lang, nd)}'s "
                  f"{money(ab.loc['anthropic', 'debt_mid'], lang)} is borrowed by vehicles that buy the chips and build the campus it rents. Their undrawn lines "
                  f"({money(ab.loc['anthropic', 'undrawn_high'], lang)} and {money(ab.loc['openai', 'undrawn_high'], lang)}) "
                  f"count only in the high reading. SoftBank borrows to fund its OpenAI stake; the Musk group gathers SpaceX, xAI, X and Tesla."}[lang]
    y = s.lines(L, y + 28, S.wrap(_nb(note), R - L, SMALL, "serif"), size=SMALL, role="serif")

    # ---- the named lenders, by amount lent, two per row
    hd = {"fr": "Prêteurs nommés par les sources, par montant prêté :",
          "en": "Lenders named by the sources, by amount lent:"}[lang]
    y = s.lines(L, y + 32, S.wrap(_nb(hd), R - L, SMALL, "sans", True), size=SMALL, bold=True)
    labels = pd.read_csv(TAB / "debt_by_lender.csv").drop_duplicates("lender_id").set_index("lender_id").lender_label
    labels = labels.str.replace(" Asset Management", "", regex=False)
    cellw = (R - L) / 2
    yy = y + 12
    lcol = col_size([(i, labels[i]) for i in lt.index], cellw - 30, 30, "start")
    for k, (i, v) in enumerate(lt.items()):
        cx = L + (k % 2) * cellw
        cy = yy + (k // 2) * 62
        logo_or_name(s, i, labels[i], cx, cy, cellw - 30, 30, anchor="start", size=SMALL, col=lcol)
        s.text(cx, cy + 46, money(v, lang, 0 if v >= 10 else 1), size=13, role="mono")
    s.h = yy + 62 * ((len(lt) + 1) // 2) - 4
    return s
