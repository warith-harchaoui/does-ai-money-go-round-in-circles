"""Phone variant of fig_etats: public AI money by kind and by layer, then who pays.

The desktop matrix (five kinds of money in rows, six layers in columns) is transposed into five stacked blocks, one
per kind of money; each block lists the layers that receive such money, one row each: the layer's name and its
counts on the left, the disc (same area scale as the desktop) and its amount on the right. The compute renters' rows
keep the red dashed frame of their desktop column. The note, the two rows of compute logos and the « Qui paie »
table follow, in one column.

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
from ..figures import (DATA_CLEAN, DATA_CUR, BLUE, priced_count, BN, BROWN, LIGHT, ORANGE, OTHER_COMPUTE, PURPLE, RED, RENTERS, ROOT, SMALL, TURQUOISE,
                       VEHICLE_NAMES, fmt, logo_row, money, net_of_tranches, nodes)

# Canvas width in SVG units, as in every phone variant; text keeps its desktop size, so the layout is
# built to fit this width.
W = 360
X0, X1 = 24, 336            # content band, 24-unit side margins
# Text sizes of this figure: layer names (14) and counts or amounts (12.5).
LABEL = 14.0
SUB = 12.5


def figure(lang: str) -> S.Svg:
    """Draw the phone variant of fig_etats: public AI money by kind and by layer, then who pays.

    Five stacked blocks, one per kind of money, list the layers that receive it; each disc's area is proportional
    to the amount, on the same scale as the desktop figure. The note, the two rows of compute logos and the « Qui
    paie » table (one row per country: flags, name, logos of its public vehicles, current public money) follow.
    The canvas height is set at the end.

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
        When a row of compute logos runs past the right margin, or when a country's vehicle logos reach its amount.
    """
    fs = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    nd = nodes()
    # Current flows only. Each company goes to its layer's column, a company with no layer to "public" (state to
    # state), and the compute renters to their own column.
    fs = fs[fs.current].copy()
    fs["col"] = fs.company.map(nd.layer).fillna("public")
    fs.loc[fs.company.isin(RENTERS), "col"] = "renters"
    # Amount of a flow: stock plus yearly money. Without fillna, a flow that lacks either value gets NaN and
    # drops out of the sums below.
    fs["v"] = (fs.stock_mid + fs.yearly_mid)
    # Kinds of money in display order, then their labels and colours.
    types = ["subsidy", "public_purchase", "equity_or_commitment", "portfolio", "national_purchases"]
    TL = {"fr": {"subsidy": "Subvention", "public_purchase": "Achat ou contrat public",
                 "equity_or_commitment": "Participation ou engagement", "portfolio": "Portefeuille coté d'un fonds",
                 "national_purchases": "Achats d'un pays (la Chine)"},
          "en": {"subsidy": "Subsidy", "public_purchase": "Public purchase or contract",
                 "equity_or_commitment": "Stake or commitment", "portfolio": "Listed holdings of a fund",
                 "national_purchases": "A country's purchases (China)"}}[lang]
    TC = {"subsidy": PURPLE, "public_purchase": BLUE, "equity_or_commitment": ORANGE, "portfolio": BROWN,
          "national_purchases": TURQUOISE}
    # Layers (the columns of the desktop matrix) in display order, then their labels.
    cols = ["hardware", "compute", "renters", "models", "uses", "public"]
    CL = {"fr": {"hardware": "Matériel", "compute": "Autre calcul", "renters": "Loueurs de calcul",
                 "models": "Modèles", "uses": "Usages", "public": "État à État"},
          "en": {"hardware": "Hardware", "compute": "Other compute", "renters": "Compute renters",
                 "models": "Models", "uses": "Uses", "public": "State to state"}}[lang]
    t = {"fr": ("L'argent public de l'IA entre par les deux extrémités de la chaîne",
                "Flux en cours d'un État ou d'un véhicule public vers une entreprise, par nature d'argent et par couche."),
         "en": ("Public AI money enters at both ends of the chain",
                "Current flows from a state or a public vehicle to a company, by kind of money and by layer.")}[lang]
    # Provisional height of 100: the real one is set at the end, once every block is placed.
    s = S.Svg(W, 100, *t, lang)
    # Disc scale: the largest total over one kind and one layer gets the largest radius, rmax = 20.
    vmax = float(fs.groupby(["money_type", "col"]).v.sum().max())
    rmax = 20.0
    dx = X1 - rmax - 4                      # discs centred on one vertical line, the largest flush with the margin

    y = 14
    for i, ty in enumerate(types):
        # block header: the kind of money, a disc of its colour in front
        hy = y + 20
        s.circle(X0 + 6, hy - SMALL * S.CAP / 2, 5.5, fill=LIGHT[TC[ty]], stroke=TC[ty], sw=1.1)
        s.text(X0 + 18, hy, TL[ty], size=15, bold=True)
        y = hy + 10
        for c in cols:
            g = fs[(fs.money_type == ty) & (fs.col == c)]
            if g.empty:
                continue
            tot = g.v.sum()
            # Disc area proportional to the amount, radius at least 2.5 so a small flow stays visible; no disc when no
            # amount is published.
            r = max(2.5, rmax * math.sqrt(tot / vmax)) if tot > 0 else 0
            # Row height: 44 units, more when the disc needs it (its diameter plus 12).
            rh = max(44.0, 2 * r + 12)
            cy = y + rh / 2
            s.line(X0, y, X1, y, stroke=S.RULE_SOFT, sw=0.8)
            # The compute renters keep the red dashed frame of their desktop column.
            if c == "renters":
                s.rect(X0 - 6, y + 3, X1 - X0 + 12, rh - 6, fill="none", stroke=RED, sw=1.2, rx=4,
                       extra='stroke-dasharray="5 3"')
            # Count line: the number of flows, then how many of them have a published amount (priced_count).
            n, k = len(g), int(g.disclosed.sum())
            cnt = {"fr": f"{n} flux, ", "en": f"{n} flow" + ("s" if n > 1 else "") + ", "}[lang] + priced_count(n, k, lang)
            s.text(X0, cy - 3, CL[c], size=LABEL, bold=True)
            s.text(X0, cy + 14, cnt, size=SUB)
            if tot > 0:
                s.circle(dx, cy, r, fill=LIGHT[TC[ty]], stroke=TC[ty], sw=1.1)
                # Amount left of the disc, 8 units clear of it.
                lab = money(tot, lang, 0 if tot >= 10 else 1)
                s.text(dx - max(r, 4) - 8, cy + 4.5, lab, size=SUB, role="mono", anchor="end")
            y += rh
        s.line(X0, y, X1, y, stroke=S.RULE_SOFT, sw=0.8)
        # 14 units between two blocks, none after the last one.
        y += 14 if i < len(types) - 1 else 0

    note = {"fr": "Aire du disque proportionnelle au montant publié. Les achats d'un pays ne sont pas de l'argent public : ils sont gardés à part.",
            "en": "Disc area proportional to the published amount. A country's purchases are not public money: they are kept apart."}[lang]
    ny = s.lines(X0, y + 24, S.wrap(note, X1 - X0, SMALL, "serif"), size=SMALL, role="serif")

    # who sits in the two compute layers: their logos, label on its own line, logos on rows below
    groups = [({"fr": "Loueurs de calcul :", "en": "Compute renters:"}[lang], [RENTERS[:3], RENTERS[3:]]),
              ({"fr": "Autre calcul :", "en": "Other compute:"}[lang], [OTHER_COMPUTE[:4], OTHER_COMPUTE[4:]])]
    lh = 22
    # One logo size for the four rows: the smallest size that fits every row.
    row_sz = min(S.row_size(ids, (0, 0, X1 - X0, 18)) for _, chunks in groups for ids in chunks)
    gy = ny + 10
    for lab, chunks in groups:
        gy += 22
        s.text(X0, gy, lab, size=SMALL, role="serif")
        gy += 6
        for ids in chunks:
            gy += lh
            end = logo_row(s, ids, X0, gy - lh / 2, X1 - X0, 18, nd, lang, size=row_sz)
            # A row of logos never runs past the right margin.
            assert end <= X1 + 0.5, (ids, end)
    ny = gy

    # who pays: each country's flag, its public vehicles' logos, its current public money, one column
    # Who pays: current public money only, China's purchases left out, stock and yearly amounts with blanks
    # counted as 0.
    al = pd.read_csv(DATA_CLEAN / "flows_states.csv")
    al = al[al.current & (al.money_type != "national_purchases")].copy()
    al["v"] = al.stock_mid.fillna(0) + al.yearly_mid.fillna(0)
    al = net_of_tranches(al, "v")                     # Japan's tranche for SB Energy is inside its $550 bn pledge
    # Per country: its total, its number of flows and its name; largest total first, ties broken by the
    # number of flows.
    byc = al.groupby("country").agg(v=("v", "sum"), n=("flow_id", "size"),
                                    label=(f"country_{lang}", "first")).sort_values(["v", "n"], ascending=False)
    # Each country's public vehicles, in order of first appearance, without repeats.
    veh = al.groupby("country").vehicle.agg(lambda x: list(dict.fromkeys(x)))
    head = {"fr": "Qui paie : argent public en cours, par pays (hors achats de la Chine)",
            "en": "Who pays: current public money, by country (China's purchases left out)"}[lang]
    # The header wraps short of the unit, which goes flush right on the header's last line.
    unit_w = S.width(BN[lang], SMALL)
    hrows = S.wrap(head, X1 - X0 - unit_w - 14, SMALL, "sans", bold=True)
    py = ny + 40
    py = s.lines(X0, py, hrows, size=SMALL, lead=1.3, bold=True)
    s.text(X1, py, BN[lang], size=SMALL, anchor="end")
    # 26 units per country row, flags 12 units tall.
    ch, fh = 26, 12.0
    # A joint entry (france_emirats) shows both flags; fw is the width of each country's flags, 3 units
    # between two flags.
    flags_of = {c: (c.split("_") if c == "france_emirats" else [c]) for c in byc.index}
    fw = {c: sum(S.flag_markup(f, 0, 0, fh, "")[1] for f in fl) + 3 * (len(fl) - 1) for c, fl in flags_of.items()}
    slot = max(fw.values())                 # the widest flag pair sets the slot, so no flag leaves the margin
    for k, (c, r) in enumerate(byc.iterrows()):
        cy = py + 10 + k * ch
        if k:
            s.line(X0, cy, X1, cy, stroke=S.RULE_SOFT, sw=0.6)
        fx = X0 + slot - fw[c]                # flags flush right in their slot
        for f in flags_of[c]:
            fx += s.flag(f, fx, cy + 7, fh, {"fr": "drapeau : ", "en": "flag: "}[lang] + r.label) + 3
        tx = X0 + slot + 6                    # names aligned, whatever the flags' proportions
        # The Emirates get a short name, which leaves room for their vehicles' logos.
        short = {"emirats": {"fr": "Émirats", "en": "UAE"}}.get(c, {}).get(lang, r.label)
        s.text(tx, cy + 17.5, short, size=SMALL)
        lx = tx + S.width(short, SMALL) + 8
        for v_ in veh[c]:
            if v_ != c and S.has_logo(v_):
                # a fund's logo ranks below its country's name: a smaller shared size than a row label's
                fsz, ffl = S.text_size(SMALL, emblem=1.6)
                lx += s.logo(v_, lx, cy + 17.5 - SMALL * S.CAP / 2 - fsz / 2, 60, fsz, VEHICLE_NAMES.get(v_, v_),
                             size=fsz, min_height=ffl) + 6
        assert lx - 6 < X1 - 32, (c, lx)      # the logos never reach the amount
        # Amount in bn, or an en dash when no amount is published.
        amt = fmt(r.v, lang, 0 if r.v >= 10 else 1) if r.v > 0 else "–"
        s.text(X1, cy + 17.5, amt, size=SMALL, role="mono", anchor="end")
    # Footnote: what the dash and the logos stand for.
    fy = py + 10 + len(byc) * ch + 22
    foot = {"fr": "– : flux en cours, aucun montant publié. Logos : fonds et véhicules publics de chaque pays.",
            "en": "–: current flows, no amount published. Logos: each country's funds and public vehicles."}[lang]
    fy = s.lines(X0, fy, S.wrap(foot, X1 - X0, SUB, "serif"), size=SUB, role="serif")
    # Final height: 16 units under the footnote.
    s.h = fy + 16
    return s
