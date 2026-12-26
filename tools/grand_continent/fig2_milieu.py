"""Figure 2 : le milieu sans filet recensé.

Les trois couches de la chaîne, les achats et les participations entre elles, l'argent public aux deux
extrémités, puis les prêteurs en bas : la dette liée à l'IA de chaque couche est la somme des dettes centrales
(debt_mid de results/debt.json) de ses emprunteurs, rangés par la colonne layer de data/nodes.csv.
"""
import csv
import sys

from depot import DEPOT, D, N, fr
from svg import *

NC = N["couches"]

# --- dette par couche, lecture centrale ----------------------------------------
with open(DEPOT / "data" / "nodes.csv", encoding="utf-8", newline="") as f:
    COUCHE_DE = {r["id"]: r["layer"] for r in csv.DictReader(f)}
DETTE = {}
for bid, b in D["by_borrower"].items():
    DETTE[COUCHE_DE.get(bid, "autres")] = DETTE.get(COUCHE_DE.get(bid, "autres"), 0.0) + b["debt_mid"]
DETTE_FIG = DETTE.get("hardware", 0.0) + DETTE.get("compute", 0.0) + DETTE.get("models", 0.0)
DETTE_USAGES = DETTE.get("uses", 0.0)
DETTE_AUTRES = DETTE.get("autres", 0.0)
assert abs(sum(DETTE.values()) - N["dette"]) < 0.5, (sum(DETTE.values()), N["dette"])

LOUEURS = ["Oracle", "CoreWeave", "Nscale", "Fluidstack", "Volta", "Lambda", "TensorWave"]

W, H = 1240, 960
s = SVG(W, H, "Le milieu sans filet recensé",
        "La chaîne de l'IA en trois couches : matériel à gauche, calcul au milieu, modèles à droite. "
        "Les achats vont des modèles vers le matériel ; les participations, minces, vont en sens inverse. "
        "L'argent public entre par les deux bouts de la chaîne : subventions aux usines de puces, "
        "fonds souverains au capital des laboratoires. Dans la couche du calcul, un sous-cadre isole sept loueurs "
        "qui attendent d'être payés par les deux laboratoires (Oracle, CoreWeave, Nscale, Fluidstack, Volta, Lambda, "
        "TensorWave). Le reste de la couche réunit les géants du cloud et les autres hébergeurs. Chez ces sept "
        "loueurs, le relevé ne recense aucun soutien public direct. En bas, les prêteurs (marché obligataire, "
        "banques, crédit privé) envoient vers chaque couche une flèche rouge proportionnelle à sa dette liée à "
        f"l'IA : {fr(DETTE['compute'], 0)} Md$ pour le calcul, {fr(DETTE['models'], 0)} Md$ pour les modèles, "
        f"{fr(DETTE['hardware'], 0)} Md$ pour le matériel, sur {fr(N['dette'], 0)} Md$ en lecture centrale.")
s.header("Figure 2", "Le milieu sans filet recensé",
         "Les États financent les deux extrémités ; le milieu, qui attend d'être payé, emprunte")

K = 0.046  # pixels par milliard de dollars
BOX_Y, BOX_H, BOX_W = 372, 236, 250
CX = {"mat": 175, "cal": 620, "mod": 1065}
BW = {"mat": BOX_W, "cal": 330, "mod": BOX_W}
BOT = BOX_Y + BOX_H
Y_ACHATS = BOX_Y + 112


def box(key, name, sub, n, border=INK, fill=PAPER, sw=1.6, sub_y=92):
    x = CX[key] - BW[key] / 2
    s.rect(x, BOX_Y, BW[key], BOX_H, fill, stroke=border, sw=sw, rx=12)
    s.text(CX[key], BOX_Y + 40, name, size=22, weight=700, anchor="middle", family=SERIF)
    s.lines(CX[key], BOX_Y + sub_y, sub, size=13.5, fill=INK2, anchor="middle")
    s.text(CX[key], BOT - 18, n, size=12.5, fill=INK2, anchor="middle")


def harrow(x0, x1, y, amount, color, label, sub=None, above=True):
    sw = amount * K
    head = max(sw * 0.9, 12)
    d = -1 if x1 < x0 else 1
    s.rect(min(x0, x1 - d * head), y - sw / 2, abs(x1 - d * head - x0), sw, color)
    s.add(f'<path d="M{x1:.1f},{y:.1f} L{x1 - d * head * 1.3:.1f},{y - sw / 2 - head * 0.45:.1f} '
          f'L{x1 - d * head * 1.3:.1f},{y + sw / 2 + head * 0.45:.1f} Z" fill="{color}"/>')
    mx = (x0 + x1) / 2
    ly = y - sw / 2 - head * 0.45 - 12 if above else y + sw / 2 + head * 0.45 + 24
    s.text(mx, ly, label, size=15, weight=700, fill=color, anchor="middle")
    if sub:
        sy = ly + (17 if not above else -18)
        s.text(mx, sy, sub, size=12.5, fill=INK2, anchor="middle")


# --- les trois couches -----------------------------------------------------------
box("mat", "Matériel", ["puces, mémoire,", "machines de gravure"], f"{NC['hardware']} entreprises")
box("cal", "Calcul", ["géants du cloud et autres hébergeurs"], f"{NC['compute']} entreprises",
    border=RED, fill=RED_L, sw=2.6, sub_y=66)
box("mod", "Modèles", ["laboratoires d'IA", "(OpenAI, Anthropic…)"], f"{NC['models']} entreprises")

# sous-cadre : les sept loueurs qui attendent les deux laboratoires
SX, SY, SW_, SH = CX["cal"] - BW["cal"] / 2 + 18, BOX_Y + 82, BW["cal"] - 36, 102
s.rect(SX, SY, SW_, SH, PAPER, stroke=RED, sw=1.4, rx=8)
s.lines(CX["cal"], SY + 22, ["dont sept loueurs attendant", "les deux laboratoires :"], size=13, weight=700, fill=RED,
        anchor="middle", lh=1.25)
s.lines(CX["cal"], SY + 62, [", ".join(LOUEURS[:4]) + ",", ", ".join(LOUEURS[4:])], size=13, fill=INK,
        anchor="middle", lh=1.3)

# achats : de droite à gauche
right_of_cal = CX["cal"] + BW["cal"] / 2
left_of_mod = CX["mod"] - BW["mod"] / 2
harrow(left_of_mod, right_of_cal + 2, Y_ACHATS, N["labos_calcul"], BLUE, f"{fr(N['labos_calcul'], 0)} Md$",
       "achats de calcul", above=False)
harrow(CX["cal"] - BW["cal"] / 2, CX["mat"] + BW["mat"] / 2 + 2, Y_ACHATS, N["calcul_materiel"], BLUE,
       f"{fr(N['calcul_materiel'], 0)} Md$", "achats de matériel")

# --- prêteurs : en bas, flèches rouges vers chaque couche --------------------------
PY, PH = BOT + 96, 56
PX0, PX1 = 140, 1100
s.rect(PX0, PY, PX1 - PX0, PH, PAPER, stroke=RED, sw=1.6, rx=10)
s.text(CX["cal"], PY + 24, "Prêteurs : marché obligataire, banques, crédit privé", size=18, weight=700,
       fill=RED, anchor="middle", family=SERIF)
s.text(CX["cal"], PY + 44, f"{fr(N['dette'], 0)} Md$ de dette liée à l'IA, lecture centrale", size=13.5,
       fill=INK2, anchor="middle")


def varrow(x, amount, label, side):
    """Flèche rouge montante, du cadre des prêteurs au bas d'une couche, large comme sa dette."""
    sw = max(amount * K, 2.4)
    head = max(sw * 0.9, 12)
    s.rect(x - sw / 2, BOT + head + 1, sw, PY - BOT - head - 1, RED)
    s.add(f'<path d="M{x:.1f},{BOT + 1:.1f} L{x - sw / 2 - head * 0.45:.1f},{BOT + head * 1.3:.1f} '
          f'L{x + sw / 2 + head * 0.45:.1f},{BOT + head * 1.3:.1f} Z" fill="{RED}"/>')
    lx = x + sw / 2 + head * 0.45 + 8 if side > 0 else x - sw / 2 - head * 0.45 - 8
    s.text(lx, (BOT + PY) / 2 + 5, label, size=13.5, weight=700, fill=RED, anchor="start" if side > 0 else "end")


varrow(CX["mat"], DETTE["hardware"], f"{fr(DETTE['hardware'], 0)} Md$ de dette", 1)
varrow(CX["cal"], DETTE["compute"], f"{fr(DETTE['compute'], 0)} Md$ de dette", 1)
varrow(CX["mod"], DETTE["models"], f"{fr(DETTE['models'], 0)} Md$ de dette", -1)

# achats des modèles vers le matériel : arc sous les boîtes et sous les prêteurs
sw = N["labos_materiel"] * K
y_low = PY + PH + 52
x_a, x_b = CX["mod"] + 85, CX["mat"] - 85
s.path(f"M{x_a},{BOT + 2} L{x_a},{y_low - 30} Q{x_a},{y_low} {x_a - 30},{y_low} "
       f"L{x_b + 30},{y_low} Q{x_b},{y_low} {x_b},{y_low - 30} L{x_b},{BOT + 30}",
       stroke=BLUE, sw=sw, opacity=0.9)
s.add(f'<path d="M{x_b},{BOT + 2} L{x_b - sw * 0.95},{BOT + 34} '
      f'L{x_b + sw * 0.95},{BOT + 34} Z" fill="{BLUE}"/>')
s.text(CX["cal"], y_low + sw / 2 + 22, f"{fr(N['labos_materiel'], 0)} Md$ d'achats de matériel par les laboratoires",
       size=15, weight=700, fill=BLUE, anchor="middle")


# participations : de gauche à droite, au-dessus
def over(x0, x1, top, amount, label, lx, ly):
    w = max(amount * K, 2.2)
    s.path(f"M{x0},{BOX_Y} C{x0},{top} {x1},{top} {x1},{BOX_Y - 12}", stroke=ORANGE, sw=w)
    s.add(f'<path d="M{x1},{BOX_Y - 1} L{x1 - 7},{BOX_Y - 15} L{x1 + 7},{BOX_Y - 15} Z" '
          f'fill="{ORANGE}"/>')
    s.text(lx, ly, label, size=13.5, weight=700, fill=ORANGE_TXT, anchor="middle")


over(CX["cal"] + 60, CX["mod"] - 70, 296, N["participations_calcul_labos"],
     f"{fr(N['participations_calcul_labos'], 0)} Md$ de participations", 842, 356)
over(CX["mat"] + 70, CX["mod"] - 100, 232, N["participations_materiel_labos"],
     f"{fr(N['participations_materiel_labos'], 0)} Md$ de participations", 440, 326)

# --- argent public ---------------------------------------------------------------
TOP = 150


def public(x, label_rows, lx, anchor="middle"):
    s.line(x, TOP + 58, x, BOX_Y - 16, stroke=GREEN, sw=5)
    s.add(f'<path d="M{x},{BOX_Y - 2} L{x - 10},{BOX_Y - 20} L{x + 10},{BOX_Y - 20} Z" '
          f'fill="{GREEN}"/>')
    s.lines(lx, TOP + 4, label_rows, size=13.5, fill=GREEN, anchor=anchor, weight=700)


public(CX["mat"] - 60, ["Subventions publiques :", f"{fr(N['subventions_materiel_bn'])} Md$ à des usines de puces",
                        f"({N['subventions_materiel_n']} des {N['subventions_n']} subventions en cours)"],
       CX["mat"] - 105, anchor="start")
public(CX["mod"] + 70, ["Fonds souverains au capital", f"des laboratoires : {N['participations_publiques_labos_n']} flux,",
                        f"{fr(N['participations_publiques_labos_bn'])} Md$ chiffrés"],
       CX["mod"] + 115, anchor="end")
# ce que la base observe au milieu
s.circle(CX["cal"], TOP + 40, 22, PAPER, stroke=GREEN, sw=2.5)
s.line(CX["cal"] - 15, TOP + 55, CX["cal"] + 15, TOP + 25, stroke=GREEN, sw=2.5)
s.lines(CX["cal"], TOP + 84, ["aucun soutien public direct recensé", "(subvention, participation) chez les sept loueurs"],
        size=13.5, fill=GREEN, anchor="middle", weight=700)

pied_dette = ("Dette : somme des dettes centrales des emprunteurs du relevé, chaque emprunteur rangé dans sa couche. "
              f"Les {fr(DETTE_USAGES, 0)} Md$ des emprunteurs de la couche des usages (Meta, Apple…) restent hors figure")
if DETTE_AUTRES:
    pied_dette += f", comme les {fr(DETTE_AUTRES, 0)} Md$ d'emprunteurs sans couche"
pied_dette += "."
s.footer(["Montants en cours au 22 décembre 2026, valeur centrale, flux annuel compté une année. Largeur des flèches proportionnelle au montant.",
          "Seuls les achats entre couches apparaissent. Ceux qu'une couche fait en son sein restent hors figure. Participations comptées toutes, qu'un achat leur réponde ou non.",
          pied_dette,
          "Source : relevé des auteurs, publié avec son code sur GitHub (does-ai-money-go-round-in-circles)."])
s.save(sys.argv[1])
