"""The two figures of the default cascade, in French and in English.

Run ``python -m csai.figcascade`` after ``python -m csai.cascade``. Writes ``figures/cascade/``:

- ``openai-{fr,en}``: when OpenAI stops paying, each company hit, the yearly revenue it loses and the share of draws
  in which it fails, at each roll-over level of the market, over one year;
- ``debt-{fr,en}``: the debt in default by scenario and roll-over level over one year, median and 5-95 % range of
  the draws, beside the debt of the lab that stops paying.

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

import pandas as pd

from .conventions import init_logging
from .i18n import tr
from .svg import (
    BLUE,
    INK,
    LAYER_COLOR,
    LIGHT,
    NEUTRAL,
    RED,
    RULE,
    RULE_SOFT,
    Svg,
    money_compact,
    save,
    width,
    wrap,
)

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "cascade"
OUT = ROOT / "figures" / "cascade"
# roll-over levels, as in csai.cascade: market open, half open, closed
REFI = (1.0, 0.5, 0.0)

# The titles, labels and notes of both figures, in French and in English, are the `cascade` section of i18n.yaml.
# Its keys for the roll-over levels of REFI, in the same order:
REFI_KEY = {1.0: "open", 0.5: "half", 0.0: "closed"}


def _n(x: float, lang: str, nd: int = 0) -> str:
    """Format a number in the convention of the language.

    Parameters
    ----------
    x : float
        The number.
    lang : str
        ``"fr"`` (a space between thousands, a decimal comma) or ``"en"`` (a comma between thousands, a decimal point).
    nd : int, optional
        The number of decimals. Default 0.

    Returns
    -------
    str
        The formatted number.
    """
    # French: a space between thousands and a decimal comma; English: a comma between thousands and a decimal point
    s = f"{x:,.{nd}f}".replace(",", " " if lang == "fr" else ",")
    return s.replace(".", ",") if lang == "fr" else s


def openai(lang: str) -> None:
    """Draw the figure of OpenAI's default: each company hit, its lost revenue and its share of draws in failure.

    Reads ``data/nodes.csv`` and ``results/cascade/firms.csv`` (scenario ``openai``, one-year horizon). A company is
    shown when it loses at least 0.5 billion US dollars a year or fails in at least 2 % of the draws at some roll-over
    level; rows are ordered by layer, then by decreasing lost revenue. The lost revenue is the highest of the three
    roll-over levels, drawn as a bar on a logarithmic axis from 0.1 to 100 billion US dollars a year; the share of draws
    in failure is a red dot per roll-over level, its area growing with the share. Writes
    ``figures/cascade/openai-{lang}``.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``, the language of the labels (``cascade`` texts of i18n.yaml).
    """
    t = lambda key, **fields: tr(f"cascade.{key}", lang, **fields)
    nodes = pd.read_csv(ROOT / "data" / "nodes.csv").set_index("id")
    f = pd.read_csv(RES / "firms.csv")
    # OpenAI stops paying, over one year
    f = f[(f["scenario"] == "openai") & (f["horizon_years"] == 1)]
    # share of draws in failure, one column per roll-over level; a company absent at a level counts 0
    wide = f.pivot_table(index="company", columns="refi", values="share_failed").fillna(0.0)
    base = f.sort_values("refi").drop_duplicates("company").set_index("company")   # the closed market's row
    # lost revenue: the highest of the three roll-over levels, billions of US dollars per year
    lost = f.groupby("company")["lost_revenue_mean_bn_per_year"].max()
    # show a company that loses at least 0.5 billion US dollars a year or fails in at least 2 % of the draws at some
    # level
    keep = [c for c in base.index if lost[c] >= 0.5 or wide.loc[c].max() >= 0.02]
    order = {"hardware": 0, "compute": 1, "models": 2, "uses": 3, "finance": 4}
    # by layer, from hardware to uses then finance, then by decreasing lost revenue
    keep.sort(key=lambda c: (order.get(base.loc[c, "layer"], 4), -lost[c]))
    # canvas in pixels: width, top of the first row, row height; the height follows the number of rows
    W, top, row_h = 1200, 168, 30
    H = top + len(keep) * row_h + 150
    s = Svg(W, H, t("a_title"), t("a_sub"), lang)
    s.text(40, 48, t("a_title"), size=26, bold=True)
    s.lines(40, 80, wrap(t("a_sub"), W - 80, 15), size=15, role="serif")
    # horizontal extent of the lost revenue axis, in pixels
    x0, x1 = 360, 780
    # axis from 10**-1 to 10**2: 0.1 to 100 billion US dollars a year, logarithmic; values outside are drawn at its ends
    lo, hi = -1.0, 2.0
    X = lambda v: x0 + (math.log10(min(max(v, 10 ** lo), 10 ** hi)) - lo) / (hi - lo) * (x1 - x0)
    # x position of the failure column of each roll-over level, in pixels
    cols = {r: 870 + i * 115 for i, r in enumerate(REFI)}
    y1 = top + len(keep) * row_h
    s.text(x0, top - 40, t("lost"), size=13.5, fill=NEUTRAL)
    s.text((cols[1.0] + cols[0.0]) / 2, top - 40, t("fail"), size=13.5, fill=NEUTRAL, anchor="middle")
    for r, cx in cols.items():
        s.text(cx, top - 14, t(f"refi.{REFI_KEY[r]}"), size=13.5, bold=True, anchor="middle")
    # gridline and label at each power of ten
    for k in range(int(lo), int(hi) + 1):
        v = 10.0 ** k
        s.line(X(v), top - 4, X(v), y1, stroke=RULE)
        s.text(X(v), y1 + 20, _n(v, lang, 1 if v < 1 else 0), size=13, role="mono", anchor="middle")
    for i, c in enumerate(keep):
        y = top + i * row_h
        cy = y + row_h / 2
        # light band on every other row, to read across
        if i % 2 == 0:
            s.rect(30, y, W - 60, row_h, fill=RULE_SOFT)
        lay = base.loc[c, "layer"]
        col = LAYER_COLOR.get(lay, NEUTRAL)
        s.rect(40, cy - 7, 6, 14, fill=col)
        # the company's label, without its parenthesis
        name = str(nodes["label"].get(c, c)).split(" (")[0]
        s.text(54, cy + 5, name, size=14.5, bold=True)
        # how the failure is tested; the YAML key writes the column's spaces as underscores
        tested = t("tested." + base.loc[c, "tested"].replace(" ", "_"))
        s.text(x0 - 12, cy + 5, tested, size=12, anchor="end", fill=NEUTRAL)
        v = float(lost[c])
        # bar of the lost revenue, with its value in billions of US dollars
        if v > 0:
            s.rect(x0, cy - 7, X(v) - x0, 14, fill=LIGHT[BLUE], stroke=BLUE, sw=0.8)
            s.text(X(v) + 6, cy + 5, _n(v, lang, 1), size=12.5, role="mono")
        for r, cx in cols.items():
            p = float(wide.loc[c, r]) if r in wide.columns else 0.0
            # dot whose area grows with the share; between 0.5 and 1 % the label reads "< 1 %"; below 0.5 %, a middle
            # dot stands for zero
            if p >= 0.005:
                s.circle(cx - 26, cy, 3 + 8 * math.sqrt(p), fill=RED, stroke=INK, sw=0.6)
                lab = f"{_n(100 * p, lang)} %" if p >= 0.01 else "< 1 %"
                s.text(cx - 10, cy + 5, lab, size=13, role="mono")
            else:
                s.text(cx - 10, cy + 5, "·", size=13, fill=NEUTRAL)
    ly = y1 + 56
    x = 40
    # legend: only the layers present in the figure
    shown = {base.loc[c, "layer"] for c in keep}
    for lay in ("hardware", "compute", "models", "uses", "finance"):
        if lay not in shown:
            continue
        lab = t(f"legend.{lay}")
        s.rect(x, ly - 12, 6, 14, fill=LAYER_COLOR[lay])
        s.text(x + 12, ly, lab, size=13.5)
        x += 30 + len(lab) * 8
    s.lines(40, ly + 32, wrap(t("a_note"), W - 80, 13), size=13, role="serif", fill=NEUTRAL)
    save(s, OUT / f"openai-{lang}")


def debt(lang: str) -> None:
    """Draw the figure of the debt in default, scenario by scenario, over one year.

    Reads ``results/cascade/scenarios.csv``. For each scenario and roll-over level, a bar gives the median of the draws
    of the mid debt in default, written left of the axis, and a whisker its 5 to 95 % range, whose high end is written
    beside it, in billions of US dollars on an axis that reaches the largest 95th percentile; the
    own debt of the lab that stops paying and the debt of the vehicles it alone repays (``csai.cascade.lab_vehicle_debt``,
    from the racks delivered at the last filing to those financed at the study date, ``started`` and ``to_date`` in
    ``guarantee_variants_scenarios.csv``) are written apart (not for ``openai_half``, where OpenAI does not fail). Writes
    ``figures/cascade/debt-{lang}``.

    Parameters
    ----------
    lang : str
        ``"fr"`` or ``"en"``, the language of the labels (``cascade`` texts of i18n.yaml).
    """
    t = lambda key, **fields: tr(f"cascade.{key}", lang, **fields)
    d = pd.read_csv(RES / "scenarios.csv")
    # one-year horizon only
    d = d[d["horizon_years"] == 1]
    gv = pd.read_csv(RES / "guarantee_variants_scenarios.csv")
    gv = gv[(gv["horizon_years"] == 1) & gv["rvg_reading"].isin(["started", "to_date"])]
    scen = ["openai", "anthropic", "both", "openai_half"]
    W, left, right, top = 1200, 200, 60, 140
    # height of a scenario block, in pixels: its title, three roll-over rows of 26 pixels, a gap
    block = 52 + 3 * 26 + 24
    H = top + len(scen) * block + 110
    s = Svg(W, H, t("b_title"), t("b_sub"), lang)
    s.text(40, 48, t("b_title"), size=26, bold=True)
    s.lines(40, 80, wrap(t("b_sub"), W - 80, 15), size=15, role="serif")
    # end of the axis, billions of US dollars: the multiple of 25 above the largest 95th percentile, so that no
    # whisker is cut at the end of the axis
    vmax = 25.0 * math.ceil(d[d["scenario"].isin(scen)]["debt_in_default_mid_p95"].max() / 25)
    X = lambda v: left + min(v, vmax) / vmax * (W - left - right)
    y1 = top + len(scen) * block
    for v in range(0, int(vmax) + 1, 25):
        for i in range(len(scen)):
            y = top + i * block
            s.line(X(v), y + 44, X(v), y + 60 + 2 * 26 + 14, stroke=RULE if v else INK)
        s.text(X(v), y1, _n(v, lang), size=13, role="mono", anchor="middle")
    s.text(W - right, y1 + 22, t("unit"), size=13, anchor="end", fill=NEUTRAL)
    for i, sc in enumerate(scen):
        y = top + i * block
        s.text(40, y + 14, t(f"scen.{sc}"), size=15.5, bold=True)
        # own debt of the lab that stops paying; OpenAI paying half does not fail, so none is shown
        if sc != "openai_half":
            own = float(d[d["scenario"] == sc]["debt_of_failed_labs_mid"].iloc[0])
            # debt of the vehicles the failed labs alone repay, the same in every draw: one amount, or the lowest and
            # the highest of the two readings where Anthropic stops paying
            veh = sorted({round(float(x), 1) for x in [*d[d["scenario"] == sc]["lab_vehicles_mid"],
                                                       *gv[gv["scenario"] == sc]["lab_vehicles_mid"]]})
            vx = money_compact(veh[0], lang) if len(veh) == 1 else t("range", lo=money_compact(veh[0], lang),
                                                                         hi=money_compact(veh[-1], lang))
            s.text(40, y + 34, t("own", x=money_compact(own, lang), v=vx), size=12.5, fill=NEUTRAL)
        for j, r in enumerate(REFI):
            row = d[(d["scenario"] == sc) & (d["refi"] == r)].iloc[0]
            cy = y + 60 + j * 26
            s.text(left - 48, cy + 5, t(f"refi.{REFI_KEY[r]}"), size=13, anchor="end")
            # mid debt in default: median bar, 5 to 95 % whisker across the draws
            p5, p50, p95 = row["debt_in_default_mid_p5"], row["debt_in_default_mid_p50"], row["debt_in_default_mid_p95"]
            s.text(left - 10, cy + 5, _n(p50, lang), size=13, role="mono", anchor="end")
            s.rect(left, cy - 7, X(p50) - left, 14, fill=LIGHT[RED], stroke=RED, sw=0.8)
            # whisker only when the range is not empty
            if p95 > p5:
                s.line(X(p5), cy, X(p95), cy, stroke=INK, sw=1.2)
                s.line(X(p5), cy - 5, X(p5), cy + 5, stroke=INK, sw=1.2)
                s.line(X(p95), cy - 5, X(p95), cy + 5, stroke=INK, sw=1.2)
                # the 95th percentile at the end of the whisker, moved past a grid line it would sit on
                lx, lw = X(p95) + 8, width(_n(p95, lang), 13, "mono")
                lx = max([lx, *(X(v) + 5 for v in range(0, int(vmax) + 1, 25) if lx - 3 < X(v) < lx + lw + 3)])
                s.text(lx, cy + 5, _n(p95, lang), size=13, role="mono", fill=NEUTRAL)
    s.lines(40, y1 + 44, wrap(t("b_note"), W - 80, 13), size=13, role="serif", fill=NEUTRAL)
    save(s, OUT / f"debt-{lang}")


def main() -> None:
    """Draw both figures of the cascade, in French and in English."""
    for lang in ("fr", "en"):
        openai(lang)
        debt(lang)


if __name__ == "__main__":
    init_logging()
    main()
