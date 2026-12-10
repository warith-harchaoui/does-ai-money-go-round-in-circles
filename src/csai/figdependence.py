"""The two figures of the dependence ratio, in French and in English.

Run ``python -m csai.figdependence`` after ``python -m csai.dependence``. Writes ``figures/dependence/``:

- ``ratios-{fr,en}``: one dot per relation and direction, its median ratio on a logarithmic axis, by stage;
- ``stress-{fr,en}``: the four scenarios of the stress test, survival and recovery on a logarithmic axis in days.

Author
------
Warith Harchaoui <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith Harchaoui"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import math
from pathlib import Path

import numpy as np
import pandas as pd

from .svg import BLUE, INK, LIGHT, NEUTRAL, ORANGE, RED, RULE, RULE_SOFT, GREEN, Svg, save, wrap

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "dependence"
OUT = ROOT / "figures" / "dependence"

# stages from the bottom of the chain (lithography) to the top (applications), in the order of the rows
STAGES = ["lithography", "foundry", "memory", "chip_design", "systems", "datacenter_host", "cloud", "model",
          "data_services", "application"]
STAGE_NAME = {
    "fr": {"lithography": "lithographie", "foundry": "fonderie", "memory": "mémoire", "chip_design": "puces",
           "systems": "serveurs et réseau", "datacenter_host": "hébergeurs", "cloud": "cloud", "model": "modèles",
           "data_services": "données", "application": "applications"},
    "en": {"lithography": "lithography", "foundry": "foundry", "memory": "memory", "chip_design": "chips",
           "systems": "servers and network", "datacenter_host": "data-center hosts", "cloud": "cloud",
           "model": "models", "data_services": "data", "application": "applications"},
}
# titles, labels and notes of both figures, in French and in English
T = {
    "fr": dict(
        r_title="Le ratio de dépendance, relation par relation",
        r_sub="Temps de rétablissement divisé par temps de survie (médiane des tirages), échelle logarithmique ; "
              "plus il est bas, mieux c'est",
        buyer="l'acheteur dépend de son vendeur", seller="le vendeur dépend de son client",
        r_note="Chaque point est une relation d'achat en cours du relevé, regroupée par l'étape du vendeur. "
               "Les deux durées sont en jours ; huit vendeurs ont une survie tirée de leurs comptes, "
               "trésorerie et carnet de commandes exprimés en mois.",
        s_title="Le test de résistance de Simchi-Levi, quatre scénarios",
        s_sub="Temps de survie et temps de rétablissement des dépendants touchés, en jours (médianes, "
              "étendue entre dépendants), échelle logarithmique",
        surv="temps de survie", rec="temps de rétablissement", gap="privation",
        s_note="Un dépendant est exposé quand son temps de rétablissement dépasse son temps de survie "
               "(D. et E. Simchi-Levi, 2020).",
        exposed="exposés", rel="relations coupées",
        scen={"openai_default": "OpenAI cesse de payer", "tsmc_halt": "TSMC s'arrête",
              "asml_refused": "licence ASML refusée", "us_cloud_cut_eu": "cloud américain coupé pour l'Europe"},
        days={1: "1 jour", 7: "1 semaine", 30: "1 mois", 365: "1 an", 3650: "10 ans"},
    ),
    "en": dict(
        r_title="The dependence ratio, relation by relation",
        r_sub="Recovery time divided by survival time (median of the draws), logarithmic scale; the lower, the better",
        buyer="the buyer depends on its seller", seller="the seller depends on its client",
        r_note="Each dot is a current purchase relation of the dataset, grouped by the seller's stage. "
               "Both durations are in days; eight sellers have a survival read from their accounts, "
               "cash and backlog expressed in months.",
        s_title="The Simchi-Levi stress test, four scenarios",
        s_sub="Survival and recovery times of the dependants hit, in days (medians, range across dependants), "
              "logarithmic scale",
        surv="survival time", rec="recovery time", gap="deprivation",
        s_note="A dependant is exposed when its recovery time exceeds its survival time "
               "(D. and E. Simchi-Levi, 2020).",
        exposed="exposed", rel="relations cut",
        scen={"openai_default": "OpenAI stops paying", "tsmc_halt": "TSMC stops",
              "asml_refused": "ASML license refused", "us_cloud_cut_eu": "US cloud cut for Europe"},
        days={1: "1 day", 7: "1 week", 30: "1 month", 365: "1 year", 3650: "10 years"},
    ),
}


def _num(x: float, lang: str) -> str:
    """Format a number in its shortest form, with a decimal comma in French.

    Parameters
    ----------
    x : float
        The number.
    lang : str
        ``"fr"`` (decimal comma) or ``"en"`` (decimal point).

    Returns
    -------
    str
        The formatted number.
    """
    # shortest form of the number, then a decimal comma in French
    s = f"{x:g}"
    return s.replace(".", ",") if lang == "fr" else s


def ratios(lang: str) -> None:
    """Draw the figure of the dependence ratios: one dot per relation and direction, by stage of the seller.

    Reads ``results/dependence/ratios_by_relation.csv``. Each dot is the median ratio of one relation and direction, on
    a logarithmic axis from 0.1 to 1000 (values outside are clipped to the axis); blue dots above the stage line for the
    buyer's dependence, orange dots below for the seller's, with a small fixed-seed vertical jitter, and a black tick at
    the median of each group. Writes ``figures/dependence/ratios-{lang}``.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``, the language of the labels (a key of ``T``).
    """
    d = pd.read_csv(RES / "ratios_by_relation.csv")
    t = T[lang]
    W, left, right, top = 1200, 230, 40, 118
    row_h, n = 46, len(STAGES)
    H = top + n * row_h + 150
    s = Svg(W, H, t["r_title"], t["r_sub"], lang)
    s.text(40, 48, t["r_title"], size=26, bold=True)
    s.lines(40, 80, wrap(t["r_sub"], W - 80, 15), size=15, role="serif")
    # ratio axis from 0.1 to 1000, logarithmic; the line at 1 (recovery equals survival) is drawn darker
    lo, hi = -1.0, 3.0
    X = lambda v: left + (math.log10(v) - lo) / (hi - lo) * (W - left - right)  # noqa: E731
    y0, y1 = top, top + n * row_h
    for k in range(int(lo), int(hi) + 1):
        v = 10.0 ** k
        s.line(X(v), y0 - 6, X(v), y1, stroke=RULE if k else INK, sw=1.0 if k else 1.4)
        s.text(X(v), y1 + 22, _num(v, lang), size=14, role="mono", anchor="middle")
    # fixed seed for the vertical jitter of the dots, so the figure is the same on every run
    rng = np.random.default_rng(7)
    for i, st in enumerate(STAGES):
        cy = top + i * row_h + row_h / 2
        if i % 2 == 0:
            s.rect(left, top + i * row_h, W - left - right, row_h, fill=RULE_SOFT)
        s.text(left - 14, cy + 5, STAGE_NAME[lang][st], size=15, anchor="end")
        # buyer dots 9 pixels above the stage line, seller dots 9 below; values outside the axis are drawn at its ends
        for direction, col, dy in (("seller_on_client", ORANGE, 9), ("buyer_on_seller", BLUE, -9)):
            v = d[(d["stage"] == st) & (d["direction"] == direction)]["ratio_p50"].clip(10 ** lo, 10 ** hi)
            for val in v:
                s.circle(X(val), cy + dy + rng.uniform(-5, 5), 3.6, fill=LIGHT[col], stroke=col, sw=1.0)
            if len(v):
                # black tick at the median of the group
                m = X(float(np.median(v)))
                s.line(m, cy + dy - 9, m, cy + dy + 9, stroke=INK, sw=2.2)
    ly = y1 + 62
    x = left
    for lab, col in ((t["buyer"], BLUE), (t["seller"], ORANGE)):
        s.circle(x + 6, ly - 5, 5, fill=LIGHT[col], stroke=col, sw=1.2)
        s.text(x + 18, ly, lab, size=14)
        x += 30 + len(lab) * 7.6
    s.line(x + 6, ly - 13, x + 6, ly + 3, stroke=INK, sw=2.2)
    s.text(x + 16, ly, "médiane" if lang == "fr" else "median", size=14)
    s.lines(40, ly + 36, wrap(t["r_note"], W - 80, 13.5), size=13.5, role="serif", fill=NEUTRAL)
    save(s, OUT / f"ratios-{lang}")


def stress(lang: str) -> None:
    """Draw the figure of the stress test: survival and recovery of the dependants hit, for each of the four scenarios.

    Reads ``results/dependence/stress_relations.csv`` and ``stress_test.csv``. For each scenario, a green band spans the
    median survival times of its dependants and a red band their median recovery times, in days on a logarithmic axis
    from 1 day to 100 years; a green and a red dot mark the median of each, joined by a dashed line (the deprivation)
    when recovery takes longer. Writes ``figures/dependence/stress-{lang}``.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``, the language of the labels (a key of ``T``).
    """
    rel = pd.read_csv(RES / "stress_relations.csv")
    st = pd.read_csv(RES / "stress_test.csv")
    t = T[lang]
    W, left, right, top = 1200, 330, 50, 122
    row_h = 92
    H = top + 4 * row_h + 150
    s = Svg(W, H, t["s_title"], t["s_sub"], lang)
    s.text(40, 48, t["s_title"], size=26, bold=True)
    s.lines(40, 80, wrap(t["s_sub"], W - 80, 15), size=15, role="serif")
    # axis from 1 day to 36,500 days (100 years), logarithmic; a duration below one day is drawn at one day
    lo, hi = 0.0, math.log10(36500)
    X = lambda v: left + (math.log10(max(v, 1)) - lo) / (hi - lo) * (W - left - right)  # noqa: E731
    y1 = top + 4 * row_h
    for v, lab in t["days"].items():
        s.line(X(v), top - 6, X(v), y1, stroke=RULE)
        s.text(X(v), y1 + 22, lab, size=14, anchor="middle")
    for i, row in enumerate(st.itertuples(index=False)):
        cy = top + i * row_h + row_h / 2
        if i % 2 == 0:
            s.rect(left, top + i * row_h, W - left - right, row_h, fill=RULE_SOFT)
        s.text(left - 14, cy - 6, t["scen"][row.scenario], size=15, bold=True, anchor="end")
        s.text(left - 14, cy + 14, f"{row.exposed_p50} {t['exposed']} / {row.relations_cut} {t['rel']}",
               size=13.5, anchor="end", fill=NEUTRAL)
        r = rel[rel["scenario"] == row.scenario]
        ts, tr = r["t_survival_p50_days"], r["t_recovery_p50_days"]
        # bands: the spread of the median survival (green, above) and of the median recovery (red, below) across the
        # dependants, in days
        for vals, col, dy in ((ts, GREEN, -12), (tr, RED, 12)):
            s.line(X(vals.min()), cy + dy, X(vals.max()), cy + dy, stroke=col, sw=7, extra='stroke-linecap="round" opacity="0.35"')
        ms, mr = float(ts.median()), float(tr.median())
        # dashed line for the deprivation, when the median recovery takes longer than the median survival
        if mr > ms:
            s.line(X(ms), cy, X(mr), cy, stroke=INK, sw=1.2, dash="4 3")
        s.circle(X(ms), cy - 12, 7, fill=GREEN, stroke=INK, sw=1.0)
        s.circle(X(mr), cy + 12, 7, fill=RED, stroke=INK, sw=1.0)
    ly = y1 + 62
    x = left
    for lab, col in ((t["surv"], GREEN), (t["rec"], RED)):
        s.circle(x + 6, ly - 5, 6, fill=col, stroke=INK, sw=1.0)
        s.text(x + 18, ly, lab, size=14)
        x += 40 + len(lab) * 7.6
    s.line(x, ly - 5, x + 34, ly - 5, stroke=INK, sw=1.2, dash="4 3")
    s.text(x + 42, ly, t["gap"], size=14)
    s.lines(40, ly + 36, wrap(t["s_note"], W - 80, 13.5), size=13.5, role="serif", fill=NEUTRAL)
    save(s, OUT / f"stress-{lang}")


def main() -> None:
    """Draw both figures of the dependence ratio, in French and in English."""
    for lang in ("fr", "en"):
        ratios(lang)
        stress(lang)


if __name__ == "__main__":
    main()
