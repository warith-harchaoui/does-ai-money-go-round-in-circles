"""Petit outillage SVG en Python standard, pour les figures du papier."""
import re
from html import escape


def insecable(s):
    """Espaces insécables dans les nombres : « 3 136 », « 30 Md$ », « 63 % »."""
    # l'espace insécable ordinaire : Roboto Serif n'a pas l'espace fine insécable (U+202F), qui s'afficherait collée
    s = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", s)
    return re.sub(r"(?<=\d) (?=Md\$|%|milliards?|millions?|points?)", "\u00a0", s)

INK = "#1d1d1f"
INK2 = "#55565b"
INK3 = "#66676c"   # gris des libellés secondaires, au moins 4,5:1 sur le papier et sur les bandes
RULE = "#d8d6cf"
PAPER = "#fbfaf6"
BLUE = "#2f5d8a"      # achats
BLUE_L = "#cfdceb"
ORANGE = "#d9822b"    # participations
ORANGE_L = "#f4dcc0"
ORANGE_TXT = "#a85a12"   # l'orange des participations, foncé pour un texte lisible
RED = "#b23a3a"       # dette, risque
RED_L = "#efd3d0"
GREEN = "#3c7a57"     # argent public
GREEN_L = "#d3e6da"
VIOLET = "#6b4c9a"

SANS = "Roboto, 'Helvetica Neue', Arial, sans-serif"
SERIF = "'Roboto Serif', Georgia, serif"

# Largeur moyenne d'un caractère en em, mesurée à la louche sur Roboto.
_W = {"sans": 0.53, "serif": 0.56, "sansb": 0.56, "serifb": 0.60}


def text_w(s, size, kind="sans"):
    """Largeur approchée d'une chaîne, pour placer les étiquettes."""
    narrow = sum(1 for c in s if c in "il.,:;'’ |()1fjrtI")
    wide = sum(1 for c in s if c in "mwMWOQ%@")
    base = len(s) - narrow - wide
    return size * _W[kind] * (base + 0.55 * narrow + 1.45 * wide)


class SVG:
    def __init__(self, w, h, title, desc):
        self.w, self.h = w, h
        self.parts = []
        self.title, self.desc = title, desc

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, stroke="none", sw=0, rx=0, opacity=1):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1, cap="butt"):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}"/>')

    def circle(self, cx, cy, r, fill, stroke="none", sw=0):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"/>')

    def path(self, d, fill="none", stroke=INK, sw=1, opacity=1, cap="butt", join="miter"):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'opacity="{opacity}" stroke-linecap="{cap}" stroke-linejoin="{join}"/>')

    def text(self, x, y, s, size=14, fill=INK, anchor="start", weight=400, family=SANS,
             italic=False, ls=0):
        st = ' font-style="italic"' if italic else ""
        lsp = f' letter-spacing="{ls}"' if ls else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{st}{lsp}>'
                 f'{escape(insecable(s))}</text>')

    def lines(self, x, y, rows, size=14, lh=1.3, **kw):
        for i, r in enumerate(rows):
            self.text(x, y + i * size * lh, r, size=size, **kw)

    def arrowhead(self, x, y, angle_deg, size, fill):
        import math
        a = math.radians(angle_deg)
        p1 = (x, y)
        p2 = (x - size * math.cos(a) + size * 0.55 * math.sin(a),
              y - size * math.sin(a) - size * 0.55 * math.cos(a))
        p3 = (x - size * math.cos(a) - size * 0.55 * math.sin(a),
              y - size * math.sin(a) + size * 0.55 * math.cos(a))
        self.add(f'<path d="M{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} '
                 f'L{p3[0]:.1f},{p3[1]:.1f} Z" fill="{fill}"/>')

    def header(self, kicker, title, sub=None, x=40, y=48):
        self.text(x, y, kicker.upper(), size=12.5, fill=RED, weight=700, ls=1.2)
        self.text(x, y + 34, title, size=27, weight=700, family=SERIF)
        if sub:
            self.text(x, y + 62, sub, size=15, fill=INK2, family=SANS)

    def footer(self, rows, x=40, size=11.5):
        y0 = self.h - 18 - (len(rows) - 1) * size * 1.35
        self.line(x, y0 - 22, self.w - x, y0 - 22, stroke=RULE, sw=1)
        self.lines(x, y0, rows, size=size, fill=INK2)

    def svg(self):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}"/>')
        return head + "\n".join(self.parts) + "</svg>\n"

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.svg())


# --- logos à poids visuel égal ---------------------------------------------------
# Les logos viennent du dépôt does-ai-money-go-round-in-circles (data/logos/, provenance dans SOURCES.csv).
# Tous ceux d'une même figure partagent une taille commune au sens de sprezzature_figures.logos : aire et densité
# d'encre égales, si bien qu'aucune marque ne pèse plus qu'une autre parce que son dessin est plus large ou plus noir.
import os as _os
from pathlib import Path as _Path

import os_helper as _osh

_LOGOS = _Path(_os.environ.get("CSAI_DEPOT", _Path.home() / "does-ai-money-go-round-in-circles")) / "data" / "logos"


def logo_source(cid):
    """Chemin du logo d'une entreprise du dépôt (SVG de préférence), ou None."""
    for ext in (".svg", ".png"):
        p = _LOGOS / f"{cid}{ext}"
        if _osh.file_exists(p):
            return p
    return None


def logos(s, items, anchor="end", background=PAPER):
    """Place des logos à poids égal. items : liste de (id du dépôt, nom, (x, y, largeur, hauteur)).

    La taille commune est la plus grande qui tienne dans chaque case ; un logo sans fichier est sauté."""
    from sprezzature_figures.logos import (
        common_size,
        fit_logo,
        load_logo,
        placement_svg,
    )
    pres = [(load_logo(logo_source(c), name=n), slot) for c, n, slot in items if logo_source(c)]
    if not pres:
        return
    taille = common_size([lg for lg, _ in pres], [slot for _, slot in pres], background=background)
    for lg, slot in pres:
        p = fit_logo(lg, slot, size=taille, anchor=anchor, background=background, title=f"Logo de {lg.name}")
        s.add(placement_svg(p))


# --- drapeaux à hauteur égale ------------------------------------------------------
# Un drapeau garde ses proportions officielles : tous ceux d'une figure partagent la même hauteur, sans règle de poids.
_DRAPEAUX = _LOGOS.parent / "flags"
PAYS = {"usa": "États-Unis", "canada": "Canada", "inde": "Inde", "ue": "Union européenne", "emirats": "Émirats arabes unis",
        "arabie": "Arabie saoudite", "chine": "Chine", "japon": "Japon", "coree": "Corée du Sud", "taiwan": "Taïwan",
        "royaume_uni": "Royaume-Uni", "france": "France", "allemagne": "Allemagne"}


def drapeaux(codes, x, y, hauteur, ecart=0.35, background=PAPER):
    """Fragments SVG d'une rangée de drapeaux de même hauteur, à partir de (x, y), et la largeur occupée."""
    from sprezzature_figures.logos import load_logo, place_flag, placement_svg
    out, cx = [], x
    for c in codes:
        p = place_flag(load_logo(_DRAPEAUX / f"{c}.svg", name=PAYS[c]), cx, y, hauteur, background=background,
                       title=f"Drapeau : {PAYS[c]}")
        out.append(placement_svg(p))
        cx += p.width + ecart * hauteur
    return "".join(out), cx - x - ecart * hauteur
