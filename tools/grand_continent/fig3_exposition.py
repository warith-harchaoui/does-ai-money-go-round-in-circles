"""Figure 3 : le plus regardé n'est pas le plus exposé."""
import math
import sys

from depot import DEPOT, ETUDE, EXPO, N, _csv, date_fr, fr
from svg import *

# id du dépôt, nom affiché, couche, mention ; montants et rapports lus dans results/measures.json (exposure_top)
CHOIX = [("lambda", "Lambda", "loueur", ""), ("tensorwave", "TensorWave", "loueur", "prix estimé"),
         ("nscale", "Nscale", "loueur", ""), ("fluidstack", "Fluidstack", "loueur", ""),
         ("coreweave", "CoreWeave", "loueur", ""), ("oracle", "Oracle", "loueur", ""),
         ("cerebras", "Cerebras", "materiel", ""), ("broadcom", "Broadcom", "materiel", ""),
         ("amd", "AMD", "materiel", ""), ("amazon", "Amazon", "geant", ""),
         ("microsoft", "Microsoft", "geant", ""), ("nvidia", "Nvidia", "materiel", "estimé"),
         ("google", "Google", "geant", "")]


def court(x):
    """Montant en milliards, une décimale sous dix, entier au-delà."""
    return fr(x, 1 if x < 10 else 0)


# nom, engagements (Md$), valeur (Md$), rapport, couche, plafond seul (aucune part ferme publiée), mention, id,
# rapport sur la part ferme seule (None quand il ne diffère pas du rapport central, ou qu'aucune part ferme n'est publiée)
def ferme(k):
    lo, mid = EXPO[k]["labs_over_value_low"], EXPO[k]["labs_over_value_mid"]
    return lo if lo and abs(lo - mid) > 1e-9 else None


ROWS = sorted([(nom, court(EXPO[k]["inflow_labs_mid"]), court(EXPO[k]["value_bn_usd"]), EXPO[k]["labs_over_value_mid"],
                couche, EXPO[k]["labs_over_value_low"] == 0, note, k, ferme(k)) for k, nom, couche, note in CHOIX],
              key=lambda r: -r[3])
COL = {"loueur": RED, "materiel": BLUE, "geant": INK2}
NAMES = {"loueur": "loueurs de calcul", "materiel": "fabricants de matériel",
         "geant": "géants du cloud"}

W = 1240
TOP = 214
RH = 40
H = TOP + RH * len(ROWS) + 214
s = SVG(W, H, "Le plus regardé est-il le plus exposé ?",
        "Pour chaque vendeur, les engagements d'achat reçus d'OpenAI et d'Anthropic divisés par la valeur de marché "
        "de ses fonds propres, sur une échelle logarithmique. Les loueurs de calcul dépassent souvent 1, quand Nvidia est à "
        f"{fr(EXPO['nvidia']['labs_over_value_mid'], 3)} et Google à {fr(EXPO['google']['labs_over_value_mid'], 3)}. "
        f"Un second marqueur donne le rapport sur la part ferme seule : CoreWeave passe de {fr(EXPO['coreweave']['labs_over_value_mid'], 2)} "
        f"à {fr(EXPO['coreweave']['labs_over_value_low'], 2)}.")
s.header("Figure 4", "Le plus regardé est-il le plus exposé ?",
         "Engagements d'achat reçus d'OpenAI et d'Anthropic, divisés par la valeur de marché des fonds propres du vendeur")

X0, X1 = 330, 900          # axe (recule pour la colonne de logos, s'arrête avant les deux colonnes de nombres)
XR, XV = X1 + 172, X1 + 292   # bord droit des colonnes : rapports, puis engagements / valeur
LO, HI = math.log10(0.02), math.log10(10)


def X(v):
    return X0 + (math.log10(v) - LO) / (HI - LO) * (X1 - X0)


# bandes
for i in range(len(ROWS)):
    if i % 2 == 0:
        s.rect(30, TOP + i * RH + RH / 2 - 6 - RH / 2 + 2, W - 60, RH, "#f3f1ea")

# graduations
for v, lab in [(0.02, "0,02"), (0.05, "0,05"), (0.1, "0,1"), (0.2, "0,2"), (0.5, "0,5"),
               (1, "1"), (2, "2"), (5, "5"), (10, "10")]:
    x = X(v)
    s.line(x, TOP - 14, x, TOP + RH * len(ROWS) - 6, stroke=RULE if v != 1 else INK, sw=1 if v != 1 else 1.6)
    s.text(x, TOP + RH * len(ROWS) + 14, lab, size=13, fill=INK2, anchor="middle")
s.lines((X0 + X1) / 2, TOP + RH * len(ROWS) + 38,
        ["engagements reçus ÷ valeur de marché des fonds propres",
         "(capitalisation, ou dernière valorisation si non cotée ; échelle logarithmique)"], size=13,
        fill=INK2, anchor="middle")
s.lines(X(1) - 8, TOP - 56, ["à 1, les engagements égalent la valeur", "de marché des fonds propres :",
                             "un repère, pas un seuil de solvabilité"], size=12.5, fill=INK, weight=700, anchor="end")

# en-têtes de colonnes
s.lines(XR, TOP - 38, ["rapport ;", "sur la part ferme seule"], size=12.5, fill=INK3, anchor="end")
s.lines(XV, TOP - 38, ["engagements", "/ valeur, Md$"], size=12.5, fill=INK3, anchor="end")

# logos à poids égal, dans une colonne à gauche des noms
logos(s, [(r[7], r[0], (36, TOP + i * RH + RH / 2 - 6 - 12, 68, 24)) for i, r in enumerate(ROWS)], anchor="center")

def rond(r):
    """Rapport arrondi : trois décimales sous 0,1, deux sous 2, une au-delà, sans zéro de queue."""
    return fr(r, 3 if r < 0.1 else 2 if r < 2 else 1).rstrip("0").rstrip(",")


for i, (name, p, v, r, layer, cap, note, _k, lo) in enumerate(ROWS):
    y = TOP + i * RH + RH / 2 - 6
    c = COL[layer]
    s.text(X0 - 22, y + 5, name, size=15, weight=700, fill=c, anchor="end")
    if note:
        xn = X0 - 22 - text_w(name, 15, "sansb") - 8
        s.text(xn, y + 5, note, size=12, fill=INK3, anchor="end", italic=True)
    if lo is None:
        s.line(X(0.02), y, X(r), y, stroke=c, sw=2)
    else:
        # la tige s'arrête à la part ferme seule ; un trait fin la relie à l'engagement total
        s.line(X(0.02), y, X(lo), y, stroke=c, sw=2)
        s.line(X(lo), y, X(r), y, stroke=c, sw=1)
        s.circle(X(lo), y, 5, PAPER, stroke=c, sw=2)
    if cap:
        s.circle(X(r), y, 8, PAPER, stroke=c, sw=2.6)
    else:
        s.circle(X(r), y, 8, c)
    rr = "× " + rond(r) + (f" ; ferme : {rond(lo)}" if lo is not None else "")
    s.text(XR, y + 5, rr, size=14.5, weight=700, fill=c, anchor="end")
    s.text(XV, y + 5, f"{p} / {v}", size=14, fill=INK, anchor="end")

# légende
ly = TOP + RH * len(ROWS) + 76
lx = 40
for key in ["loueur", "materiel", "geant"]:
    s.circle(lx + 8, ly - 5, 7, COL[key])
    s.text(lx + 22, ly, NAMES[key], size=13.5, fill=INK)
    lx += text_w(NAMES[key], 13.5) + 60
ly += 26
lx = 40
s.circle(lx + 8, ly - 5, 7, PAPER, stroke=INK, sw=2.4)
s.text(lx + 22, ly, "cercle vide : plafond (« jusqu'à »), aucune part ferme publiée", size=13.5, fill=INK)
lx += text_w("cercle vide : plafond (« jusqu'à »), aucune part ferme publiée", 13.5) + 60
s.line(lx, ly - 5, lx + 36, ly - 5, stroke=INK, sw=1)
s.circle(lx + 4, ly - 5, 4.5, PAPER, stroke=INK, sw=2)
s.circle(lx + 36, ly - 5, 6, INK)
s.text(lx + 50, ly, "trait fin : de la part ferme seule à l'engagement total", size=13.5, fill=INK)

# Les capitalisations ont leur propre date (value_date de nodes.csv), plus ancienne que la date d'étude.
_COTE = max(r["value_date"] for r in _csv(DEPOT / "data" / "nodes.csv")
            if r["id"] in {k for k, _, _, _ in CHOIX} and r["value_measure"] == "market cap")
s.footer([f"Valeur de marché des fonds propres : capitalisation boursière au {date_fr(_COTE)}, ou dernière valorisation publiée pour une entreprise non cotée.",
          f"Engagements en cours au {ETUDE}. Amazon, Microsoft et Google rangés au calcul.",
          f"Source : relevé des auteurs ({fr(N['flux'], 0)} flux), publié avec son code sur GitHub (does-ai-money-go-round-in-circles)."])
s.save(sys.argv[1])
