"""Figure 5 : qui résiste à un arrêt des paiements d'OpenAI dans nos scénarios ?

Valeurs lues dans results/cascade/firms.csv du dépôt does-ai-money-go-round-in-circles
(scénario openai, horizon un an) : commandes perdues par an (moyenne, au plus fort des trois
niveaux de marché) et part des mille tirages où l'entreprise fait défaut, marché ouvert (100 %
des échéances refinancées), à moitié (50 %) et fermé (0 %). Deux méthodes de classement, en deux
blocs : le défaut de liquidité simulé sur les comptes publiés, la règle de concentration pour les
entreprises sans comptes. La ligne CoreWeave est dédoublée : avec les avances annoncées, puis sans
elles (results/cascade.json, without_prepayments, marché fermé seulement).
"""
import math
import sys

from depot import ETUDE, TEST, N, defaut, fr, perdu
from svg import *

# id du dépôt, nom affiché, couche ; les commandes perdues et les parts de tirages en défaut sont lues dans
# results/cascade/firms.csv ; le bloc de chaque entreprise est vérifié sur la colonne tested du même fichier
COMPTES = [("broadcom", "Broadcom", "materiel"), ("nvidia", "Nvidia", "materiel"), ("amd", "AMD", "materiel"),
           ("microsoft", "Microsoft", "geant"), ("amazon", "Amazon", "geant"), ("google", "Google", "geant"),
           ("oracle", "Oracle", "loueur"), ("coreweave", "CoreWeave", "loueur")]
SANS_COMPTES = [("tensorwave", "TensorWave", "loueur"), ("cerebras", "Cerebras", "materiel")]
for k, _n, _c in COMPTES:
    assert TEST[k] == "comptes publiés", (k, TEST[k])
for k, _n, _c in SANS_COMPTES:
    assert TEST[k] == "règle de concentration", (k, TEST[k])

REFIS = (1.0, 0.5, 0.0)


def ligne(k, nom, couche, note="", logo=True):
    return {"k": k, "nom": nom, "couche": couche, "note": note, "logo": logo, "perdu": perdu("openai", k),
                "parts": tuple(defaut("openai", k, r) for r in REFIS)}


# nom, couche, note, commandes perdues (Md$ par an), parts de tirages en défaut (ouvert, à moitié, fermé) ;
# None dans une colonne : non simulé
BLOCS = [
    (["Entreprises testées sur leurs comptes publiés : défaut de liquidité simulé"],
     [ligne(k, n, c) for k, n, c in COMPTES[:-1]]
     + [ligne("coreweave", "CoreWeave", "loueur", f"avec les avances annoncées (≈ {fr(N['prepaiements_coreweave'], 0)} Md$)"),
        {"k": "coreweave", "nom": "CoreWeave", "couche": "loueur", "note": "sans elles", "logo": False, "perdu": None,
             "parts": (None, None, N["coreweave_sans_prepaiements"])}]),
    (["Entreprises sans comptes publiés : règle de concentration (elles tombent quand les clients",
      "défaillants tiennent au moins une part de leurs engagements reçus tirée au hasard entre 40 et 60 %)"],
     [ligne(k, n, c) for k, n, c in SANS_COMPTES]),
]
COL = {"loueur": RED, "materiel": BLUE, "geant": INK2}
FILL = {"loueur": RED_L, "materiel": BLUE_L, "geant": RULE}
NAMES = {"loueur": "loueurs de calcul et leurs hébergeurs", "materiel": "fabricants de matériel",
         "geant": "géants du cloud"}
MARKETS = ["marché ouvert", "à moitié", "fermé"]

W = 1240
RH = 40
XN = 200                    # fin des noms
XT = 212                    # début de la note de ligne
X0, X1 = 450, 760           # axe des commandes perdues
LO, HI = math.log10(0.5), math.log10(100)
XC = [860, 1000, 1135]      # colonnes de marché
RMAX = 15
HEAD = 196                  # bas des en-têtes de colonnes

# --- positions verticales : titre de bloc, puis ses lignes ---------------------------
y = HEAD + 30
POS = []                    # (titre, lignes, y du titre, y des lignes)
for titre, lignes in BLOCS:
    yt = y + 14
    y0 = yt + 14 * 1.3 * (len(titre) - 1) + 36
    ys = [y0 + i * RH for i in range(len(lignes))]
    POS.append((titre, lignes, yt, ys))
    y = ys[-1] + RH / 2 + 10
Y_AXE = y + 6
H = Y_AXE + 292   # cinq lignes de texte sous la légende, au-dessus du pied


def part(p):
    """Une part de tirages en pourcentage à la française : une décimale sous 10 %, aucune au-dessus."""
    return fr(100 * p, 1 if 0 < p < 0.1 else 0)


def pct_phrase(p):
    """« moins d'un tirage sur cent », « moins de deux tirages sur cent », « 35 % des tirages », « tous les tirages »."""
    if p == 0:
        return "aucun tirage"
    if p >= 0.999:
        return "tous les tirages"
    if p < 0.01:
        return "moins d'un tirage sur cent"
    if p < 0.1:
        return f"moins de {['deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'neuf', 'dix'][math.ceil(p * 100) - 2]} tirages sur cent"
    return f"{round(100 * p)} % des tirages"


s = SVG(W, H, "Qui résiste à un arrêt des paiements d'OpenAI dans nos scénarios ?",
        "Dix entreprises touchées par un défaut d'OpenAI. Pour chacune, un point sur une échelle logarithmique "
        "donne les commandes perdues par an ; trois colonnes donnent la part des mille tirages où elle tombe dans "
        "l'année, selon que le marché refinance toutes ses échéances, la moitié ou aucune. Deux blocs séparent les "
        "méthodes. Le premier réunit huit entreprises testées sur leurs comptes publiés par un défaut de liquidité "
        "simulé (Broadcom, Nvidia, AMD, Microsoft, Amazon, Google, Oracle, CoreWeave), avec un cercle plein. Le second "
        "réunit deux entreprises sans comptes publiés, classées par la règle de concentration (TensorWave, Cerebras), "
        f"avec un carré creux. Marché fermé, Nvidia tombe dans {pct_phrase(defaut('openai', 'nvidia', 0.0))}, "
        f"AMD dans {pct_phrase(defaut('openai', 'amd', 0.0))}. CoreWeave, avec les avances annoncées, tombe dans "
        f"{pct_phrase(defaut('openai', 'coreweave', 0.0))} ; sans elles, dans {pct_phrase(N['coreweave_sans_prepaiements'])}, "
        "les deux autres colonnes n'étant pas simulées. TensorWave tombe dans "
        f"{pct_phrase(defaut('openai', 'tensorwave', 0.0))}, Cerebras dans {pct_phrase(defaut('openai', 'cerebras', 0.0))}.")
s.header("Figure 6", "Qui résiste à un arrêt des paiements d'OpenAI dans nos scénarios ?",
         "Commandes perdues par an et part des mille tirages où l'entreprise tombe dans l'année, selon ce que le marché refinance")


def X(v):
    return X0 + (math.log10(v) - LO) / (HI - LO) * (X1 - X0)


def share_label(p):
    if p == 0:
        return ""
    if p < 0.01:
        return "< 1 %"
    return f"{round(p * 100)} %"


GRAD = [(0.5, "0,5"), (1, "1"), (2, "2"), (5, "5"), (10, "10"), (20, "20"), (50, "50"), (100, "100")]

# en-têtes de colonnes
s.text((XC[0] + XC[2]) / 2, HEAD - 40, "part des mille tirages où l'entreprise tombe dans l'année",
       size=12.5, fill=INK3, anchor="middle")
s.text((XC[0] + XC[2]) / 2, HEAD - 24, "selon les échéances de dette que le marché refinance",
       size=12.5, fill=INK3, anchor="middle")
for x, m in zip(XC, MARKETS):
    s.text(x, HEAD - 4, m, size=13, fill=INK, weight=700, anchor="middle")
s.text((X0 + X1) / 2, HEAD - 4, "commandes perdues, Md$ par an", size=12.5, fill=INK3, anchor="middle")

for bi, (titre, lignes, yt, ys) in enumerate(POS):
    # titre de bloc et filet
    s.line(30, yt - 22, W - 30, yt - 22, stroke=INK3, sw=1)
    s.lines(40, yt, titre, size=14, weight=700, fill=INK, family=SERIF, lh=1.3)
    # bandes
    for i, yy in enumerate(ys):
        if i % 2 == 0:
            s.rect(30, yy - RH / 2 - 4, W - 60, RH, RULE, opacity=0.4)
    # graduations de l'axe, bloc par bloc
    for v, _lab in GRAD:
        s.line(X(v), ys[0] - RH / 2 - 4, X(v), ys[-1] + RH / 2 - 4, stroke=RULE, sw=1)
    # logos à poids égal, dans une colonne à gauche des noms
    logos(s, [(l["k"], l["nom"], (36, yy - 12, 68, 24)) for l, yy in zip(lignes, ys) if l["logo"]], anchor="center")
    for l, yy in zip(lignes, ys):
        c = COL[l["couche"]]
        s.text(XN, yy + 5, l["nom"], size=15, weight=700 if l["logo"] else 400, fill=c if l["logo"] else INK3, anchor="end")
        if l["note"]:
            s.text(XT, yy + 5, l["note"], size=11.5, fill=INK3, italic=True)
        if l["perdu"] is not None:
            s.circle(X(l["perdu"]), yy, 5.5, FILL[l["couche"]], stroke=c, sw=1.6)
            s.text(X(l["perdu"]) + 11, yy + 5, f"{l['perdu']:.1f}".replace(".", ","), size=13.5, fill=INK)
        for x, p in zip(XC, l["parts"]):
            if p is None:
                s.text(x, yy + 4, "non simulé", size=11.5, fill=INK3, anchor="middle", italic=True)
                continue
            if p == 0:
                s.text(x, yy + 5, "0 %", size=12.5, fill=INK3, anchor="middle")
                continue
            r = max(3.5, RMAX * math.sqrt(p))
            if bi == 0:
                s.circle(x, yy, r, RED if p >= 0.5 else RED_L, stroke=RED, sw=1.4)
            else:
                s.rect(x - r, yy - r, 2 * r, 2 * r, PAPER, stroke=RED, sw=1.8, rx=1.5)
            s.text(x + RMAX + 7, yy + 5, share_label(p), size=13, fill=INK, weight=700 if p >= 0.5 else 400)

# graduations écrites une fois, sous le dernier bloc
for v, lab in GRAD:
    s.text(X(v), Y_AXE + 2, lab, size=12.5, fill=INK2, anchor="middle")
s.text((X0 + X1) / 2, Y_AXE + 24, "commandes perdues, milliards de dollars par an (échelle logarithmique)",
       size=12.5, fill=INK2, anchor="middle")

# légende
ly = Y_AXE + 66
lx = 40
for key in ["materiel", "geant", "loueur"]:
    s.circle(lx + 7, ly - 5, 5.5, FILL[key], stroke=COL[key], sw=1.6)
    s.text(lx + 22, ly, NAMES[key], size=13.5, fill=INK)
    lx += text_w(NAMES[key], 13.5) + 56
s.circle(lx + 8, ly - 5, 4, RED_L, stroke=RED, sw=1.4)
s.circle(lx + 34, ly - 5, RMAX * 0.75, RED, stroke=RED, sw=1.4)
s.text(lx + 56, ly, "défaut de liquidité simulé", size=13.5, fill=INK)
lx += 56 + text_w("défaut de liquidité simulé", 13.5) + 30
s.rect(lx + 2, ly - 11, 12, 12, PAPER, stroke=RED, sw=1.8, rx=1.5)
s.text(lx + 24, ly, "règle de concentration", size=13.5, fill=INK)
s.text(40, ly + 24, "L'aire du cercle ou du carré suit la part des tirages où l'entreprise tombe.",
       size=13.5, fill=INK)
# ce que la figure ne range pas : le total des trois concepteurs de puces qu'elle montre (la somme de leurs lignes,
# non la médiane de toute la couche matériel) et le scénario des deux laboratoires
s.lines(40, ly + 58,
        [f"Broadcom, Nvidia et AMD perdent à eux trois environ {fr(round(N['puces_trois_perdu_an'], -1), 0)} Md$ de commandes par an.",
         (f"Si les deux laboratoires cessent de payer, marché fermé : Broadcom tombe dans {part(defaut('both', 'broadcom', 0.0))} % des tirages, "
         f"CoreWeave dans {part(defaut('both', 'coreweave', 0.0))} %."),
         f"Les entreprises qui tombent alors, laboratoires exclus, doivent environ {fr(N['dette_en_defaut_deux'], 0)} Md$ avant tout recouvrement, jusqu'à {fr(N['dette_en_defaut_deux_p95'], 0)} Md$ dans les 5 % de tirages les plus sombres.",
         f"Les véhicules hors bilan que les deux laboratoires sont seuls à rembourser en doivent {fr(N['vehicules_deux'][0], 0)} à {fr(N['vehicules_deux'][1], 0)} Md$ de plus, selon l'argent déjà versé.",
         f"Si chaque baie prévue dans l'année est livrée à Anthropic sous la garantie de Broadcom, Broadcom tombe dans {part(N['broadcom_deux_garanties_hautes'])} % des tirages."],
        size=13.5, fill=INK, lh=1.4)

s.footer(["Commandes perdues : la part annuelle des promesses d'achat d'OpenAI, au second tour comprise, surtout des livraisons encore à venir. Mille tirages à graine aléatoire fixe, horizon d'un an.",
          "Défaut de liquidité simulé : l'entreprise tombe quand sa trésorerie, ses titres liquides et son flux d'exploitation ne couvrent plus la marge perdue, les achats promis, la dette échue non refinancée et les garanties appelées.",
          f"Avances : paiements anticipés que CoreWeave annonce pour la fin de 2026, comptés dans sa trésorerie moins la part d'OpenAI. Source : simulation des auteurs, relevé au {ETUDE}."])
s.save(sys.argv[1])
