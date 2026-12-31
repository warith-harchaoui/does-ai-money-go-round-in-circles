"""Carte unifiée centrée sur le pôle Nord : corridors d'achats privés et argent public dans l'IA.

Compulse l'intégralité des données du dépôt does-ai-money-go-round-in-circles sur la même projection
azimutale équivalente de Lambert (pôle Nord au centre) :
- tous les corridors transfrontaliers d'achats d'IA chiffrés >= 1 Md$ ;
- tout l'argent public en cours chiffré reçu par pays (subventions, participations, achats publics et
  portefeuilles souverains), sans les paiements d'une entreprise à un État.
Les totaux se lisent dans le titre de la carte, calculés à chaque tracé.

Usage : python3 fig7_corridors.py ../figures/fig7-corridors.svg
"""
import csv
import io
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import os_helper as osh
from depot import DEPOT, FLUX, STUDY_DATE, flux, fr
from pins import use_maps

# sprezzature-maps et sprezzature-figures aux commits figés de pins.py, avant leurs copies installées
MAPS_ROOT = use_maps()
from sprezzature_maps import make_flow_map, make_symbol_map

FRAME = {
    "bbox": [-180, -49, 180, 90],
    "projection": {"name": "Lambert azimuthal equal-area", "center": [-25, 90]},
}
MIN_CORRIDOR_BN = 0.0
ALIASES = {
    "Czech Republic": "CZE",
    "Russia": "RUS",
    "South Korea": "KOR",
    "Taiwan": "TWN",
    "Turkey": "TUR",
    "USA": "USA",
    "Vietnam": "VNM",
}
FRENCH_NAMES = {
    "Czech Republic": "Tchéquie",
    "South Korea": "Corée du Sud",
    "Taiwan": "Taïwan",
    "Turkey": "Turquie",
    "United Kingdom": "Royaume-Uni",
    "United Arab Emirates": "Émirats arabes unis",
    "Saudi Arabia": "Arabie saoudite",
    "USA": "États-Unis",
    "Vietnam": "Viêt Nam",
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


def _extract_group(svg, gid):
    m = re.search(rf'(<g id="{gid}"[^>]*>.*?</g>)', svg, flags=re.DOTALL)
    return m.group(1) if m else ""


def _enlarge_small_arrowheads(svg, min_len=9.0):
    """Garantit une longueur minimale de pointe de flèche en gardant la pointe et l'angle exacts."""
    def _fix_group(mg):
        grp = mg.group(0)
        def _fix_path(mp):
            nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", mp.group(1))]
            if len(nums) != 8:
                return mp.group(0)
            x0, y0 = nums[0], nums[1]
            cur = math.hypot(nums[4] - x0, nums[5] - y0)
            if cur <= 0 or cur >= min_len:
                return mp.group(0)
            k = min_len / cur
            pts = [(x0 + (nums[i] - x0) * k, y0 + (nums[i + 1] - y0) * k) for i in (2, 4, 6)]
            d = f"M {x0:.1f},{y0:.1f} L {pts[0][0]:.1f},{pts[0][1]:.1f} L {pts[1][0]:.1f},{pts[1][1]:.1f} L {pts[2][0]:.1f},{pts[2][1]:.1f} Z"
            return mp.group(0).replace(mp.group(1), d, 1).replace('stroke-width="0.9"', 'stroke-width="0.6"')
        return re.sub(r'd="(M [^"]+Z)"', _fix_path, grp)
    return re.sub(r'<g id="arrowheads">.*?</g>', _enlarge_small_arrowheads_sub := _fix_group, svg, count=1, flags=re.DOTALL)


def main():
    out = Path(sys.argv[1])
    nodes = {r["id"]: r for r in csv.DictReader(io.StringIO((DEPOT / "data" / "nodes.csv").read_text(encoding="utf-8")))}

    # 1. Corridors transfrontaliers d'achats privés (tous >= 1 Md$)
    flow_totals = defaultdict(float)
    for fid, r in FLUX.items():
        if r["kind"] != "purchase" or r["current"] != "True":
            continue
        amt = flux(fid)
        if amt <= 0:
            continue
        c_src = nodes[r["source"]]["country_en"]
        c_tgt = nodes[r["target"]]["country_en"]
        if c_src and c_tgt and c_src != c_tgt:
            flow_totals[(c_src, c_tgt)] += amt

    ranked_flows = sorted(flow_totals.items(), key=lambda kv: -kv[1])
    leading = [(pair, v) for pair, v in ranked_flows if v > MIN_CORRIDOR_BN]
    total_flow_bn = sum(flow_totals.values())

    # 2. Tout l'argent public en cours chiffré reçu par pays (flows_states.csv)
    pub_totals = defaultdict(float)
    with open(DEPOT / "data" / "flows_states.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            # une entreprise qui paie un État n'est pas de l'argent public, comme dans depot.py et csai.measures.states
            if r["current"] != "True" or r["direction"] == "entreprise_vers_pays":
                continue
            amt = float(r["stock_mid"] or 0) + float(r["yearly_mid"] or 0)
            if amt <= 0:
                continue
            node = nodes.get(r["company"])
            if not node:
                continue
            c = node["country_en"]
            if c:
                pub_totals[c] += amt

    # 3. Participations privées en cours chiffrées reçues par pays (flows_companies.csv, kind == "investment")
    priv_totals = defaultdict(float)
    for fid, r in FLUX.items():
        if r["kind"] != "investment" or r["current"] != "True":
            continue
        amt = flux(fid)
        if amt <= 0:
            continue
        c = nodes[r["target"]]["country_en"]
        if c:
            priv_totals[c] += amt

    # 4. Pays actifs dans nodes.csv sans aucun flux chiffré en cours (ex. Russie bloquée par sanctions, Hongrie, Lettonie)
    priced_countries = {c for pair, _ in leading for c in pair} | set(pub_totals) | set(priv_totals)
    all_node_countries = {r["country_en"] for r in nodes.values() if r["country_en"]}
    unpriced_countries = sorted(all_node_countries - priced_countries)

    all_countries = priced_countries | set(unpriced_countries)
    places, french = geography(all_countries)

    arrows = [
        {
            "from": list(places[a]),
            "to": list(places[b]),
            "value": round(v, 1),
            "from_label": french.get(a, a),
            "to_label": french.get(b, b),
        }
        for (a, b), v in leading
    ]

    total_pub_bn = sum(pub_totals.values())
    total_priv_bn = sum(priv_totals.values())
    flow_countries = {c for pair, _ in leading for c in pair}
    seen_sym_labels = set()
    points = []
    for cat, totals in (("public", pub_totals), ("prive", priv_totals)):
        for c, v in sorted(totals.items(), key=lambda kv: -kv[1]):
            if v <= 0:
                continue
            lbl = "" if ((c in flow_countries and c != "Switzerland") or c in seen_sym_labels) else french.get(c, c)
            if lbl:
                seen_sym_labels.add(c)
            points.append({
                "lon": places[c][0],
                "lat": places[c][1],
                "value": round(v, 1),
                "label": lbl,
                "category": cat,
            })

    for c in unpriced_countries:
        points.append({
            "lon": places[c][0],
            "lat": places[c][1],
            "value": 0.5,
            "label": french.get(c, c) if c == "Russia" else "",
            "category": "non_publie",
        })

    with osh.temporary_folder() as tmpdir:
        tmp = Path(tmpdir)
        f_svg_path = tmp / "flows.svg"
        s_svg_path = tmp / "symbols.svg"

        make_flow_map(
            {
                **FRAME,
                "flows": arrows,
                "language": "fr",
                "labels": 16,
                "value_labels": 7,
                "max_width": 12,
                "title": "Achats transfrontaliers, argent public et participations privées dans l’IA",
                "subtitle": (
                    f"Flèches bleues : les {len(leading)} flux d’achats entre pays ({fr(total_flow_bn, 0)} Md$, 100 %). "
                    f"Cercles : {fr(total_pub_bn, 0)} Md$ publics, {fr(total_priv_bn, 0)} Md$ privés, et {len(unpriced_countries)} pays sans flux chiffré en cours."
                ),
                "caption": f"{STUDY_DATE} · LAMBERT AZIMUTALE · PÔLE NORD · DOES-AI-MONEY-GO-ROUND-IN-CIRCLES · NATURAL EARTH",
                "unit": "Md$",
            },
            out=f_svg_path,
            width=1280,
        )

        make_symbol_map(
            {
                **FRAME,
                "points": sorted(points, key=lambda p: -p["value"]),
                "categories": [
                    ["public", "#1b7858", "Argent public en cours"],
                    ["prive", "#d9822b", "Participations privées en cours"],
                    ["non_publie", "#7c7e83", "Flux non publiés / passés"],
                ],
                "language": "fr",
                "labels": 13,
                "max_radius": 38,
                "title": "Argent public et participations privées",
                "unit": "Md$",
            },
            out=s_svg_path,
            width=1280,
        )

        f_svg = f_svg_path.read_text(encoding="utf-8")
        s_svg = s_svg_path.read_text(encoding="utf-8")

    symbols_g = _extract_group(s_svg, "symbols")
    symbols_g = symbols_g.replace('<g id="symbols">', '<g id="symbols" opacity="0.72">', 1)
    labels_g = _extract_group(s_svg, "labels").replace('id="labels"', 'id="public-labels"', 1)
    sym_legend = _extract_group(s_svg, "legend").replace('<g id="legend">', '<g id="legend-public" transform="translate(150, 26)">', 1)

    merged = f_svg.replace('<g id="flows"', f"{symbols_g}\n  <g id=\"flows\"", 1)
    merged = merged.replace('<g id="legend"', f"{labels_g}\n  {sym_legend}\n  <g id=\"legend\"", 1)
    # Allonger légèrement le bas de la planche pour que la légende à trois lignes ne touche pas la pointe sud-américaine
    m_vb = re.search(r'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"', merged)
    if m_vb:
        w_vb, h_vb = float(m_vb.group(1)), float(m_vb.group(2))
        merged = merged.replace(m_vb.group(0), f'viewBox="0 0 {w_vb:g} {h_vb + 24:g}"', 1)
        merged = re.sub(r'(<svg [^>]*height=")(\d+(?:\.\d+)?)(")', lambda m: f"{m.group(1)}{float(m.group(2)) + 24:g}{m.group(3)}", merged, count=1)
        merged = re.sub(r'(<rect [^>]*width="1280"[^>]*height=")(\d+(?:\.\d+)?)(")', lambda m: f"{m.group(1)}{float(m.group(2)) + 24:g}{m.group(3)}", merged, count=1)
        merged = re.sub(r'(<g id="caption">.*?y=")(\d+(?:\.\d+)?)(")', lambda m: f"{m.group(1)}{float(m.group(2)) + 24:g}{m.group(3)}", merged, count=1, flags=re.DOTALL)
    merged = _enlarge_small_arrowheads(merged, min_len=9.0)
    out.write_text(merged, encoding="utf-8")
    osh.info(f"wrote {out} ({len(leading)} corridors, {len(points)} pays publics, total pub={total_pub_bn:.1f})")


if __name__ == "__main__":
    main()
