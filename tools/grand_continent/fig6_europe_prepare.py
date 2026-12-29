"""Calcule les sommets et creux de la figure 6 à partir des séries brutes de fig6_sources/, écrit fig6_europe_data.csv.

Mêmes définitions pour les deux épisodes :
  indice   : Euro Stoxx 50, moyenne mensuelle des clôtures, du sommet (mois le plus haut de l'année du sommet) au
             creux (mois le plus bas dans les cinq ans qui suivent le sommet) ;
  fenêtre  : du mois du sommet boursier au mois du creux boursier plus deux ans ;
  PIB      : plus fort recul d'un sommet à un creux du PIB réel trimestriel dans la fenêtre (un trimestre compte
             dès qu'il recouvre la fenêtre) ; s'il n'y en a aucun, la croissance sur un an la plus faible ;
  emploi   : même calcul sur l'emploi trimestriel (personnes) ;
  chômage  : hausse du taux mensuel, du point bas au point haut qui le suit, dans la fenêtre.

Séries attendues dans fig6_sources/ (toutes téléchargées le 14 décembre 2026) :
  sx5e_ecb_monthly.csv  Euro Stoxx 50, moyenne mensuelle des clôtures, portail de données de la BCE, série
                        FM.M.U2.EUR.DS.EI.DJES50I.HSTA (fournie par DataStream), depuis janvier 1998 :
                        https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA?format=csvdata&startPeriod=1998-01
                        (Stooq et stoxx.com ont refusé le téléchargement automatique le 14 décembre 2026)
  gdp.json    Eurostat namq_10_gdp, B1GQ, CLV10_MEUR, SCA, EA20 (API JSON-stat)
  emp.json    Eurostat namq_10_pe, EMP_DC, THS_PER, SCA, EA20
  unemp.json  Eurostat une_rt_m, PC_ACT, TOTAL, T, SA, EA21
"""
import csv
import json
from datetime import date
from pathlib import Path

import os_helper as osh

SRC = Path(__file__).resolve().parent / "fig6_sources"
OUT = Path(__file__).resolve().parent / "fig6_europe_data.csv"

EPISODES = [("internet", 2000), ("credit", 2007)]


def eurostat(path):
    """Série {période: valeur} d'une réponse JSON-stat d'Eurostat à une seule série."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    idx = d["dimension"]["time"]["category"]["index"]
    periods = {v: k for k, v in idx.items()}
    n = len(idx)
    return dict(sorted((periods[int(k) % n], v) for k, v in d["value"].items()))


def index_series(path):
    """Moyennes mensuelles {premier jour du mois: valeur} depuis le CSV du portail de la BCE (TIME_PERIOD, OBS_VALUE)."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                out[m_to_date(row["TIME_PERIOD"])] = float(row["OBS_VALUE"])
            except (ValueError, KeyError):
                continue
    return dict(sorted(out.items()))


def q_to_date(q):
    """« 2003-Q1 » → premier jour du trimestre."""
    y, n = q.split("-Q")
    return date(int(y), 3 * (int(n) - 1) + 1, 1)


def q_end(q):
    """« 2003-Q1 » → premier jour du mois qui clôt le trimestre."""
    y, n = q.split("-Q")
    return date(int(y), 3 * int(n), 1)


def m_to_date(m):
    return date(int(m[:4]), int(m[5:7]), 1)


def add_years(d, n):
    return d.replace(year=d.year + n)


def drawdown(series):
    """Plus fort recul sommet → creux d'une série ordonnée [(clé, valeur)] ; None s'il n'y a aucun recul."""
    best = None
    peak_k, peak_v = series[0]
    for k, v in series:
        if v > peak_v:
            peak_k, peak_v = k, v
        fall = v / peak_v - 1
        if fall < 0 and (best is None or fall < best[0]):
            best = (fall, peak_k, peak_v, k, v)
    return best


def rise(series):
    """Plus forte hausse point bas → point haut d'une série ordonnée [(clé, valeur)]."""
    best = None
    low_k, low_v = series[0]
    for k, v in series:
        if v < low_v:
            low_k, low_v = k, v
        up = v - low_v
        if up > 0 and (best is None or up > best[0]):
            best = (up, low_k, low_v, k, v)
    return best


def weakest_yoy(series):
    """Croissance sur un an la plus faible d'une série trimestrielle [(période, valeur)] (4 trimestres d'écart)."""
    best = None
    for i in range(4, len(series)):
        g = series[i][1] / series[i - 4][1] - 1
        if best is None or g < best[0]:
            best = (g, series[i - 4][0], series[i][0])
    return best


def main():
    sx = index_series(SRC / "sx5e_ecb_monthly.csv")
    gdp = eurostat(SRC / "gdp.json")
    emp = eurostat(SRC / "emp.json")
    une = eurostat(SRC / "unemp.json")
    rows = []
    for ep, year in EPISODES:
        peak_d = max((d for d in sx if d.year == year), key=sx.get)
        cands = [d for d in sx if peak_d < d <= add_years(peak_d, 5)]
        trough_d = min(cands, key=sx.get)
        w0, w1 = peak_d, add_years(trough_d, 2)
        rows.append([ep, "bourse", "Euro Stoxx 50, moyenne mensuelle des clôtures, points", peak_d.isoformat(),
                     f"{sx[peak_d]:.1f}", trough_d.isoformat(), f"{sx[trough_d]:.1f}",
                     f"{(sx[trough_d] / sx[peak_d] - 1) * 100:.1f}",
                     "BCE, portail de données, FM.M.U2.EUR.DS.EI.DJES50I.HSTA (DataStream), consulté le 14 décembre 2026"])
        rows.append([ep, "fenetre", "du mois du sommet boursier au mois du creux boursier plus deux ans",
                     w0.isoformat(), "", w1.isoformat(), "", "", ""])
        gq = [(k, v) for k, v in gdp.items() if q_end(k) >= w0 and q_to_date(k) <= w1]
        dd = drawdown(gq)
        if dd:
            rows.append([ep, "pib", "PIB réel, Mio EUR chaînés 2010, CVS-CJO, EA20", dd[1], f"{dd[2]:.1f}", dd[3],
                         f"{dd[4]:.1f}", f"{dd[0] * 100:.2f}", "Eurostat namq_10_gdp, consulté le 14 décembre 2026"])
        else:
            g = weakest_yoy(gq)
            rows.append([ep, "pib_croissance_minimale", "PIB réel, croissance sur un an la plus faible", g[1], "",
                         g[2], "", f"{g[0] * 100:.2f}", "Eurostat namq_10_gdp, consulté le 14 décembre 2026"])
        eq = [(k, v) for k, v in emp.items() if q_end(k) >= w0 and q_to_date(k) <= w1]
        dd = drawdown(eq)
        if dd:
            rows.append([ep, "emploi", "emploi, milliers de personnes, CVS, EA20", dd[1], f"{dd[2]:.0f}", dd[3],
                         f"{dd[4]:.0f}", f"{dd[0] * 100:.2f}", "Eurostat namq_10_pe, consulté le 14 décembre 2026"])
        else:
            rows.append([ep, "emploi_sans_recul", "emploi, milliers de personnes, CVS, EA20 : aucun recul", eq[0][0],
                         f"{eq[0][1]:.0f}", eq[-1][0], f"{eq[-1][1]:.0f}", f"{(eq[-1][1] / eq[0][1] - 1) * 100:.2f}",
                         "Eurostat namq_10_pe, consulté le 14 décembre 2026"])
        um = [(k, v) for k, v in une.items() if w0 <= m_to_date(k) <= w1]
        r = rise(um)
        rows.append([ep, "chomage", "taux de chômage mensuel, % de la population active, CVS, EA21", r[1],
                     f"{r[2]:.1f}", r[3], f"{r[4]:.1f}", f"{r[0]:.1f}", "Eurostat une_rt_m, consulté le 14 décembre 2026"])
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["episode", "mesure", "definition", "debut", "valeur_debut", "fin", "valeur_fin", "variation",
                    "source"])
        w.writerows(rows)
    for r in rows:
        osh.info(" | ".join(map(str, r)))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from csai.conventions import init_logging
    init_logging()
    main()
