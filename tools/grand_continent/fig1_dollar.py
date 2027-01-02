"""Figure 1 : le dollar compté deux fois existe, mais il pèse peu."""
import math
import sys

from depot import ETUDE, N, flux, fr, mois_flux, pct
from svg import *

NV_OA, OA_OR, OR_NV = flux("C017"), flux("C183"), flux("C130")  # triangle : investissement, promesse, commandes
PART = N["aller_retour"]          # participations des vendeurs chez leurs clients, sur les achats en cours
AN = N["aller_retour_an"]         # la même part, chaque promesse ramenée à une année de paiements (cinq ans par défaut)
AN3, AN8 = N["aller_retour_an_3"], N["aller_retour_an_8"]
LO, HI = N["aller_retour_bornes"]

W, H = 1240, 800
s = SVG(W, H, "Un triangle visible, une part faible dans le réseau recensé",
        f"À gauche, trois flux entre Nvidia, OpenAI et Oracle, avec leurs montants et leurs dates. Les commandes d'Oracle à Nvidia sont rapportées en {mois_flux('C130')}, "
        f"la promesse d'OpenAI à Oracle est annoncée en {mois_flux('C183')}. L'investissement de Nvidia chez OpenAI entre dans un tour de table clos le 31 mars 2026. "
        "Aucune source ne suit un même dollar d'un flux à l'autre. À droite, un carré compare les engagements "
        f"d'achat en cours entre {fr(N['entreprises'], 0)} entreprises de l'IA ({fr(N['achats'], 0)} milliards de dollars) aux participations "
        f"des vendeurs chez leurs clients ayant un achat en face ({fr(N['aller_retour_bn'], 0)} milliards), soit {pct(PART)} % au plus. "
        f"Un panneau distinct donne la convention annuelle : {pct(AN, 0)} % quand chaque achat est ramené à une seule année de paiements.")
s.header("Figure 1", "Un triangle visible, une part faible dans le réseau recensé",
         "Trois flux entre trois entreprises, puis la part des allers-retours dans les engagements d'achat recensés, sous nos conventions")

# --- panneau gauche : le triangle ------------------------------------------------
NV = (390, 236)
OA = (615, 520)
OR = (165, 520)
SCALE = 40 / 300  # pixels par milliard


LOGO_W = 68   # case du logo, à gauche du nom, dans le cadre


def node(p, name, role, fill):
    x, y = p
    w = max(text_w(name, 21, "sansb"), text_w(role, 13.5)) + 36 + LOGO_W + 12
    s.rect(x - w / 2, y - 41, w, 82, PAPER, stroke=INK, sw=1.6, rx=10)
    cx = x + (LOGO_W + 12) / 2
    s.text(cx, y - 4, name, size=21, weight=700, anchor="middle")
    s.text(cx, y + 19, role, size=13.5, fill=INK2, anchor="middle")
    return (x - w / 2 + 14, y - 28, LOGO_W, 56)


def flow(p0, ctrl, p1, amount, color, trim0=48, trim1=60):
    """Courbe quadratique de p0 à p1, épaisseur proportionnelle au montant."""
    sw = max(amount * SCALE, 3)
    # raccourcir aux extrémités le long de la courbe (approximation sur les tangentes)
    def unit(a, b):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    u0 = unit(p0, ctrl)
    u1 = unit(ctrl, p1)
    a = (p0[0] + u0[0] * trim0, p0[1] + u0[1] * trim0)
    head = max(sw * 1.25, 16)
    b = (p1[0] - u1[0] * (trim1 + head * 0.9), p1[1] - u1[1] * (trim1 + head * 0.9))
    tip = (p1[0] - u1[0] * trim1, p1[1] - u1[1] * trim1)
    s.path(f"M{a[0]:.1f},{a[1]:.1f} Q{ctrl[0]:.1f},{ctrl[1]:.1f} {b[0]:.1f},{b[1]:.1f}",
           stroke=color, sw=sw)
    # pointe : triangle plus large que le trait
    hw = max(sw * 0.95, 11)
    px, py = -u1[1], u1[0]
    s.add(f'<path d="M{tip[0]:.1f},{tip[1]:.1f} '
          f'L{b[0] + px * hw:.1f},{b[1] + py * hw:.1f} '
          f'L{b[0] - px * hw:.1f},{b[1] - py * hw:.1f} Z" fill="{color}"/>')


# OpenAI -> Oracle (promesse) : le gros trait en bas
flow(OA, (390, 650), OR, OA_OR, BLUE, trim0=70, trim1=78)
# Oracle -> Nvidia (puces) : la flèche arrive de biais sous le cadre de Nvidia, trim1 arrête sa pointe au bord bas du cadre
flow(OR, (175, 330), NV, OR_NV, BLUE, trim0=40, trim1=104)
# Nvidia -> OpenAI (investissement)
flow(NV, (560, 300), OA, NV_OA, ORANGE, trim0=62, trim1=42)

# les trois logos du triangle, à poids égal
logos(s, [("nvidia", "Nvidia", node(NV, "Nvidia", "fabricant de puces", PAPER)),
          ("openai", "OpenAI", node(OA, "OpenAI", "laboratoire", PAPER)),
          ("oracle", "Oracle", node(OR, "Oracle", "loueur de calcul", PAPER))], anchor="center")

# étiquettes des flux
s.lines(600, 250, ["Investissement de", "Nvidia chez OpenAI :", f"{fr(NV_OA, 0)} Md$"], size=14.5, fill=ORANGE_TXT, weight=700)
s.lines(600, 312, ["tour de table clos", "le 31 mars 2026 ;", "jusqu'à 100 Md$", "annoncés en 2025"], size=13, fill=INK2)
s.lines(52, 330, ["Commandes de puces", "d'Oracle à Nvidia :", f"≈ {fr(OR_NV, 0)} Md$"],
        size=14.5, fill=BLUE, weight=700)
s.lines(52, 392, ["rapportées", f"en {mois_flux('C130')}"], size=13, fill=INK2)
s.lines(390, 690, [f"Promesse d'OpenAI à Oracle : plus de {fr(OA_OR, 0)} Md$ sur cinq ans"],
        size=14.5, fill=BLUE, weight=700, anchor="middle")
s.text(390, 710, f"annoncée en {mois_flux('C183')} : location de puissance de calcul (Stargate)", size=13, fill=INK2,
       anchor="middle")

# lecture au centre
s.lines(390, 410, ["Trois flux entre",
                   "les mêmes sociétés,",
                   "sans dollar traçable",
                   "de l'un à l'autre."], size=14, fill=INK, anchor="middle",
        family=SERIF, italic=True)

# --- séparateur ---------------------------------------------------------------
s.line(768, 150, 768, 740, stroke=RULE, sw=1)

# --- panneau droit, résultat principal : un carré, une part -----------------------
X0, Y0 = 800, 190
PW = 400                       # largeur des deux cadres de droite
s.text(X0, 168, f"Sur tout le réseau : {fr(N['entreprises'], 0)} entreprises, {fr(N['flux_en_cours'], 0)} flux en cours",
       size=15, weight=700)
MH = 296                       # hauteur du cadre principal
s.rect(X0, Y0, PW, MH, PAPER, stroke=INK, sw=1.2, rx=6)
s.text(X0 + 14, Y0 + 22, "RÉSULTAT PRINCIPAL", size=11, fill=INK3, weight=700, ls=1)

side = 190
SX, SY = X0 + 14, Y0 + 36
s.rect(SX, SY, side, side, BLUE_L, stroke=BLUE, sw=1.5)
s.text(SX + 10, SY + 28, f"{fr(N['achats'], 0)} Md$", size=21, weight=700, fill=BLUE, family=SERIF)
s.lines(SX + 10, SY + 46, ["d'engagements d'achat", "en cours"], size=12, fill=BLUE)
# le carré orange : les participations, à l'aire proportionnelle
c = side * math.sqrt(PART)
s.rect(SX, SY + side - c, c, c, ORANGE, stroke="none")
# l'étiquette commence au-dessus du carré orange, sur le bleu pâle, pour finir avant le bord bas du cadre bleu
s.text(SX + c + 8, SY + side - c - 4, f"{fr(N['aller_retour_bn'], 0)} Md$", size=13, weight=700, fill=INK)
s.lines(SX + c + 8, SY + side - c + 10, ["de participations", "des vendeurs chez", "leurs clients"], size=11.5, lh=1.1, fill=INK)

# la part, en grand, à droite du carré
TX = SX + side + 18
s.text(TX, SY + 44, f"{pct(PART)} %", size=40, weight=700, family=SERIF, fill=INK)
s.lines(TX, SY + 66, ["au plus, dans", "le réseau recensé"], size=13, fill=INK, weight=700)
s.lines(TX, SY + 112, [f"de {pct(LO)} à {pct(HI)} % selon", "quatre jeux d'hypothèses", "sur les montants non publiés,",
                       f"{fr(N['tirages'], 0)} tirages chacun"], size=12, fill=INK2)

# la définition du rapport, sous le carré
s.lines(X0 + 14, SY + side + 24,
        [f"{fr(N['aller_retour_bn'], 0)} Md$ de participations des vendeurs chez leurs clients ayant",
         f"un achat en face, rapportés aux {fr(N['achats'], 0)} Md$ d'engagements",
         "d'achat en cours. L'aire des carrés suit les montants."], size=12.5, fill=INK)

# --- panneau droit, convention annuelle : un cadre à part, un autre dénominateur -------
Y1 = Y0 + MH + 24
AH = 150
s.rect(X0, Y1, PW, AH, PAPER, stroke=INK3, sw=1, rx=6)
s.text(X0 + 14, Y1 + 22, "CONVENTION ANNUELLE, UN AUTRE DÉNOMINATEUR", size=11, fill=INK3, weight=700, ls=1)
s.text(X0 + 14, Y1 + 64, f"{pct(AN, 0)} %", size=30, weight=700, family=SERIF, fill=INK)
s.lines(X0 + 14 + text_w(f"{pct(AN, 0)} %", 30, "serifb") + 12, Y1 + 50,
        ["dénominateur : achats ramenés", "à une seule année de paiements"], size=12.5, fill=INK, weight=700)
s.lines(X0 + 14, Y1 + 94,
        [f"Durée publiée pour {fr(N['duree_publiee_bn'], 0)} Md$ de promesses, cinq ans supposés",
         "sinon ; les participations restent comptées entières.",
         f"La part vaut {pct(AN3)} % avec trois ans supposés, {pct(AN8)} % avec huit."],
        size=12.5, fill=INK2)

s.footer([(f"Sources : relevé de {fr(N['flux'], 0)} flux, dont {fr(N['flux_en_cours'], 0)} en cours, entre {fr(N['entreprises'], 0)} entreprises au {ETUDE}, publié avec son code sur GitHub "
          "(does-ai-money-go-round-in-circles) ;"),
          "Reuters et OpenAI pour le triangle. Épaisseur des flèches proportionnelle au montant. ≈ : estimation à partir de montants publiés."])
s.save(sys.argv[1])
