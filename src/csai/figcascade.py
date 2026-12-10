"""The two figures of the default cascade, in French and in English.

Run ``python -m csai.figcascade`` after ``python -m csai.cascade``. Writes ``figures/cascade/``:

- ``openai-{fr,en}``: when OpenAI stops paying, each company hit, the yearly revenue it loses and the share of draws
  in which it fails, at each roll-over level of the market, over one year;
- ``debt-{fr,en}``: the debt in default by scenario and roll-over level over one year, median and 5-95 % range of
  the draws, beside the debt of the lab that stops paying.

Author
------
Warith HARCHAOUI <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith HARCHAOUI"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import math
from pathlib import Path

import pandas as pd

from .svg import BLUE, INK, LAYER_COLOR, LIGHT, NEUTRAL, RED, RULE, RULE_SOFT, Svg, save, wrap

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results" / "cascade"
OUT = ROOT / "figures" / "cascade"
REFI = (1.0, 0.5, 0.0)

T = {
    "fr": dict(
        a_title="Quand OpenAI cesse de payer",
        a_sub="Recettes annuelles perdues par chaque entreprise touchée, et part des tirages où elle fait défaut "
              "dans l'année, selon la part des échéances de dette que le marché accepte de refinancer",
        lost="recettes perdues, Md$ par an (échelle logarithmique)", fail="défaut dans l'année",
        refi={1.0: "marché ouvert", 0.5: "à moitié", 0.0: "fermé"},
        tested={"accounts": "comptes publiés", "concentration rule": "règle de concentration",
                "not tested": "non testée"},
        a_note="Recettes perdues : la part annuelle des promesses d'achat des clients défaillants, surtout des "
               "commandes futures, au plus fort des trois niveaux de marché (au second tour, seul un marché fermé fait "
               "tomber les clients des hébergeurs). Défaut : la trésorerie, les titres liquides et le flux de trésorerie d'exploitation ne couvrent plus, "
               "sur l'année, la marge perdue, les achats promis pour servir le client défaillant, la dette échue que "
               "le marché ne refinance pas et les garanties appelées. Une entreprise sans comptes publiés est en "
               "défaut quand les clients défaillants tiennent au moins la moitié de ses promesses reçues. "
               "Mille tirages, graine aléatoire fixe.",
        b_title="La dette en défaut, scénario par scénario",
        b_sub="Dette des entreprises que le choc fait tomber dans l'année, Md$, médiane des tirages et étendue de 5 à "
              "95 % ; la dette propre du laboratoire défaillant est donnée à part",
        scen={"openai": "OpenAI cesse de payer", "anthropic": "Anthropic cesse de payer",
              "both": "les deux cessent de payer", "openai_half": "OpenAI paie la moitié"},
        own="dette propre du laboratoire défaillant : {x} Md$",
        b_note="Lecture centrale de la base de la dette (dette directe et dette émise depuis septembre 2025, au montant "
               "annoncé). Les porteurs de la plus grande part de cette dette ne sont pas publiés.",
        unit="Md$",
    ),
    "en": dict(
        a_title="When OpenAI stops paying",
        a_sub="Yearly revenue lost by each company hit, and share of draws in which it fails within the year, by "
              "the share of the debt falling due that the market agrees to roll over",
        lost="revenue lost, $bn a year (logarithmic scale)", fail="failure within the year",
        refi={1.0: "market open", 0.5: "half open", 0.0: "closed"},
        tested={"accounts": "published accounts", "concentration rule": "concentration rule",
                "not tested": "not tested"},
        a_note="Revenue lost: the yearly part of the failed clients' purchase promises, mostly future orders, at the "
               "highest of the three market levels (in the second round, only a closed market brings down the hosts' "
               "clients). Failure: cash, liquid securities and operating cash flow no longer cover, over the year, the margin "
               "lost, the purchases promised to serve the failed client, the debt falling due that the market does "
               "not roll over and the guarantees called. A company without published accounts fails when the failed "
               "clients hold at least half of the promises it receives. A thousand draws, fixed random seed.",
        b_title="The debt in default, scenario by scenario",
        b_sub="Debt of the companies the shock brings down within the year, $bn, median of the draws and 5 to 95 % "
              "range; the failing lab's own debt is given apart",
        scen={"openai": "OpenAI stops paying", "anthropic": "Anthropic stops paying",
              "both": "both stop paying", "openai_half": "OpenAI pays half"},
        own="failing lab's own debt: ${x} bn",
        b_note="Central reading of the debt base (direct debt and debt issued since September 2025, at the headline "
               "amount). The holders of most of this debt are not published.",
        unit="$bn",
    ),
}


def _n(x: float, lang: str, nd: int = 0) -> str:
    s = f"{x:,.{nd}f}".replace(",", " " if lang == "fr" else ",")
    return s.replace(".", ",") if lang == "fr" else s


def openai(lang: str) -> None:
    t = T[lang]
    nodes = pd.read_csv(ROOT / "data" / "nodes.csv").set_index("id")
    f = pd.read_csv(RES / "firms.csv")
    f = f[(f["scenario"] == "openai") & (f["horizon_years"] == 1)]
    wide = f.pivot_table(index="company", columns="refi", values="share_failed").fillna(0.0)
    base = f.sort_values("refi").drop_duplicates("company").set_index("company")   # the closed market's row
    lost = f.groupby("company")["lost_revenue_mean_bn_per_year"].max()
    keep = [c for c in base.index if lost[c] >= 0.5 or wide.loc[c].max() >= 0.02]
    order = {"hardware": 0, "compute": 1, "models": 2, "uses": 3}
    keep.sort(key=lambda c: (order.get(base.loc[c, "layer"], 4), -lost[c]))
    W, top, row_h = 1200, 168, 30
    H = top + len(keep) * row_h + 150
    s = Svg(W, H, t["a_title"], t["a_sub"], lang)
    s.text(40, 48, t["a_title"], size=26, bold=True)
    s.lines(40, 80, wrap(t["a_sub"], W - 80, 15), size=15, role="serif")
    x0, x1 = 360, 780
    lo, hi = -1.0, 2.0
    X = lambda v: x0 + (math.log10(min(max(v, 10 ** lo), 10 ** hi)) - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    cols = {r: 870 + i * 115 for i, r in enumerate(REFI)}
    y1 = top + len(keep) * row_h
    s.text(x0, top - 40, t["lost"], size=13.5, fill=NEUTRAL)
    s.text((cols[1.0] + cols[0.0]) / 2, top - 40, t["fail"], size=13.5, fill=NEUTRAL, anchor="middle")
    for r, cx in cols.items():
        s.text(cx, top - 14, t["refi"][r], size=13.5, bold=True, anchor="middle")
    for k in range(int(lo), int(hi) + 1):
        v = 10.0 ** k
        s.line(X(v), top - 4, X(v), y1, stroke=RULE)
        s.text(X(v), y1 + 20, _n(v, lang, 1 if v < 1 else 0), size=13, role="mono", anchor="middle")
    for i, c in enumerate(keep):
        y = top + i * row_h
        cy = y + row_h / 2
        if i % 2 == 0:
            s.rect(30, y, W - 60, row_h, fill=RULE_SOFT)
        lay = base.loc[c, "layer"]
        col = LAYER_COLOR.get(lay, NEUTRAL)
        s.rect(40, cy - 7, 6, 14, fill=col)
        name = str(nodes["label"].get(c, c)).split(" (")[0]
        s.text(54, cy + 5, name, size=14.5, bold=True)
        s.text(x0 - 12, cy + 5, t["tested"][base.loc[c, "tested"]], size=12, anchor="end", fill=NEUTRAL)
        v = float(lost[c])
        if v > 0:
            s.rect(x0, cy - 7, X(v) - x0, 14, fill=LIGHT[BLUE], stroke=BLUE, sw=0.8)
            s.text(X(v) + 6, cy + 5, _n(v, lang, 1), size=12.5, role="mono")
        for r, cx in cols.items():
            p = float(wide.loc[c, r]) if r in wide.columns else 0.0
            if p >= 0.005:
                s.circle(cx - 26, cy, 3 + 8 * math.sqrt(p), fill=RED, stroke=INK, sw=0.6)
                lab = f"{_n(100 * p, lang)} %" if p >= 0.01 else "< 1 %"
                s.text(cx - 10, cy + 5, lab, size=13, role="mono")
            else:
                s.text(cx - 10, cy + 5, "·", size=13, fill=NEUTRAL)
    ly = y1 + 56
    x = 40
    shown = {base.loc[c, "layer"] for c in keep}
    for lay, lab in (("hardware", "matériel" if lang == "fr" else "hardware"),
                     ("compute", "calcul" if lang == "fr" else "compute"),
                     ("uses", "usages" if lang == "fr" else "uses")):
        if lay not in shown:
            continue
        s.rect(x, ly - 12, 6, 14, fill=LAYER_COLOR[lay])
        s.text(x + 12, ly, lab, size=13.5)
        x += 30 + len(lab) * 8
    s.lines(40, ly + 32, wrap(t["a_note"], W - 80, 13), size=13, role="serif", fill=NEUTRAL)
    save(s, OUT / f"openai-{lang}")


def debt(lang: str) -> None:
    t = T[lang]
    d = pd.read_csv(RES / "scenarios.csv")
    d = d[d["horizon_years"] == 1]
    scen = ["openai", "anthropic", "both", "openai_half"]
    W, left, right, top = 1200, 200, 60, 140
    block = 52 + 3 * 26 + 24
    H = top + len(scen) * block + 110
    s = Svg(W, H, t["b_title"], t["b_sub"], lang)
    s.text(40, 48, t["b_title"], size=26, bold=True)
    s.lines(40, 80, wrap(t["b_sub"], W - 80, 15), size=15, role="serif")
    vmax = 125.0
    X = lambda v: left + min(v, vmax) / vmax * (W - left - right)  # noqa: E731
    y1 = top + len(scen) * block
    for v in range(0, int(vmax) + 1, 25):
        for i in range(len(scen)):
            y = top + i * block
            s.line(X(v), y + 44, X(v), y + 60 + 2 * 26 + 14, stroke=RULE if v else INK)
        s.text(X(v), y1, _n(v, lang), size=13, role="mono", anchor="middle")
    s.text(W - right, y1 + 22, t["unit"], size=13, anchor="end", fill=NEUTRAL)
    for i, sc in enumerate(scen):
        y = top + i * block
        s.text(40, y + 14, t["scen"][sc], size=15.5, bold=True)
        if sc != "openai_half":
            own = float(d[d["scenario"] == sc]["debt_of_failed_labs_mid"].iloc[0])
            s.text(40, y + 34, t["own"].format(x=_n(own, lang)), size=12.5, fill=NEUTRAL)
        for j, r in enumerate(REFI):
            row = d[(d["scenario"] == sc) & (d["refi"] == r)].iloc[0]
            cy = y + 60 + j * 26
            s.text(left - 12, cy + 5, t["refi"][r], size=13, anchor="end")
            p5, p50, p95 = row["debt_in_default_mid_p5"], row["debt_in_default_mid_p50"], row["debt_in_default_mid_p95"]
            s.rect(left, cy - 7, X(p50) - left, 14, fill=LIGHT[RED], stroke=RED, sw=0.8)
            if p95 > p5:
                s.line(X(p5), cy, X(p95), cy, stroke=INK, sw=1.2)
                s.line(X(p5), cy - 5, X(p5), cy + 5, stroke=INK, sw=1.2)
                s.line(X(p95), cy - 5, X(p95), cy + 5, stroke=INK, sw=1.2)
            s.text(max(X(p95), X(p50)) + 8, cy + 5, _n(p50, lang), size=13, role="mono")
    s.lines(40, y1 + 44, wrap(t["b_note"], W - 80, 13), size=13, role="serif", fill=NEUTRAL)
    save(s, OUT / f"debt-{lang}")


def main() -> None:
    for lang in ("fr", "en"):
        openai(lang)
        debt(lang)


if __name__ == "__main__":
    main()
