"""Phone variant of « aller-retour » (figures.fig_aller_retour): 360 units wide, text at full size.

Each pair takes two lines: investor logo → investee logo on the left with « covered / purchases (share) » flush right,
then its bar across the whole width. Legend stacked above, axis below, the closing sentence wrapped.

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

import pandas as pd

from .. import svg as S
from ..figures import (BLUE, BN, LABEL, LIGHT, M, NEUTRAL, ORANGE, SMALL, TAB, col_size, fmt, logo_or_name, money,
                       name, nodes, pct)

W = 360


def figure(lang: str) -> S.Svg:
    rt = pd.read_csv(TAB / "roundtrip_pairs.csv")
    rt = rt[rt.roundtrip_bn >= 1].sort_values("purchases_back_bn", ascending=False).reset_index(drop=True)
    nd = nodes()
    m = M()["deterministic"]["H1_mid"]
    t = {"fr": ("Ce que chaque aller-retour rend au vendeur",
                "Pour chaque paire où un vendeur détient une participation chez son client : l'achat du client au vendeur, et la part que la participation couvre."),
         "en": ("What each round trip hands back to the seller",
                "For each pair where a seller holds a stake in its customer: the customer's purchases from the seller, and the share the stake covers.")}[lang]
    x0, x1 = 18, 342
    row_h, top = 62, 92
    tot = {"fr": f"Sur tout le réseau, les participations des vendeurs couvrent {money(m['roundtrip_dollars'], lang)} "
                 f"des {money(m['total_purchases'], lang)} d'achats en cours : {pct(m['roundtrip_share_of_purchases'], lang, 1)}.",
           "en": f"Across the whole network, sellers' stakes cover {money(m['roundtrip_dollars'], lang)} "
                 f"of the {money(m['total_purchases'], lang)} of current purchases: {pct(m['roundtrip_share_of_purchases'], lang, 1)}."}[lang]
    tot_rows = S.wrap(tot, x1 - x0, LABEL, "serif")
    yb = top + row_h * len(rt) - 6
    H = yb + 58 + len(tot_rows) * LABEL * 1.25
    s = S.Svg(W, H, *t, lang)

    # legend, one entry per line
    s.rect(x0, 12, 22, 12, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
    s.text(x0 + 30, 23, {"fr": "achats du client à l'investisseur", "en": "the investee's purchases from its investor"}[lang], size=SMALL)
    s.rect(x0, 32, 22, 12, fill=ORANGE)
    s.text(x0 + 30, 43, {"fr": "dont couverts par la participation reçue", "en": "of which covered by the stake received"}[lang], size=SMALL)
    s.text(x0, 68, {"fr": "investisseur → client", "en": "investor → investee"}[lang], size=SMALL)
    s.text(x1, 68, {"fr": "couvert / achats", "en": "covered / purchases"}[lang], size=SMALL, anchor="end")
    s.line(x0, 76, x1, 76, stroke=S.RULE_SOFT, sw=0.8)

    vmax = rt.purchases_back_bn.max()
    sc = (x1 - x0) / vmax
    ticks = [g for g in (0, 50, 100, 150, 200, 250) if g <= vmax]
    for gx in ticks:
        s.line(x0 + gx * sc, top + 22, x0 + gx * sc, yb, stroke=S.RULE_SOFT, sw=0.8)
    lw, aw = 96, 84             # investor slot (flush right), investee slot (flush left)
    ax = x0 + lw + 12
    col = min(col_size([(i, name(i, lang, nd)) for i in rt.investor], lw, 26, "end"),
              col_size([(i, name(i, lang, nd)) for i in rt.investee], aw, 26, "start"))
    for n, r in rt.iterrows():
        y = top + n * row_h
        logo_or_name(s, r.investor, name(r.investor, lang, nd), x0, y - 4, lw, 26, anchor="end", col=col)
        s.text(ax, y + 14, "→", size=LABEL, anchor="middle")
        logo_or_name(s, r.investee, name(r.investee, lang, nd), ax + 12, y - 4, aw, 26, anchor="start", col=col)
        share = r.roundtrip_bn / r.purchases_back_bn
        s.text(x1, y + 14,
               f"{fmt(r.roundtrip_bn, lang, 0 if r.roundtrip_bn >= 10 else 1)} / {fmt(r.purchases_back_bn, lang, 0)} ({pct(share, lang)})",
               size=SMALL, role="mono", anchor="end")
        s.rect(x0, y + 26, r.purchases_back_bn * sc, 18, fill=LIGHT[BLUE], stroke=BLUE, sw=1.0)
        s.rect(x0, y + 26, r.roundtrip_bn * sc, 18, fill=ORANGE)
    s.line(x0, yb, x1, yb, stroke=NEUTRAL, sw=0.9)
    for gx in ticks:
        anchor = "start" if gx == 0 else "middle"
        s.text(x0 + gx * sc, yb + 16, fmt(gx, lang), size=SMALL, role="mono", anchor=anchor)
    s.text(x1, yb + 34, BN[lang], size=SMALL, anchor="end")
    s.lines(x0, yb + 62, tot_rows, size=LABEL, role="serif")
    return s
