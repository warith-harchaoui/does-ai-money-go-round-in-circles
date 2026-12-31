"""Figure 4 : 990 milliards empruntés, par qui, pour quoi, remboursés quand ?

Quatre bandes à la même échelle, lues dans results/debt.json et results/debt/lenders.csv du dépôt
does-ai-money-go-round-in-circles : la composition du total central (dette directe, emprunts généraux
émis depuis le début de l'ère de l'IA), les porteurs (publiés ou non, par type de prêteur), les
échéances (avant fin 2030, après, non publiées) et les véhicules (hors bilan) avec les garanties des
vendeurs, qui restent hors du total central.
"""
import csv
import io
import math
import sys

from depot import DEPOT, ETUDE, LEND, D, N, fr, pct
from svg import *

MOIS = {"01": "janvier", "02": "février", "03": "mars", "04": "avril", "05": "mai", "06": "juin",
        "07": "juillet", "08": "août", "09": "septembre", "10": "octobre", "11": "novembre", "12": "décembre"}
_an, _mois = D["conventions"]["ai_era_start"].split("-")
ERE = f"{MOIS[_mois]} {_an}"                       # « septembre 2025 »
VIE_PUCES = D["conventions"]["gpu_life_years"]     # durée de vie comptable des puces, bornes en années

# --- les nombres -------------------------------------------------------------------------------------------------
TOTAL = N["dette"]
DIRECTE = D["totals"]["ai_debt_direct_mid"]
GENERALE = D["totals"]["ai_debt_ai_era_mid"]
BAS, HAUT = N["dette_bas"], N["dette_haut"]
NON_TIRE = D["totals"]["undrawn_high"]
ANTERIEURE = D["totals"]["legacy_mid"]

TYPES = D["shares_mid"]["by_lender_type"]          # parts du total central par type de prêteur
NON_PUBLIES = N["porteurs_non_publies"]
NOMMES = TOTAL - NON_PUBLIES
EUROPE = N["preteurs_europeens"]
NOMS = {"bank_of_america": "Bank of America", "jpmorgan": "JPMorgan", "pimco": "Pimco",
        "goldman_sachs": "Goldman Sachs", "apollo": "Apollo", "morgan_stanley": "Morgan Stanley", "citi": "Citi",
        "valor": "Valor", "macquarie": "Macquarie"}
# les cinq plus gros prêteurs nommés, montants comptés de results/debt/lenders.csv, la table d'où viennent les 669
TOP = sorted(((NOMS[k], float(LEND[k]["bn_mid_counted"])) for k in NOMS), key=lambda t: -t[1])[:5]

AVANT_2031 = D["maturities"]["due_before_2031_mid"]
SANS_ECHEANCE = D["maturities"]["unknown_maturity_mid"]
APRES_2030 = TOTAL - AVANT_2031 - SANS_ECHEANCE
PART_AVANT = D["maturities"]["share_due_before_2031_of_known"]
BORNE = D["conventions"]["maturity_cutoff_year"]   # 2030
PUCES, PUCES_DUREE = N["prets_puces_bn"], N["prets_puces_duree"]

HORS_BILAN = D["shares_mid"]["off_balance"] * TOTAL
AU_BILAN = TOTAL - HORS_BILAN
GARANTS = {"nvidia": "Nvidia", "google": "Google", "broadcom": "Broadcom", "meta": "Meta", "amd": "AMD",
           "amazon": "Amazon"}
# un garant absent de la liste prend le nom que lui donne le dépôt (GDS au 19/12/2026)
GARANTS.update({r["id"]: r["label"] for r in csv.DictReader(io.StringIO((DEPOT / "data" / "nodes.csv").read_text(encoding="utf-8")))
                if r["id"] not in GARANTS})
GARANTIES = sorted(((GARANTS[k], v) for k, v in D["contingent"]["by_guarantor_high"].items()), key=lambda t: -t[1])
GARANTIES_TOTAL = sum(v for _, v in GARANTIES)


def md(x, nd=None):
    """Montant en milliards : une décimale sous cent, entier au-delà, sauf précision demandée."""
    if nd is None:
        nd = 1 if x < 100 else 0
    return fr(x, nd)


# --- la page ------------------------------------------------------------------------------------------------------
W = 1240
TOP0 = 196              # haut de la première bande
PH = 172                # hauteur d'une bande
X0, X1 = 330, 1200      # axe commun, en pixels
XMAX = math.ceil(HAUT / 250) * 250
BH = 26                 # hauteur d'une barre
H = TOP0 + 4 * PH + 150

TITRE = f"{fr(TOTAL, 0)} milliards empruntés : par qui, pour quoi, remboursés quand ?"
s = SVG(W, H, TITRE,
        f"Quatre bandes à la même échelle, en milliards de dollars. Le total central, {fr(TOTAL, 0)}, "
        f"réunit {md(DIRECTE)} de dette directement rattachée à l'IA et {md(GENERALE)} d'emprunts "
        f"généraux des grands investisseurs du secteur émis depuis {ERE}. Une lecture basse donne {md(BAS)}, une "
        f"lecture haute {fr(HAUT, 0)}. Pour {md(NON_PUBLIES)}, les documents ne nomment pas le prêteur. "
        f"{md(AVANT_2031)} sont dus avant fin {BORNE}, {md(SANS_ECHEANCE)} n'ont pas d'échéance "
        f"publiée. {md(HORS_BILAN)} sont hors bilan. Les garanties des vendeurs, {md(GARANTIES_TOTAL)} "
        f"en valeur haute, restent hors du total.")
s.header("Figure 5", TITRE, f"Dette liée à l'IA dans la lecture centrale de notre base, au {ETUDE}")
s.text(40, 138, f"Lecture centrale : dette directe plus emprunts généraux des grands investisseurs depuis {ERE}. "
       "Garanties et lignes non tirées exclues.", size=13, fill=INK3)


def X(v):
    return X0 + v / XMAX * (X1 - X0)


def wrap(txt, size, width):
    """Coupe un texte en lignes qui tiennent dans la largeur donnée."""
    out, cur = [], ""
    for w in txt.split(" "):
        t = (cur + " " + w).strip()
        if text_w(t, size) > width and cur:
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


def dashed_rect(x, y, w, h, stroke, fill="none", sw=1.4):
    s.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" '
          f'stroke-width="{sw}" stroke-dasharray="5 3"/>')


def dashed_line(x1, y1, x2, y2, stroke, sw=1):
    s.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}" '
          f'stroke-dasharray="4 4"/>')


def segment(x, y, v, fill, label, name=None, stroke="none", sw=0, name_fill=INK2, dashed=False, txt=None):
    """Un segment de barre : la valeur en gras à l'intérieur quand elle tient, le nom au-dessus."""
    w = X(v) - X(0)
    if dashed:
        dashed_rect(x, y, w, BH, stroke, fill=fill, sw=sw)
    else:
        s.rect(x, y, w, BH, fill, stroke=stroke, sw=sw)
    if txt is None:
        txt = PAPER if fill in (RED, INK2, INK3, INK) else INK
    if text_w(label, 13.5, "sansb") + 8 <= w:
        s.text(x + w / 2, y + BH / 2 + 5, label, size=13.5, weight=700, fill=txt, anchor="middle")
    if name:
        s.text(x + 4, y - 7, name, size=12.5, fill=name_fill)
    return x + w


def bracket(x1, x2, y, label, fill=INK3):
    """Une accolade plate sous une barre, étiquetée à gauche."""
    s.line(x1, y, x2, y, stroke=fill, sw=1)
    s.line(x1, y - 5, x1, y + 1, stroke=fill, sw=1)
    s.line(x2, y - 5, x2, y + 1, stroke=fill, sw=1)
    s.text(x1 + 1, y + 16, label, size=12.5, fill=fill)


# --- bandes, axe commun, repères ----------------------------------------------------------------------------------
for i in range(4):
    if i % 2 == 0:
        s.rect(30, TOP0 + i * PH, W - 60, PH, "#f3f1ea")
AXE_Y = TOP0 - 10
s.line(X0, AXE_Y, X1, AXE_Y, stroke=INK3, sw=1)
for v in range(0, XMAX + 1, 250):
    s.line(X(v), AXE_Y, X(v), AXE_Y + 5, stroke=INK3, sw=1)
    lab = fr(v, 0) + (" Md$" if v == XMAX else "")
    s.text(X(v), AXE_Y - 8, lab, size=12, fill=INK3, anchor="middle" if v < XMAX else "end")
s.text(40, AXE_Y - 8, "milliards de dollars (Md$), même échelle partout", size=12, fill=INK3)
BOTTOM = TOP0 + 4 * PH
s.line(X(0), TOP0, X(0), BOTTOM, stroke=INK3, sw=0.8)
# le repère du total central court sur les barres de chaque bande, sans traverser les textes
_rep_lim = [(0, 76), (44, 130), (44, 74), (44, 74)]
for i, (y0_off, y1_off) in enumerate(_rep_lim):
    dashed_line(X(TOTAL), TOP0 + i * PH + y0_off, X(TOTAL), TOP0 + i * PH + y1_off, RED, sw=1)
s.text(X(TOTAL) + 6, TOP0 + 14, f"total central : {fr(TOTAL, 0)} Md$", size=12.5, fill=RED, weight=700)


def entete(py, num, titre, gloses):
    """Numéro, titre et gloses d'une bande, dans la colonne de gauche."""
    s.text(40, py + 32, num, size=22, weight=700, fill=RED, family=SERIF)
    s.text(66, py + 32, titre, size=15.5, weight=700, fill=INK)
    y = py + 54
    for g in gloses:
        for row in wrap(g, 12, 282):
            s.text(40, y, row, size=12, fill=INK3)
            y += 15
        y += 4


# --- 1. composition -----------------------------------------------------------------------------------------------
py = TOP0
entete(py, "1", "Composition du total central",
       ["Dette directe : campus, puces et sociétés de projet, au nom de l'IA.",
        (f"Emprunts généraux : obligations et prêts des grands investisseurs du secteur, émis depuis {ERE}, "
        "sans affectation publiée."),
        "Lecture haute : y ajoute les dettes antérieures et les lignes de crédit non tirées."])
y = py + 44
x = segment(X(0), y, DIRECTE, RED, f"{md(DIRECTE)} Md$", "dette directement rattachée à l'IA")
x = segment(x, y, GENERALE, RED_L, f"{md(GENERALE)} Md$", "emprunts généraux", stroke=RED, sw=1)
x = segment(x, y, HAUT - TOTAL, "none", f"lecture haute : {fr(HAUT, 0)} Md$", stroke=INK3, sw=1.2, dashed=True,
            txt=INK2)
s.text(X(TOTAL) + 8, y - 7, f"+ dettes antérieures {md(ANTERIEURE)}, lignes non tirées {md(NON_TIRE)}", size=12.5,
       fill=INK2)
bracket(X(0), X(BAS), y + BH + 12, f"lecture basse : dette directe seule, au bas de chaque fourchette, {md(BAS)} Md$")
s.text(X(0) + 1, y + BH + 50, f"Les trois lectures : {md(BAS)}, {fr(TOTAL, 0)} ou {fr(HAUT, 0)} Md$. "
       "L'article retient la lecture centrale.", size=12.5, fill=INK2)

# --- 2. porteurs --------------------------------------------------------------------------------------------------
py = TOP0 + PH
entete(py, "2", "Qui prête, qui détient la dette",
       [("Obligation : titre de dette vendu à des investisseurs, qui le revendent. Ses porteurs ne sont "
        "pas publiés."),
        "Crédit privé : fonds qui prêtent sans passer par une banque ni par le marché.",
        "Non publié : les documents ne nomment pas le prêteur."])
y = py + 44
x = segment(X(0), y, TYPES["bond_market"] * TOTAL, RED, f"{md(TYPES['bond_market'] * TOTAL)} Md$",
            "marché obligataire")
x = segment(x, y, TYPES["bank"] * TOTAL, RED_L, f"{md(TYPES['bank'] * TOTAL)} Md$", "banques", stroke=RED, sw=1)
x_cp = x
x = segment(x, y, TYPES["private_credit"] * TOTAL, "#e2e1dc", "", stroke=INK3, sw=1)
x = segment(x, y, TYPES["undisclosed"] * TOTAL, INK3, "")
x = segment(x, y, TYPES["supplier"] * TOTAL, PAPER, "", stroke=INK3, sw=1)
s.text(X(TOTAL) + 8, y + BH / 2 + 5, f"trois segments étroits : crédit privé {md(TYPES['private_credit'] * TOTAL)},",
       size=12.5, fill=INK2)
s.text(X(TOTAL) + 8, y + BH / 2 + 20, f"non publié {md(TYPES['undisclosed'] * TOTAL)}, "
       f"fournisseurs {md(TYPES['supplier'] * TOTAL)} (Md$)", size=12.5, fill=INK2)
y2 = y + BH + 34
x = segment(X(0), y2, NON_PUBLIES, INK2, f"{md(NON_PUBLIES)} Md$, soit {pct(NON_PUBLIES / TOTAL, 0)} %",
            "porteurs non publiés")
x = segment(x, y2, NOMMES, "#e2e1dc", f"{md(NOMMES)} Md$", "prêteurs nommés", stroke=INK3, sw=1)
s.rect(X(TOTAL) - 3, y2, 3, BH, RED)
s.text(X(TOTAL) + 8, y2 + BH / 2 + 5, f"dont prêteurs européens : {md(EUROPE)} Md$", size=12.5, fill=RED, weight=700)
s.text(X(0) + 1, y2 + BH + 20, "Les plus gros prêteurs nommés : " +
       ", ".join(f"{n} {md(v)}" for n, v in TOP) + " (Md$).", size=12.5, fill=INK2)

# --- 3. échéances -------------------------------------------------------------------------------------------------
py = TOP0 + 2 * PH
entete(py, "3", "Remboursés quand",
       ["Échéance : date à laquelle l'emprunt doit être remboursé ou remplacé par un autre.",
        (f"Prêt gagé sur des puces : le prêteur saisit les puces en cas de défaut. Elles sont amorties en "
        f"{VIE_PUCES[0]} à {VIE_PUCES[1]} ans.")])
y = py + 44
x = segment(X(0), y, AVANT_2031, RED, f"{md(AVANT_2031)} Md$", f"avant fin {BORNE}")
x = segment(x, y, APRES_2030, RED_L, f"{md(APRES_2030)} Md$", f"après {BORNE}", stroke=RED, sw=1)
x = segment(x, y, SANS_ECHEANCE, INK3, f"{md(SANS_ECHEANCE)} Md$", "échéance non publiée")
s.text(X(TOTAL) + 8, y + BH / 2 + 5, f"{pct(PART_AVANT, 0)} % des échéances connues", size=12.5, fill=INK2)
s.text(X(TOTAL) + 8, y + BH / 2 + 20, f"tombent avant fin {BORNE}", size=12.5, fill=INK2)
y2 = y + BH + 34
x = segment(X(0), y2, PUCES, RED_L, "", "prêts gagés sur des puces", stroke=RED, sw=1)
s.text(x + 8, y2 + BH / 2 + 5, f"{md(PUCES)} Md$, remboursés en {fr(PUCES_DUREE, 1)} ans en moyenne "
       "quand la durée est publiée", size=12.5, fill=INK)

# --- 4. véhicules et garanties ------------------------------------------------------------------------------------
py = TOP0 + 3 * PH
entete(py, "4", "Véhicules et garanties",
       [("Hors bilan : dette d'une société de projet, remboursée par les loyers du campus et par rien d'autre, "
        "absente des comptes du client."),
        ("Garantie : si le client fait défaut, le vendeur paie les loyers ou l'écart entre une part du loyer dû "
        "et le prix de revente des puces.")])
y = py + 44
x = segment(X(0), y, AU_BILAN, RED, f"{md(AU_BILAN)} Md$", "au bilan de l'emprunteur")
x = segment(x, y, HORS_BILAN, RED_L, f"{md(HORS_BILAN)} Md$, soit {pct(HORS_BILAN / TOTAL, 0)} %",
            "hors bilan", stroke=RED, sw=1.2, dashed=True)
y2 = y + BH + 34
x = X(0)
for n, v in GARANTIES[:2]:
    x = segment(x, y2, v, "none", md(v), n, stroke=RED, sw=1.2, dashed=True, txt=RED)
x = segment(x, y2, sum(v for _, v in GARANTIES[2:]), "none", "", stroke=RED, sw=1.2, dashed=True)
reste = ", ".join(f"{n} {md(v)}" for n, v in GARANTIES[2:])
s.text(x + 8, y2 + BH / 2 + 5, f"garanties des vendeurs, valeurs hautes : {md(GARANTIES_TOTAL)} Md$ en tout, "
       "hors du total central", size=12.5, fill=RED, weight=700)
s.text(x + 8, y2 + BH / 2 + 20, f"dont {reste} (Md$)", size=12.5, fill=INK2)

# --- légende et pied ----------------------------------------------------------------------------------------------
ly = BOTTOM + 30
lx = 40
s.rect(lx, ly - 12, 16, 13, RED)
s.text(lx + 24, ly, "plein : compté dans le total central", size=13, fill=INK)
lx += 24 + text_w("plein : compté dans le total central", 13) + 36
dashed_rect(lx, ly - 12, 16, 13, RED)
s.text(lx + 24, ly, "pointillé : hors du total central, ou qui ne pèse que sur une société de projet", size=13,
       fill=INK)
lx += 24 + text_w("pointillé : hors du total central, ou qui ne pèse que sur une société de projet", 13) + 36
s.rect(lx, ly - 12, 16, 13, INK2)
s.text(lx + 24, ly, "gris : non publié", size=13, fill=INK)

s.footer([(f"Lecture basse : dette directe seule, au bas de chaque fourchette. Lecture haute : dettes antérieures à {ERE} et lignes de "
          "crédit non tirées ajoutées, en valeur haute."),
          ("Devises converties au taux de référence de la BCE à la date de chaque ligne. Parts par type de prêteur, "
          "échéances et part hors bilan calculées sur la lecture centrale."),
          (f"Source : base de la dette des auteurs ({D['inventory']['rows']} instruments et engagements de "
          f"financement, dont {D['inventory']['rows_counted_as_debt']} comptés comme dette), publiée avec son code "
          "sur GitHub (does-ai-money-go-round-in-circles).")])
s.save(sys.argv[1])
