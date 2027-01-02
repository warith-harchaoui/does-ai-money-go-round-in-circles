"""Carte hors texte : qui s'engage envers qui dans l'IA, à l'échelle du monde.

Depuis le 14 décembre 2026, la carte ne figure plus dans le corps de l'étude (critique de Warith : elle explore plus
qu'elle ne démontre) ; elle accompagne l'étude en grand format séparé.

Le même jour, deuxième critique de Warith : les disques de la planche du livre montraient les valorisations, si bien
que les plus grandes capitalisations attiraient l'œil au détriment des deux laboratoires et des intermédiaires
fragiles. La planche encadrée ici est désormais celle de scripts/carte_engagements.py, qui reprend le générateur
du livre sans rien écrire dans le livre : aire = engagements d'achat en cours, signés ou reçus ; remplissage =
engagements reçus des deux laboratoires ÷ valeur de marché des fonds propres. Elle est passée en Roboto et encadrée
comme les autres figures de l'étude. Tous les nombres viennent du dépôt (scripts/depot.py, carte_engagements.py).

Usage : python3 scripts/carte_engagements.py && python3 scripts/fig6_monde.py figures/fig6-monde.svg
(le script écrit aussi le PNG et le PDF à côté du SVG).
"""
import sys

sys.dont_write_bytecode = True   # aucun __pycache__ écrit sous ~/ai_dangers en important sync_figures

import os
import re
import sys
from pathlib import Path

from depot import ETUDE, N, fr, pct
from pins import source
from svg import *

# le livre au commit figé de pins.py ; LIVRE désigne un autre arbre, pour développer
LIVRE = Path(os.environ["LIVRE"]) if os.environ.get("LIVRE") else source("ai_dangers")
PLANCHE = Path(sys.argv[1]).with_name("carte-engagements-planche.svg")
sys.path.insert(0, str(LIVRE / "web"))
from sync_figures import vers_roboto

brut = vers_roboto(PLANCHE.read_text(encoding="utf-8"))
m = re.search(r'<svg\b[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"[^>]*>', brut)
pw, ph = float(m.group(1)), float(m.group(2))
corps = brut[m.end():brut.rindex("</svg>")]
corps = re.sub(r"<title\b[^>]*>.*?</title>|<desc\b[^>]*>.*?</desc>", "", corps, flags=re.DOTALL)
# le « ≈ » de la légende est dessiné par deux vagues placées pour les largeurs du livre : en Roboto,
# le texte se décale et les vagues tombent à côté ; le vrai caractère les remplace
corps, n = re.subn(r'\(<tspan fill-opacity="0">~</tspan>\)(, pâle</text>)'
                   r'<path d="[^"]*" fill="none"[^>]*/><path d="[^"]*" fill="none"[^>]*/>', r"(≈)\1", corps)
# depuis le code visuel commun du chapitre financier (livre, commit bd4708447), la légende n'a plus ces vagues
assert n in (0, 1), n
# les montants de la légende, composés à chasse fixe dans le livre, passent dans la police des figures
corps = re.sub(r'font-family="[^"]*(?:Mono|monospace)[^"]*"', 'font-family="Roboto, Helvetica, sans-serif"', corps)
# un drapeau après le nom de chaque zone, tous à la même hauteur (unités de la planche)
ZONES = {"USA": ["usa"], "Canada": ["canada"], "Inde": ["inde"], "Europe": ["ue"], "Golfe": ["emirats", "arabie"],
         "Chine": ["chine"], "Japon": ["japon"], "Corée du Sud": ["coree"], "Taïwan": ["taiwan"]}


def _zone(m):
    x, y, taille, nom = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
    if nom not in ZONES:
        return m.group(0)
    frag, _ = drapeaux(ZONES[nom], x + text_w(nom, taille, "sansb") + 3.5, y - 6.6, 6.8, background="#ffffff")
    return m.group(0) + frag


corps, n_zones = re.subn(r'<text font-family="[^"]*" x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*font-weight="bold"'
                         r'[^>]*>([^<]+)</text>', _zone, corps)
assert n_zones >= 9, n_zones  # chaque zone a reçu ses drapeaux
# un halo blanc sous chaque texte de la planche : un nom qui croise une flèche reste lisible
# (un nom écrit dans un disque rouge garde son halo rouge, posé par carte_engagements.py)
corps = re.sub(r"<text (?![^>]*paint-order)", '<text paint-order="stroke" stroke="#ffffff" stroke-width="1.6" '
               'stroke-linejoin="round" ', corps)
# les identifiants internes de la planche ne doivent pas croiser ceux de la page qui l'accueille
corps = corps.replace('id="t"', 'id="mt"').replace('id="d"', 'id="md"')
n_fleches = int(re.search(r"(\d+) flèches bleues", PLANCHE.read_text(encoding="utf-8")).group(1))
n_acteurs = int(re.search(r"Graphe orienté de (\d+) entreprises", PLANCHE.read_text(encoding="utf-8")).group(1))

# les entreprises du relevé que la planche ne dessine pas, lues dans le dépôt par identifiant exact
import csv
import io
import json

from depot import DEPOT, FLUX

_SUR_PLANCHE = set(json.loads(PLANCHE.with_name("carte-engagements-ids.json").read_text(encoding="utf-8")))
_RELIEES = {r["source"] for r in FLUX.values()} | {r["target"] for r in FLUX.values()}
ABSENTS = sorted(r["label"] for r in csv.DictReader(io.StringIO((DEPOT / "data" / "nodes.csv").read_text(encoding="utf-8")))
                 if r["id"] in _RELIEES and r["id"] not in _SUR_PLANCHE)
assert len(ABSENTS) == N["entreprises"] - len(_SUR_PLANCHE), (len(ABSENTS), N["entreprises"], len(_SUR_PLANCHE))

# les deux mesures de la planche, recalculées depuis le dépôt pour la description et le pied
from carte_engagements import NOEUDS, TXT, classe, dependance, engagements

_ENG, _DEP = engagements(), dependance()
_SUR_PAGE = sorted(_SUR_PLANCHE)
_GROS = sorted(_SUR_PAGE, key=lambda i: -_ENG[i])[:5]
_ROUGES = sorted((i for i in _SUR_PAGE if classe(i, _DEP) == "rouge"), key=lambda i: -_DEP[i])
_ROSES = sorted((i for i in _SUR_PAGE if classe(i, _DEP) == "rose"), key=lambda i: -_DEP[i])
_nom = lambda i: NOEUDS[i]["label"]


def _liste(noms):
    """« A », « A et B », « A, B et C »."""
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


W = 1240
X0, Y0 = 40, 128
LW = W - 2 * X0
LH = LW * ph / pw
deux = pct(N["deux_labos_part_achats"], 0)

s = SVG(W, int(Y0 + LH + 118), "Qui s'engage envers qui dans l'IA, à l'échelle du monde",
        f"Carte des {n_fleches} achats au montant publié ou estimé entre {n_acteurs} entreprises de l'IA, "
        "rangées en neuf zones du monde. L'aire de chaque disque suit les engagements d'achat en cours dont "
        "l'entreprise est partie, qu'elle les signe ou les reçoive. Les plus gros disques sont "
        + _liste([f"{_nom(i)} ({fr(_ENG[i], 0)}" + (" milliards de dollars)" if k == 0 else ")")
                  for k, i in enumerate(_GROS)]) + ". "
        "Le remplissage mesure la dépendance aux deux laboratoires : les engagements reçus d'OpenAI et "
        "d'Anthropic divisés par la valeur de marché des fonds propres de l'entreprise. Sont en rouge, avec un "
        f"rapport de {TXT['rouge']}, "
        + _liste([f"{_nom(i)} ({fr(_DEP[i], 1)})" for i in _ROUGES]) + "."
        + (f" En rouge clair, de {TXT['rose'][3:]}, " + _liste([f"{_nom(i)} ({fr(_DEP[i], 2)})" for i in _ROSES]) + "."
           if _ROSES else "")
        + f" OpenAI et Anthropic, en bleu clair, écrivent à eux deux {deux} % des achats en cours.")
s.header("Figure 3", "Qui s'engage envers qui dans l'IA, à l'échelle du monde ?",
         f"Deux laboratoires, OpenAI et Anthropic, écrivent {deux} % des {fr(N['achats'], 0)} milliards "
         "de dollars d'achats en cours")
# un groupe transformé plutôt qu'un <svg> imbriqué : les contrôles lisent alors la vraie taille et la vraie place des textes
s.add(f'<g transform="translate({X0} {Y0}) scale({LW / pw:.6f})">{corps}</g>')
_LETTRES = {1: "Une", 2: "Deux", 3: "Trois", 4: "Quatre", 5: "Cinq", 6: "Six", 7: "Sept", 8: "Huit", 9: "Neuf",
            10: "Dix", 11: "Onze", 12: "Douze", 13: "Treize"}
_absents = (f"{_LETTRES.get(len(ABSENTS), len(ABSENTS))} entreprises du relevé ne tiennent pas sur la page "
            f"({', '.join(ABSENTS)}) ; le relevé public les donne toutes." if 0 < len(ABSENTS) <= 13
            else f"La carte dessine {n_acteurs} des {fr(N['entreprises'], 0)} entreprises du relevé ; "
            f"le relevé public donne les {fr(len(ABSENTS), 0)} autres." if ABSENTS
            else f"Les {fr(N['entreprises'], 0)} entreprises du relevé figurent toutes sur la carte.")
s.footer(["Aire d'un disque : les engagements d'achat en cours dont l'entreprise est partie, qu'elle les signe ou les reçoive.",
          (f"Remplissage : les engagements reçus d'OpenAI et d'Anthropic divisés par la valeur de marché des fonds propres, "
          f"en rouge à {TXT['rouge']}, en rouge clair {TXT['rose']} ; OpenAI et Anthropic, qui signent, sont en bleu clair."),
          (f"Les {n_fleches} flèches vont de l'acheteur au vendeur, bleues pour un achat en cours au montant publié ou estimé, "
          "grises pour un achat passé ou seulement évoqué. Les investissements ne figurent pas sur cette carte."),
          _absents,
          (f"Source : relevé des auteurs au {ETUDE}, publié sur GitHub (does-ai-money-go-round-in-circles) ; "
          "placement par zones, faisceaux entre zones.")])
s.save(sys.argv[1])

import os_helper as osh

_svg = Path(sys.argv[1])
osh.system(["rsvg-convert", "-z", "1.5", "-o", str(_svg.with_suffix(".png")), str(_svg)])
osh.system(["rsvg-convert", "-f", "pdf", "-o", str(_svg.with_suffix(".pdf")), str(_svg)])
