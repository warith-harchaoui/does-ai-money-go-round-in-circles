"""Carte exhaustive centrée sur le pôle Nord : investissements publics et privés émis par chaque pays dans l'IA.

Même projection azimutale équivalente de Lambert (pôle Nord au centre) que la Carte 1.
Disques concentriques (le plus petit devant), sans seuil :
- vert : argent public engagé par l'État investisseur (data/flows_states.csv, country_en) ;
- orange : participations privées émises par les entreprises et fonds du pays (data/flows_companies.csv, kind == "investment").

Usage : python3 fig8_investissements.py ../figures/fig8-investissements.svg
"""
import csv
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

from depot import DEPOT, FLUX, STUDY_DATE, TRANCHE_OF, flux, fr
from pins import use_maps

# sprezzature-maps et sprezzature-figures aux commits figés de pins.py, avant leurs copies installées
MAPS_ROOT = use_maps()
from sprezzature_maps import make_symbol_map

FRAME = {
    "bbox": [-180, -49, 180, 90],
    "projection": {"name": "Lambert azimuthal equal-area", "center": [-25, 90]},
}
ALIASES = {
    "Czech Republic": "CZE",
    "Russia": "RUS",
    "South Korea": "KOR",
    "Taiwan": "TWN",
    "Turkey": "TUR",
    "USA": "USA",
    "United States": "USA",
    "Vietnam": "VNM",
    "European Union": "BEL",
    "NATO allies (NATO Innovation Fund)": "LUX",
}
STATE_NORM = {
    "United States": "USA",
}
FRENCH_NAMES = {
    "Armenia": "Arménie",
    "Australia": "Australie",
    "Azerbaijan": "Azerbaïdjan",
    "Belgium": "Belgique",
    "Canada": "Canada",
    "China": "Chine",
    "Czech Republic": "Tchéquie",
    "European Union": "Union européenne",
    "Finland": "Finlande",
    "France": "France",
    "Germany": "Allemagne",
    "Hong Kong": "Hong Kong",
    "India": "Inde",
    "Israel": "Israël",
    "Italy": "Italie",
    "Japan": "Japon",
    "Kazakhstan": "Kazakhstan",
    "Kuwait": "Koweït",
    "Luxembourg": "Luxembourg",
    "Malta": "Malte",
    "Netherlands": "Pays-Bas",
    "Oman": "Oman",
    "Philippines": "Philippines",
    "Qatar": "Qatar",
    "Saudi Arabia": "Arabie saoudite",
    "Serbia": "Serbie",
    "Singapore": "Singapour",
    "Slovenia": "Slovénie",
    "South Korea": "Corée du Sud",
    "Sweden": "Suède",
    "Switzerland": "Suisse",
    "Taiwan": "Taïwan",
    "Ukraine": "Ukraine",
    "United Arab Emirates": "Émirats arabes unis",
    "United Kingdom": "Royaume-Uni",
    "USA": "États-Unis",
    "Uzbekistan": "Ouzbékistan",
}
ANCHORS = {"USA": (-99, 40), "CAN": (-106, 57), "CHN": (108, 35), "JPN": (142, 40)}


def geography(countries):
    geo = MAPS_ROOT / "assets" / "geo"
    registry = json.loads((geo / "iso3166-1.json").read_text(encoding="utf-8"))["countries"]
    iso = {row["name"]: row["alpha_3"] for row in registry} | ALIASES
    cities = json.loads((geo / "cities-50m.json").read_text(encoding="utf-8"))["cities"]
    french = json.loads((geo / "names-fr.json").read_text(encoding="utf-8"))["countries"] | FRENCH_NAMES
    places = {}
    for city in sorted(cities, key=lambda c: (c["c"], c["p"]), reverse=True):
        places.setdefault(city["y"], (city["o"], city["a"]))
    places.update(ANCHORS)
    return {name: places[iso[name]] for name in countries}, french


def main():
    out = Path(sys.argv[1])
    nodes = {r["id"]: r for r in csv.DictReader(io.StringIO((DEPOT / "data" / "nodes.csv").read_text(encoding="utf-8")))}

    # 1. Investissements et soutiens publics émis par chaque État (flows_states.csv)
    pub_src = defaultdict(float)
    with open(DEPOT / "data" / "flows_states.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            # une entreprise qui paie un État n'est pas de l'argent public, comme dans depot.py et csai.measures.states
            # une tranche est déjà comptée dans sa promesse (S061 dans S057)
            if r["current"] != "True" or r["direction"] == "entreprise_vers_pays" or r["flow_id"] in TRANCHE_OF:
                continue
            amt = float(r["stock_mid"] or 0) + float(r["yearly_mid"] or 0)
            if amt <= 0:
                continue
            c = STATE_NORM.get(r["country_en"], r["country_en"])
            if c == "France and UAE":
                pub_src["France"] += amt / 2
                pub_src["United Arab Emirates"] += amt / 2
            elif c:
                pub_src[c] += amt

    # 2. Investissements privés émis par les entreprises et fonds de chaque pays (flows_companies.csv)
    priv_src = defaultdict(float)
    for fid, r in FLUX.items():
        if r["kind"] != "investment" or r["current"] != "True":
            continue
        amt = flux(fid)
        if amt <= 0:
            continue
        c = nodes[r["source"]]["country_en"]
        if c:
            priv_src[c] += amt

    total_pub = sum(pub_src.values())
    total_priv = sum(priv_src.values())
    node_countries = {r["country_en"] for r in nodes.values() if r["country_en"]}
    unpriced_inv = sorted(node_countries - (set(pub_src) | set(priv_src)))
    all_countries = set(pub_src) | set(priv_src) | set(unpriced_inv)
    places, french = geography(all_countries)

    seen_labels = set()
    points = []
    # Tri par montant décroissant : le plus grand disque est dessiné en premier, le plus petit devant
    raw = [("public", c, v) for c, v in pub_src.items()] + [("prive", c, v) for c, v in priv_src.items()]
    for cat, c, v in sorted(raw, key=lambda t: -t[2]):
        if v <= 0:
            continue
        lbl = "" if c in seen_labels else french.get(c, c)
        if lbl:
            seen_labels.add(c)
        points.append({
            "lon": places[c][0],
            "lat": places[c][1],
            "value": round(v, 6),
            "label": lbl,
            "category": cat,
        })
    # Pays actifs dans nodes.csv sans investissement chiffré en cours (ex. Russie, Brésil, Irlande, Afrique du Sud...)
    PRIORITY_UNPRICED = {"Russia", "Brazil", "South Africa", "Ireland", "Spain", "Norway", "Malaysia", "Indonesia", "Thailand"}
    for c in unpriced_inv:
        points.append({
            "lon": places[c][0],
            "lat": places[c][1],
            "value": 2.5 if c in PRIORITY_UNPRICED else 1.5,
            "label": french.get(c, c) if c in PRIORITY_UNPRICED else "",
            "category": "non_publie",
        })

    make_symbol_map(
        {
            **FRAME,
            "points": points,
            "categories": [
                ["public", "#1b7858", "Investissements publics émis"],
                ["prive", "#d9822b", "Investissements privés émis"],
                ["non_publie", "#7c7e83", "Actifs dans l’IA, montants non publiés / passés"],
            ],
            "language": "fr",
            "labels": 22,
            "max_radius": 44,
            "title": "Qui investit dans l’IA ? Capitaux publics et privés par pays d’origine",
            "subtitle": (
                f"Disques concentriques (le plus petit devant) : {fr(total_pub, 0)} Md$ publics ({len(pub_src)} pays), "
                f"{fr(total_priv, 0)} Md$ privés ({len(priv_src)} pays) ; {len(unpriced_inv)} pays actifs sans montant publié."
            ),
            "caption": f"{STUDY_DATE} · LAMBERT AZIMUTALE · PÔLE NORD · DOES-AI-MONEY-GO-ROUND-IN-CIRCLES · NATURAL EARTH",
            "unit": "Md$",
        },
        out=out,
        width=1280,
    )


if __name__ == "__main__":
    main()
