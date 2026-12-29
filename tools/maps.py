"""Draw two bilingual census maps with the local sprezzature-maps checkout."""

from __future__ import annotations

import argparse
import json
import shlex
from collections import Counter
from datetime import date
from pathlib import Path

import os_helper as osh
import pandas as pd
from sprezzature_maps import make_flow_map, make_symbol_map

from csai.measures import in_system, value

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "maps"
DATA = ROOT / "data"
# Keep the southernmost census anchors in view and turn the Arctic toward the main trade corridors.
FRAME = {
    "bbox": [-180, -49, 180, 90],
    "projection": {"name": "Lambert azimuthal equal-area", "center": [-25, 90]},
}
FLOW_COUNT = 12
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
    "USA": "États-Unis",
    "Vietnam": "Viêt Nam",
}
# Use representative country anchors where adjacent symbols would cover each other.
# These identify countries on a world map. Headquarters counts share one circle per country.
ANCHORS = {"USA": (-99, 40), "CAN": (-106, 57), "CHN": (108, 35), "JPN": (142, 40)}


def geography(maps_root: Path, countries: set[str]) -> tuple[dict, dict]:
    """Use the map checkout's ISO registry and Natural Earth capital points."""
    geo = maps_root / "assets" / "geo"
    registry = json.loads((geo / "iso3166-1.json").read_text(encoding="utf-8"))["countries"]
    iso = {row["name"]: row["alpha_3"] for row in registry} | ALIASES
    cities = json.loads((geo / "cities-50m.json").read_text(encoding="utf-8"))["cities"]
    french = json.loads((geo / "names-fr.json").read_text(encoding="utf-8"))["countries"] | FRENCH_NAMES
    places = {}
    for city in sorted(cities, key=lambda city: (city["c"], city["p"]), reverse=True):
        places.setdefault(city["y"], (city["o"], city["a"]))
    places.update(ANCHORS)
    missing = sorted(name for name in countries if iso.get(name) not in places)
    if missing:
        raise ValueError(f"Countries without map coordinates: {', '.join(missing)}")
    return {name: places[iso[name]] for name in countries}, french


def exports(path: Path) -> None:
    for fmt in ("png", "pdf"):
        osh.system(shlex.join(["rsvg-convert", "-f", fmt, "-o", str(path.with_suffix(f".{fmt}")), str(path)]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("maps_root", type=Path, help="Path to the sprezzature-maps checkout")
    parser.add_argument("snapshot", type=date.fromisoformat, help="Census snapshot date (YYYY-MM-DD)")
    args = parser.parse_args()
    nodes = pd.read_csv(DATA / "nodes.csv").set_index("id")
    flows = pd.read_csv(DATA / "flows_companies.csv")
    counts = Counter(nodes.country_en)
    places, french = geography(args.maps_root.expanduser(), set(counts))

    purchases = flows.loc[flows.current & flows.kind.eq("purchase") & in_system(flows)]
    cross = purchases.assign(
        payer=purchases.source.map(nodes.country_en),
        payee=purchases.target.map(nodes.country_en),
        amount=value(purchases),
    )
    cross = cross.loc[cross.payer.ne(cross.payee) & cross.amount.gt(0)]
    totals = cross.groupby(["payer", "payee"], sort=True).amount.sum().sort_values(ascending=False, kind="stable")
    leading = totals.head(FLOW_COUNT)
    share = 100 * leading.sum() / totals.sum()

    osh.make_directory(OUT)
    for lang in ("en", "fr"):
        is_fr = lang == "fr"
        projection_label = "LAMBERT AZIMUTALE · PÔLE NORD" if is_fr else "LAMBERT AZIMUTHAL · NORTH POLE"
        node_count = f"{len(nodes):,}".replace(",", " ") if is_fr else f"{len(nodes):,}"
        labels = {name: french.get(name, name) if is_fr else name for name in counts}
        points = [{"lon": places[name][0], "lat": places[name][1], "value": count, "label": labels[name]}
                  for name, count in sorted(counts.items())]
        company_map = OUT / f"companies-{lang}.svg"
        make_symbol_map({
            **FRAME, "points": points, "language": lang, "labels": 10, "max_radius": 41,
            "title": "Les entreprises et fonds du recensement" if is_fr else "Companies and funds in the census",
            "subtitle": (f"{node_count} nœuds dans {len(counts)} pays. La surface suit le nombre de sièges."
                         if is_fr else f"{node_count} nodes across {len(counts)} countries. Circle area follows the headquarters count."),
            "caption": f"{args.snapshot} · {projection_label} · DATA/NODES.CSV · NATURAL EARTH · CC BY 4.0",
            "unit": "nœuds" if is_fr else "nodes",
        }, out=company_map, width=1280)
        exports(company_map)

        arrows = [{"from": list(places[a]), "to": list(places[b]), "value": amount,
                   "from_label": labels[a], "to_label": labels[b]} for (a, b), amount in leading.items()]
        flow_map = OUT / f"purchase-flows-{lang}.svg"
        make_flow_map({
            **FRAME, "flows": arrows, "language": lang, "labels": 10, "value_labels": 4, "max_width": 12,
            "title": "Les principaux achats d’IA entre pays" if is_fr else "The largest AI purchases between countries",
            "subtitle": (f"{len(leading)} directions, soit {share:.0f} % des achats transfrontaliers chiffrés. Du payeur au payé."
                         if is_fr else
                         f"{len(leading)} directions account for {share:.0f}% of priced cross-border purchases. From payer to payee."),
            "caption": f"{args.snapshot} · {projection_label} · DATA/FLOWS_COMPANIES.CSV · NATURAL EARTH · CC BY 4.0",
            "unit": "G$" if is_fr else "$B",
            # amounts written 148G$ in French and $148B in English, as in the house figures
            "value_prefix": "" if is_fr else "$", "value_suffix": "G$" if is_fr else "B",
        }, out=flow_map, width=1280)
        exports(flow_map)


if __name__ == "__main__":
    from csai.conventions import init_logging
    init_logging()
    main()
