"""Figure 6 : en zone euro, la même chute en Bourse, deux suites différentes.

Les nombres viennent de fig6_europe_data.csv, écrit par fig6_europe_prepare.py à partir des séries de fig6_sources/."""
import csv
import sys
from pathlib import Path

from svg import *

DATA = Path(__file__).resolve().parent / "fig6_europe_data.csv"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MOIS_LONG = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
             "novembre", "décembre"]


def fr(x, dec=1):
    """Nombre en typographie française : virgule décimale, signe collé par une espace insécable."""
    s = f"{abs(x):.{dec}f}".replace(".", ",")
    return ("− " if x < 0 else "+ ") + s


def mois_long(iso):
    return f"{MOIS_LONG[int(iso[5:7]) - 1]} {iso[:4]}"


def mois(iso):
    return f"{MOIS[int(iso[5:7]) - 1]} {iso[:4]}"


def trim(q):
    return q.replace("-Q", " T")


rows = {}
with open(DATA, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows[(r["episode"], r["mesure"])] = r


def bourse(ep):
    r = rows[(ep, "bourse")]
    return abs(float(r["variation"])), f"{fr(float(r['variation']))} %", f"de {mois_long(r['debut'])} à {mois_long(r['fin'])}"


def pib(ep):
    r = rows.get((ep, "pib"))
    if r:
        v = float(r["variation"])
        return abs(v), f"{fr(v)} %", f"de {trim(r['debut'])} à {trim(r['fin'])}"
    r = rows[(ep, "pib_croissance_minimale")]
    return 0.0, "aucun recul", f"croissance la plus faible sur un an : {fr(float(r['variation']))} %"


def emploi(ep):
    r = rows.get((ep, "emploi"))
    if r:
        v = float(r["variation"])
        n = (float(r["valeur_debut"]) - float(r["valeur_fin"])) / 1000
        return abs(v), f"{fr(v)} %, soit {fr(n)[2:]} millions de personnes", f"de {trim(r['debut'])} à {trim(r['fin'])}"
    r = rows[(ep, "emploi_sans_recul")]
    return 0.0, "aucun recul", f"l'emploi gagne {fr(float(r['variation']))[2:]} % entre {trim(r['debut'])} et {trim(r['fin'])}"


def chomage(ep):
    r = rows[(ep, "chomage")]
    v = float(r["variation"])
    pts = "point" if abs(v) < 2 else "points"
    return abs(v), f"{fr(v)} {pts}", (f"de {fr(float(r['valeur_debut']))[2:]} % ({mois(r['debut'])}) "
                                      f"à {fr(float(r['valeur_fin']))[2:]} % ({mois(r['fin'])})")


W, H = 1240, 900
_bi, _bc = rows[("internet", "bourse")], rows[("credit", "bourse")]
s = SVG(W, H, "La même chute en Bourse, deux suites différentes",
        f"Zone euro. Colonne de gauche : la bulle Internet, du sommet de l'Euro Stoxx 50 en {mois_long(_bi['debut'])} "
        f"à son creux en {mois_long(_bi['fin'])}. Colonne de droite : la crise de 2008, du sommet de "
        f"{mois_long(_bc['debut'])} au creux de {mois_long(_bc['fin'])}. L'indice perd presque autant dans les deux "
        "cas ; la production, l'emploi et le chômage se dégradent bien plus après 2007.")
s.header("Figure 7", "La même chute en Bourse, deux suites différentes en zone euro",
         "Bulle Internet (financée d'abord par des actions, malgré l'endettement des télécoms) et crise de 2008 (portée par le crédit) : "
         "même indice, mêmes définitions, mêmes fenêtres")

X1, X2, BW = 400, 830, 340
EP = [("internet", "Bulle Internet", X1), ("credit", "Crise de 2008", X2)]
for ep, title, x in EP:
    b = rows[(ep, "bourse")]
    w = rows[(ep, "fenetre")]
    s.text(x, 184, title, size=22, weight=700, family=SERIF)
    s.lines(x, 208, [f"sommet boursier en {mois_long(b['debut'])}, creux en {mois_long(b['fin'])}",
                     f"fenêtre de {mois_long(w['debut'])} à {mois_long(w['fin'])}"],
            size=13, fill=INK2, lh=1.35)

ROWS = [
    ("Bourse", ["Euro Stoxx 50, moyenne mensuelle des clôtures,", "chute du mois le plus haut au mois le plus bas"], bourse, INK3),
    ("Production", ["PIB réel, plus fort recul", "d'un sommet à un creux dans la fenêtre"], pib, RED),
    ("Emploi", ["personnes en emploi, plus fort recul", "d'un sommet à un creux dans la fenêtre"], emploi, RED),
    ("Chômage", ["taux de chômage, hausse du point bas", "au point haut dans la fenêtre"], chomage, RED),
]

y = 268
for name, sub, fn, col in ROWS:
    s.line(40, y - 10, W - 40, y - 10, stroke=RULE)
    s.text(40, y + 24, name, size=18, weight=700)
    s.lines(40, y + 46, sub, size=12.5, fill=INK2, lh=1.3)
    vals = [fn(ep) for ep, _, _ in EP]
    mx = max(v for v, _, _ in vals) or 1
    for (v, l1, l2), (_, _, x) in zip(vals, EP):
        w = BW * v / mx
        if v > 0:
            s.rect(x, y + 10, max(w, 2), 20, col)
        else:
            s.line(x, y + 10, x, y + 30, stroke=INK3, sw=2)
        s.text(x, y + 50, l1, size=14, fill=INK if v > 0 else INK2, weight=700 if v > 0 else 400)
        s.text(x, y + 69, l2, size=13, fill=INK2)
    y += 108

s.line(40, y - 10, W - 40, y - 10, stroke=RULE)
s.lines(40, y + 22,
        ["Les actionnaires de la zone euro perdent presque autant dans les deux épisodes.",
         "Les suites dans la production, l'emploi et le chômage diffèrent fortement."],
        size=14.5, fill=INK, family=SERIF, italic=True, lh=1.45)

s.h = int(y + 170)
s.footer(["Barres : chaque ligne a sa propre échelle, la plus grande valeur de la ligne faisant toute la largeur. Fenêtre : du mois du sommet boursier au mois",
          "du creux boursier plus deux ans ; le creux est le mois le plus bas dans les cinq ans qui suivent le sommet. Sommets et creux calculés par les auteurs.",
          "Sources : Euro Stoxx 50, moyenne mensuelle des clôtures, portail de données de la BCE, série FM.M.U2.EUR.DS.EI.DJES50I.HSTA (fournie par DataStream) ;",
          "Eurostat, zone euro, séries corrigées des variations saisonnières : PIB réel namq_10_gdp (B1GQ, CLV10_MEUR, EA20), emploi namq_10_pe (EMP_DC, THS_PER, EA20),",
          "chômage une_rt_m (PC_ACT, EA21). Consultées le 14 décembre 2026."])
s.save(sys.argv[1])
