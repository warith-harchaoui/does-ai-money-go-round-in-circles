"""Draw two extra census charts in French and English using sprezzature-figures.

Writes to ``figures/extra/``:
- ``evidence-by-zone-{fr,en}.{svg,png,pdf}``: current company flows by region and proof quality.
- ``concentration-pareto-{fr,en}.{svg,png,pdf}``: top 12 current flows (central one-year reading) and cumulative share.
"""
from __future__ import annotations

import argparse
import os
import shlex
import sys
from pathlib import Path

import os_helper as osh
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "extra"
sys.path.insert(0, str(ROOT / "src"))
from csai.conventions import CURRENT, REGIONS, STUDY_DATE, init_logging

DEFAULT_DATE = STUDY_DATE
from csai.figures import name
from csai.measures import value


def exports(svg: Path) -> None:
    """Export SVG to PDF and PNG via rsvg-convert."""
    osh.system(shlex.join(["rsvg-convert", "-f", "pdf", "-o", str(svg.with_suffix(".pdf")), str(svg)]))
    osh.system(shlex.join(["rsvg-convert", "-z", "2", "-f", "png", "-o", str(svg.with_suffix(".png")), str(svg)]))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("figures_root", nargs="?", default=os.path.expanduser("~/sprezzature-figures"))
    p.add_argument("snapshot", nargs="?", default=DEFAULT_DATE)
    args = p.parse_args()

    sys.path.insert(0, args.figures_root)
    from sprezzature_figures import make_figure  # type: ignore

    nodes = pd.read_csv(ROOT / "data" / "nodes.csv")
    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    cur = fc[fc["status"].isin(CURRENT)].copy()
    cur["v_mid"] = value(cur, "mid", 1)

    nd = nodes.set_index("id")

    # 1. Evidence quality by region (top 7 regions by current flow count, rest grouped)
    reg_counts = cur["target_region"].value_counts()
    top_regs = list(reg_counts.head(7).index)
    cur["zone"] = cur["target_region"].where(cur["target_region"].isin(top_regs), "autres")

    region_fr = {
        "usa": "États-Unis", "chine": "Chine", "europe": "Europe", "taiwan": "Taïwan",
        "coree": "Corée du Sud", "japon": "Japon", "canada": "Canada",
        "singapour": "Singapour", "autres": "Autres",
    }
    region_en = {**REGIONS, "autres": "Others"}

    proof_fr = {"reported": "Publié sur source", "estimated": "Estimé", "undisclosed": "Non communiqué"}
    proof_en = {"reported": "Reported", "estimated": "Estimated", "undisclosed": "Undisclosed"}

    # 2. Top 12 current flows (H1 central reading)
    top12 = cur.sort_values("v_mid", ascending=False).head(12).copy()

    osh.make_directory(OUT)
    for lang in ("en", "fr"):
        is_fr = lang == "fr"
        # Stacked bar: proof share (%) per zone
        rows_ev = []
        for z in top_regs + (["autres"] if (cur["zone"] == "autres").any() else []):
            sub = cur[cur["zone"] == z]
            tot = len(sub) or 1
            z_lbl = (region_fr if is_fr else region_en).get(z, z)
            for pf in ("reported", "estimated", "undisclosed"):
                cnt = int((sub["proof"] == pf).sum())
                rows_ev.append({
                    "quarter": z_lbl,
                    "type": (proof_fr if is_fr else proof_en)[pf],
                    "share": round(100.0 * cnt / tot, 1),
                })

        ev_svg = OUT / f"evidence-by-zone-{lang}.svg"
        make_figure(
            "stacked-bar",
            rows_ev,
            out=ev_svg,
            language=lang,
            title=("Qualité de la preuve par zone de la cible" if is_fr else "Evidence quality by target region"),
            subtitle=("Part des flux en cours (%) selon le mode de chiffrage : publié, estimé ou non communiqué."
                      if is_fr else "Share of current company flows (%) by pricing proof: reported, estimated or undisclosed."),
            source=f"{args.snapshot} · DATA/FLOWS_COMPANIES.CSV · CC BY 4.0",
            # the ticks carry their « % », an axis title would repeat it
            y_axis_title="",
            # one bar per zone, its name on the left: « Corée du Sud » and « Canada » touched under columns
            horizontal=True,
        )
        exports(ev_svg)

        # Top 10 flows (clean labels, no x_label)
        rows_p = []
        for _, r in top12.head(10).iterrows():
            # the names the house figures print, in the figure's language (« Groupe Musk », « Musk group »)
            src_name = name(r["source"], lang, nd).split(" (")[0]
            tgt_name = name(r["target"], lang, nd).split(" (")[0]
            rows_p.append({
                "region": f"{src_name} → {tgt_name}",
                "value": round(float(r["v_mid"]), 1),
            })

        p_svg = OUT / f"concentration-top12-{lang}.svg"
        make_figure(
            "bar",
            rows_p,
            out=p_svg,
            language=lang,
            title=("Les 10 plus grands flux d’IA" if is_fr else "Top 10 AI flows"),
            subtitle=("Lecture centrale sur un an (G$) des 10 plus grands flux en cours."
                      if is_fr else "Central one-year reading ($B) of the 10 largest current flows."),
            source=f"{args.snapshot} · DATA/FLOWS_COMPANIES.CSV · CC BY 4.0",
            x_label="",
            y_label="",
            # each bar carries its amount, written $148B in English and 148G$ in French
            value_prefix="" if is_fr else "$",
            value_suffix="G$" if is_fr else "B",
            # one bar per row, its name on the left: ten long « payer → payee » names do not fit under the bars
            orientation="horizontal",
        )
        exports(p_svg)


if __name__ == "__main__":
    init_logging()
    main()
