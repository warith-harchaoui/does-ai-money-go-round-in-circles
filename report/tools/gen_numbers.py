"""Write every number the report quotes as a LaTeX macro, from results/measures.json, results/debt.json and data/.

gen/fr/nombres.tex and gen/en/nombres.tex define \\N<Name> macros, formatted for each language (decimal comma and
thin no-break spaces in French). The chapters never type a number that comes from the data: they call the macro.
Also writes gen/<lang>/tab-preuves.tex, the appendix table of key numbers with their proof status.

Notes
-----
Run ``make numbers`` after ``make results`` and ``make debt``: the JSON files are read when the module is
imported. Paths ``gen/...`` are relative to ``report/``.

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

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
M = json.loads((ROOT / "results" / "measures.json").read_text())
A = pd.read_csv(ROOT / "data" / "external_anchors.csv").set_index("key").value
TAB = ROOT / "results" / "tables"
D = json.loads((ROOT / "results" / "debt.json").read_text())   # the debt layer, written by python -m csai.debt
DEBT_CLEAN = ROOT / "results" / "debt"
# Anthropic's filing dates its commitments from 30 September 2026; the end of 2030 is 4.25 years later
ANTHROPIC_SPAN_YEARS = 4.25


def f(x: float, lang: str, nd: int = 0) -> str:
    """Format a number for LaTeX in one language.

    Parameters
    ----------
    x : float
        The number.
    lang : {"fr", "en"}
        The language: French uses a thin space between thousands and a decimal comma, English a comma
        between thousands (braced, so math mode adds no space after it) and a decimal point.
    nd : int, default 0
        Number of decimals.

    Returns
    -------
    str
        The LaTeX text of the number.
    """
    s = f"{x:,.{nd}f}"
    if lang == "fr":
        s = s.replace(",", "\\,").replace(".", "{,}")
    else:
        s = s.replace(",", "{,}")
    return s


def pc(x: float, lang: str, nd: int = 0) -> str:
    """Format a share as a LaTeX percentage in one language.

    Parameters
    ----------
    x : float
        The share, 0.25 for 25 %.
    lang : {"fr", "en"}
        The language; French puts a no-break space before the percent sign.
    nd : int, default 0
        Number of decimals of the percentage.

    Returns
    -------
    str
        The LaTeX text of the percentage.
    """
    return f(100 * x, lang, nd) + ("~\\%" if lang == "fr" else "\\%")


def bn(x: float, lang: str, nd: int = 0) -> str:
    """Format an amount in billions of US dollars as LaTeX words in one language.

    Parameters
    ----------
    x : float
        The amount, billions of US dollars.
    lang : {"fr", "en"}
        The language: « 12 milliards de dollars » or « $12 billion ».
    nd : int, default 0
        Number of decimals.

    Returns
    -------
    str
        The LaTeX text of the amount.
    """
    return (f(x, lang, nd) + "~milliards de dollars") if lang == "fr" else ("\\$" + f(x, lang, nd) + "~billion")


def build(lang: str) -> dict[str, str]:
    """Compute every number the report quotes, formatted for one language.

    Parameters
    ----------
    lang : {"fr", "en"}
        The language of the formatting.

    Returns
    -------
    dict of str to str
        Macro name without its ``N`` prefix (for example ``"TotPurch"``) to its LaTeX text; includes the
        numbers of :func:`debt_numbers`.

    Notes
    -----
    Reads ``results/measures.json``, ``data/external_anchors.csv`` (loaded at import), the tables of
    ``results/tables/`` and ``data/flows_states.csv`` and ``data/nodes.csv``.
    """
    d = M["deterministic"]
    mc = M["montecarlo"]
    inv = M["inventory"]
    lb = M["labs_balance"]
    ex = M["exposure_top"]
    st = M["states"]
    net = M["network"]
    il = M["investment_links"]
    be = M["breakeven"]
    P = pd.read_csv(TAB / "layers_purchase_H1_mid.csv", index_col=0)
    I = pd.read_csv(TAB / "layers_investment_H1_mid.csv", index_col=0)
    fs = pd.read_csv(ROOT / "data" / "flows_states.csv")
    cur = fs[fs.current]
    subs = cur[cur.money_type == "subsidy"]
    nodes = pd.read_csv(ROOT / "data" / "nodes.csv")
    q = lambda sc, k, p: mc[sc][k][p]
    n = {
        # inventory
        "Flows": str(inv["flows"]), "Current": str(inv["current"]), "Companies": str(inv["companies"]),
        "CurDisclosed": str(inv["current_disclosed"]),
        "CurUndisclosed": str(inv["proof_counts_current"]["undisclosed"]),
        "CurEstimated": str(inv["proof_counts_current"]["estimated"]),
        "CurReported": str(inv["proof_counts_current"]["reported"]),
        "CurCross": str(inv["cross_border_current"]),
        "NHardware": str((nodes.layer == "hardware").sum()), "NCompute": str((nodes.layer == "compute").sum()),
        "NModels": str((nodes.layer == "models").sum()), "NUses": str((nodes.layer == "uses").sum()),
        # totals
        "TotPurch": f(d["H1_mid"]["total_purchases"], lang), "TotPurchLow": f(d["H1_low"]["total_purchases"], lang),
        "TotPurchFive": f(d["H5_mid"]["total_purchases"], lang),
        "TotInv": f(d["H1_mid"]["total_investments"], lang), "TotInvLow": f(d["H1_low"]["total_investments"], lang),
        "PurchRepShare": pc(M["proof_mix_current_purchases_H1"]["reported_share"], lang),
        "InvRepShare": pc(M["proof_mix_current_investments"]["reported_share"], lang),
        "LabPurchRepShare": pc(M["proof_mix_lab_purchases"]["reported_share"], lang),
        # round trips
        "RtDollars": f(d["H1_mid"]["roundtrip_dollars"], lang), "RtDollarsLow": f(d["H1_low"]["roundtrip_dollars"], lang),
        "RtShare": pc(d["H1_mid"]["roundtrip_share_of_purchases"], lang, 1),
        "RtShareLow": pc(d["H1_low"]["roundtrip_share_of_purchases"], lang, 1),
        "RtShareFive": pc(d["H5_mid"]["roundtrip_share_of_purchases"], lang, 1),
        "RtGuar": pc((d["H1_mid"]["roundtrip_dollars"] + A["nvidia_openai_lease_guarantee"]) / d["H1_mid"]["total_purchases"], lang, 1),
        "Guar": f(A["nvidia_openai_lease_guarantee"], lang),
        "RtInvShare": pc(d["H1_mid"]["roundtrip_share_of_investments"], lang),
        "LinkedN": str(il["linked_by_trade"]), "InvN": str(il["investments_current"]),
        "LinkedShareCount": pc(il["linked_share_count"], lang), "LinkedShareDollars": pc(il["linked_share_dollars"], lang),
        "BisCount": pc(A["bis_linked_deals_count_share"], lang, 1), "BisValue": pc(A["bis_linked_deals_value_share"], lang, 1),
        # Finn
        "Fci": pc(d["H1_mid"]["fci_all_money"], lang, 1), "FciLow": pc(d["H1_low"]["fci_all_money"], lang, 1),
        "FciFive": pc(d["H5_mid"]["fci_all_money"], lang, 1), "FciPurch": pc(d["H1_mid"]["fci_purchases_only"], lang, 1),
        # Monte Carlo ranges
        "McDraws": f(M["conventions"]["n_draws"], lang),
        "McRtMin": pc(min(q(s, "roundtrip_share_of_purchases", "p05") for s in mc), lang, 1),
        # the range covers each hypothesis's 90 % interval and its central value (H1_mid sits just above its own interval)
        "McRtMax": pc(max(max(q(s, "roundtrip_share_of_purchases", "p95") for s in mc),
                          max(v["roundtrip_share_of_purchases"] for v in d.values())), lang, 1),
        "McFciMin": pc(min(q(s, "fci_all_money", "p05") for s in mc), lang, 1),
        "McFciMax": pc(max(q(s, "fci_all_money", "p95") for s in mc), lang, 1),
        "McOaMin": pc(min(q(s, "openai_coverage_all", "p05") for s in mc), lang),
        "McOaMax": pc(max(q(s, "openai_coverage_all", "p95") for s in mc), lang),
        "McAnMin": pc(min(q(s, "anthropic_coverage_all", "p05") for s in mc), lang),
        "McAnMax": pc(max(q(s, "anthropic_coverage_all", "p95") for s in mc), lang),
        "McLabsMin": pc(min(q(s, "labs_share_of_purchases", "p05") for s in mc), lang),
        "McLabsMax": pc(max(q(s, "labs_share_of_purchases", "p95") for s in mc), lang),
        "McRtInvImpMed": pc(q("H1_impute", "roundtrip_share_of_investments", "median"), lang),
        "McRtInvZeroMed": pc(q("H1_zero", "roundtrip_share_of_investments", "median"), lang),
        "McEffBuyZero": f(q("H1_zero", "effective_buyers", "median"), lang, 1),
        "McEffBuyImp": f(q("H1_impute", "effective_buyers", "median"), lang, 1),
        # labs coverage, deterministic
        "OaEq": f(d["H1_mid"]["lab_coverage"]["openai"]["equity_all"], lang),
        "OaPurch": f(d["H1_mid"]["lab_coverage"]["openai"]["purchases_all"], lang),
        "OaCov": pc(d["H1_mid"]["lab_coverage"]["openai"]["coverage_all"], lang),
        "OaCovSame": pc(d["H1_mid"]["lab_coverage"]["openai"]["coverage_same_firms"], lang),
        "OaPurchInv": f(d["H1_mid"]["lab_coverage"]["openai"]["purchases_from_investors"], lang),
        "AnEq": f(d["H1_mid"]["lab_coverage"]["anthropic"]["equity_all"], lang),
        "AnEqSup": f(d["H1_mid"]["lab_coverage"]["anthropic"]["equity_from_suppliers"], lang),
        "AnEqLow": f(d["H1_low"]["lab_coverage"]["anthropic"]["equity_all"], lang, 1),
        "AnPurch": f(d["H1_mid"]["lab_coverage"]["anthropic"]["purchases_all"], lang),
        "AnCov": pc(d["H1_mid"]["lab_coverage"]["anthropic"]["coverage_all"], lang),
        "AnCovLow": pc(d["H1_low"]["lab_coverage"]["anthropic"]["coverage_all"], lang),
        "AnCovSame": pc(d["H1_mid"]["lab_coverage"]["anthropic"]["coverage_same_firms"], lang),
        "AnPurchInv": f(d["H1_mid"]["lab_coverage"]["anthropic"]["purchases_from_investors"], lang),
        "LabsShare": pc(d["H1_mid"]["labs_share_of_purchases"], lang),
        "LabsShareFive": pc(d["H5_mid"]["labs_share_of_purchases"], lang),
        # anchors and lab balance
        "AnCommit": f(A["anthropic_commitments_total"], lang, 1), "AnTwelve": f(A["anthropic_commitments_12m"], lang, 1),
        "AnBefore": f(A["anthropic_commitments_before_2031"], lang, 1), "AnRun": f(A["anthropic_run_rate"], lang),
        "AnRevNine": f(A["anthropic_revenue_9m_2026"], lang, 1), "AnCash": f(A["anthropic_cash"], lang, 1),
        "AnShort": f(A["anthropic_short_term"], lang, 1), "AnIpo": f(A["anthropic_ipo_net"], lang, 1),
        "AnLiq": f(lb["anthropic"]["liquidity_bn"], lang, 1),
        "AnLiqIpo": f(lb["anthropic"]["liquidity_bn"] + lb["anthropic"]["ipo_net_proceeds_bn"], lang, 1),
        "AnLiqIpoShare": pc(lb["anthropic"]["liquidity_plus_ipo_over_commitments"], lang),
        "AnYears": f(lb["anthropic"]["years_of_run_rate"], lang, 0),
        "AnTwelveRatio": f(lb["anthropic"]["due_12m_over_run_rate"], lang, 2),
        "AnPerYear": f(A["anthropic_commitments_before_2031"] / ANTHROPIC_SPAN_YEARS, lang),
        "AnPerYearRatio": f(lb["anthropic"]["before_2031_per_year_over_run_rate"], lang, 2),
        "AnDataset": f(lb["anthropic"]["dataset_commitments_mid_bn"], lang),
        "AnDatasetLow": f(lb["anthropic"]["dataset_commitments_low_bn"], lang),
        "AnDatasetShare": pc(lb["anthropic"]["dataset_share_of_declared"], lang),
        "OaCommit": f(A["openai_commitments_total"], lang), "OaRun": f(A["openai_run_rate"], lang), "OaRunFt": f(A["openai_run_rate_ft"], lang), "OaRunAxios": f(A["openai_run_rate_axios"], lang),
        "OaPerYear": f(A["openai_commitments_total"] / 8, lang),
        "OaPerYearRatio": f(lb["openai"]["yearly_commitment_over_run_rate"], lang, 1),
        "OaPerYearRatioAxios": f(A["openai_commitments_total"] / 8 / A["openai_run_rate_axios"], lang, 1),
        "OaDataset": f(lb["openai"]["dataset_commitments_mid_bn"], lang),
        "OaDatasetShare": pc(lb["openai"]["dataset_share_of_declared"], lang),
        "OrRpo": f(A["oracle_rpo"], lang), "OrRpoShare": pc(lb["oracle"]["openai_floor_over_rpo"], lang),
        "OrRevShare": pc(lb["oracle"]["openai_floor_per_year_over_revenue"], lang),
        "OrQuarter": f(A["oracle_q1fy27_revenue"], lang, 1),
        "Capex": f(A["hyperscalers_capex_2026"], lang), "Bonds": f(A["hyperscalers_bonds_2026"], lang),
        "OffLow": f(A["offbalance_securities_2026_low"], lang), "OffHigh": f(A["offbalance_securities_2026_high"], lang),
        "Leases": f(A["lease_commitments_total"], lang), "LeasesNot": f(A["lease_commitments_not_started"], lang),
        "LabsRev": f(A["anthropic_run_rate"] + A["openai_run_rate"], lang),
        # exposure
        "ExOracle": f(ex["oracle"]["labs_over_value_mid"], lang, 2), "ExCore": f(ex["coreweave"]["labs_over_value_mid"], lang, 2),
        "ExCoreLow": f(ex["coreweave"]["labs_over_value_low"], lang, 2), "ExFluid": f(ex["fluidstack"]["labs_over_value_mid"], lang, 1),
        "ExNscale": f(ex["nscale"]["labs_over_value_mid"], lang, 1), "ExLambda": f(ex["lambda"]["labs_over_value_mid"], lang, 1), "ExTensor": f(ex["tensorwave"]["labs_over_value_mid"], lang, 1), "ExCerebras": f(ex["cerebras"]["labs_over_value_mid"], lang, 2),
        "ExAmd": f(ex["amd"]["labs_over_value_mid"], lang, 2), "ExNvidia": f(ex["nvidia"]["labs_over_value_mid"], lang, 3),
        "ExMsft": f(ex["microsoft"]["labs_over_value_mid"], lang, 3), "ExAmzn": f(ex["amazon"]["labs_over_value_mid"], lang, 3),
        "ExGoogle": f(ex["google"]["labs_over_value_mid"], lang, 3), "ExBroadcom": f(ex["broadcom"]["labs_over_value_mid"], lang, 3),
        "ExGap": f(ex["oracle"]["labs_over_value_mid"] / ex["nvidia"]["labs_over_value_mid"], lang),
        "ExGapAmd": f(ex["coreweave"]["labs_over_value_low"] / ex["amd"]["labs_over_value_mid"], lang, 1),
        "ExGapCerebras": f(ex["coreweave"]["labs_over_value_low"] / ex["cerebras"]["labs_over_value_mid"], lang, 1),
        "ExGapOrAmd": f(ex["oracle"]["labs_over_value_mid"] / ex["amd"]["labs_over_value_mid"], lang, 1),
        "OracleValue": f(ex["oracle"]["value_bn_usd"], lang, 1), "NvidiaValue": f(ex["nvidia"]["value_bn_usd"], lang),
        # layers
        "LMC": f(P.loc["models", "compute"], lang), "LMH": f(P.loc["models", "hardware"], lang),
        "LCH": f(P.loc["compute", "hardware"], lang), "LUH": f(P.loc["uses", "hardware"], lang),
        "LUC": f(P.loc["uses", "compute"], lang), "LHH": f(P.loc["hardware", "hardware"], lang),
        "LCC": f(P.loc["compute", "compute"], lang), "LMM": f(P.loc["models", "models"], lang),
        "ICM": f(I.loc["compute", "models"], lang), "IHM": f(I.loc["hardware", "models"], lang),
        # the sum of the two figures as printed, so that the text's addition adds up
        "IUp": f(round(I.loc["compute", "models"]) + round(I.loc["hardware", "models"]), lang),
        # network
        "Pairs": str(net["edges_distinct_pairs"]), "Density": f(net["density"], lang, 3),
        "Recip": pc(net["reciprocity"], lang), "Scc": str(net["largest_scc_size"]),
        "NvDeg": str(net["top_degree"]["nvidia"]), "NvBtw": f(net["top_betweenness"]["nvidia"], lang, 2),
        # breakeven
        "BeUnd": str(int(be["H1"]["undisclosed_nonlab_purchases"])), "BeNeed": f(be["H1"]["mean_needed_per_undisclosed_bn"], lang, 1),
        "BeMed": f(be["H1"]["median_disclosed_nonlab_bn"], lang, 1), "BeNinety": f(be["H1"]["p90_disclosed_nonlab_bn"], lang, 1),
        # states
        "StFlows": str(st["flows"]), "StCurrent": str(st["current"]),
        "StSubN": str(st["by_type_n"]["subsidy"]), "StSubPriced": str(int(subs.disclosed.sum())),
        "StSub": f(st["by_type_bn_mid"]["subsidy"], lang, 1),
        "StPubN": str(st["by_type_n"]["public_purchase"]), "StPub": f(st["by_type_bn_mid"]["public_purchase"], lang, 1),
        "StPubPriced": str(st["by_type_disclosed"]["public_purchase"]),
        "StEqN": str(st["by_type_n"]["equity_or_commitment"]), "StEqPriced": str(st["by_type_disclosed"]["equity_or_commitment"]),
        "StEq": f(st["by_type_bn_mid"]["equity_or_commitment"], lang),
        "StPortN": str(st["by_type_n"]["portfolio"]), "StPort": f(st["by_type_bn_mid"]["portfolio"], lang, 1),
        "StChina": f(st["by_type_bn_mid"]["national_purchases"], lang),
        "StUsGov": f(cur[(cur.money_type == "public_purchase") & (cur.country == "usa")].stock_mid.fillna(0).sum()
                     + cur[(cur.money_type == "public_purchase") & (cur.country == "usa")].yearly_mid.fillna(0).sum(), lang, 1),
    }
    m_eq = cur[(cur.money_type == "equity_or_commitment") & cur.company.map(nodes.set_index("id").layer).eq("models")]
    n["StEqModN"] = str(len(m_eq))
    n["StEqModPriced"] = str(int(m_eq.disclosed.sum()))
    n["StEqMod"] = f((m_eq.stock_mid.fillna(0) + m_eq.yearly_mid.fillna(0)).sum(), lang, 1)
    hw_sub = subs[subs.company.map(nodes.set_index("id").layer).eq("hardware")]
    n["StSubHw"] = f((hw_sub.stock_mid.fillna(0) + hw_sub.yearly_mid.fillna(0)).sum(), lang, 1)
    n["StSubHwN"] = str(len(hw_sub))
    n["StSubOther"] = f((subs.stock_mid.fillna(0) + subs.yearly_mid.fillna(0)).sum() - (hw_sub.stock_mid.fillna(0) + hw_sub.yearly_mid.fillna(0)).sum(), lang, 1)
    n["StSubPricedAll"] = str(int(subs.disclosed.sum()))
    v = lambda i: float(pd.to_numeric(cur.set_index("flow_id").loc[i, ["stock_mid", "yearly_mid"]]).fillna(0).sum())
    n["StJapanUs"] = f(v("S057"), lang)
    n["StSbEnergy"] = f(v("S061"), lang, 1)
    n["StIntel"] = f(v("S123"), lang, 1)
    n["StCampus"] = f(v("S040") + v("S045"), lang, 1)
    n["StStateToState"] = f(v("S057") + v("S040") + v("S045"), lang)
    n["StEqChain"] = f(st["by_type_bn_mid"]["equity_or_commitment"] - v("S057") - v("S040") - v("S045"), lang, 1)
    rent = cur[cur.company.isin(["oracle", "coreweave", "nebius", "nscale", "fluidstack", "crusoe"])]
    n["StRentN"] = str(len(rent))
    n["StRentPriced"] = str(int(rent.disclosed.sum()))
    # chapter 6: China, a chain nearly apart (companies of the "chine" zone)
    fcc = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    fcc = fcc[fcc.current]
    cn = fcc[(fcc.source_region == "chine") | (fcc.target_region == "chine")]
    R = pd.read_csv(TAB / "regions_all_H1_mid.csv", index_col=0)
    cn_bn = R.loc["chine"].sum() + R["chine"].sum() - R.loc["chine", "chine"]
    n["ChnCompanies"] = str(int((nodes.region == "chine").sum()))
    n["ChnFlows"] = str(len(cn))
    n["ChnIntra"] = str(int(((cn.source_region == "chine") & (cn.target_region == "chine")).sum()))
    n["ChnPriced"] = str(int(cn.disclosed.sum()))
    n["ChnBn"] = f(cn_bn, lang)
    n["ChnShare"] = pc(cn_bn / R.values.sum(), lang, 1)
    n["ChnToUs"] = f(R.loc["chine", "usa"], lang)
    # chapter 8: Bezos's argument, the 2000 and 2008 busts (FRED) and the institutions on AI debt
    fall = lambda a, b: (A[a] - A[b]) / A[a]
    n["BubGdpDot"] = pc(fall("gdp_2001_peak", "gdp_2001_trough"), lang, 1)
    n["BubGdpGfc"] = pc(fall("gdp_2008_peak", "gdp_2009_trough"), lang, 1)
    for k, key in (("BubUnDotLow", "unrate_2000_low"), ("BubUnDotHigh", "unrate_2003_high"),
                   ("BubUnGfcLow", "unrate_2007_low"), ("BubUnGfcHigh", "unrate_2009_high")):
        n[k] = pc(A[key] / 100, lang, 1)
    n["BubJobsDot"] = f((A["payems_2001_peak"] - A["payems_2003_trough"]) / 1000, lang, 1)
    n["BubJobsDotPct"] = pc(fall("payems_2001_peak", "payems_2003_trough"), lang, 1)
    n["BubJobsGfc"] = f((A["payems_2007_peak"] - A["payems_2010_trough"]) / 1000, lang, 1)
    n["BubJobsGfcPct"] = pc(fall("payems_2007_peak", "payems_2010_trough"), lang, 1)
    n["BubNasdaqDot"] = pc(fall("nasdaq_2000_peak", "nasdaq_2002_trough"), lang)
    n["BubNasdaqPeak"] = f(A["nasdaq_2000_peak"], lang)
    n["BubNasdaqTrough"] = f(A["nasdaq_2002_trough"], lang)
    n["BzAmznHigh"] = f(A["bezos_amzn_2000_high"], lang)
    n["BzAmznLow"] = f(A["bezos_amzn_2000_low"], lang)
    n["BzValuation"] = f(A["bezos_valuation_six_people"], lang)
    n["ImfIgNow"] = pc(A["imf_hyperscalers_ig_issuance_2026"], lang)
    n["ImfIgOld"] = pc(A["imf_hyperscalers_ig_issuance_2024"], lang, 1)
    n["ImfIgIndex"] = pc(A["imf_hyperscalers_ig_index_2026"], lang)
    n["ImfInterest"] = f(A["imf_hyperscalers_interest_q2_2026"], lang)
    n["BoeInfra"] = f(A["boe_ai_infra_5y"], lang)
    n["BoeExternal"] = pc(A["boe_ai_external_share"], lang)
    n["BisBondsPrev"] = f(A["bis_hyperscalers_bonds_2025"], lang)
    n["TayEqHigh"] = f(A["taylor_equity_wealth_1999"], lang)
    n["TayEqLow"] = f(A["taylor_equity_wealth_2002"], lang)
    n["TayEqLoss"] = f(A["taylor_equity_wealth_1999"] - A["taylor_equity_wealth_2002"], lang)
    n["TayHouseHigh"] = f(A["taylor_housing_wealth_2006"], lang)
    n["TayHouseLow"] = f(A["taylor_housing_wealth_2009"], lang)
    n["TayHouseLoss"] = f(A["taylor_housing_wealth_2006"] - A["taylor_housing_wealth_2009"], lang)
    n["PjmCost"] = f(A["pjm_data_center_capacity_cost"], lang, 1)
    n["PjmIncrease"] = pc(A["pjm_wholesale_increase_2026"], lang)
    n["ChanRate"] = pc(A["chancellor_fed_rate_2003"] / 100, lang)
    n["MetaLife"] = f(A["meta_server_life_years"], lang, 1)
    n["BurryGap"] = f(A["burry_depreciation_gap"], lang)
    n["TelRecovery"] = pc(A["telecom_bond_recovery_2002"], lang)
    n["LitanInvest"] = f(A["litan_telecom_investment"], lang)
    n["LitanShareLoss"] = f(A["litan_shareholder_loss"], lang)
    n["LitanJobs"] = f(A["litan_jobs_lost"], lang)
    n["PowellDebt"] = f(A["powell_telecom_debt"], lang)
    n["EnronLoss"] = f(A["enron_401k_loss"], lang)
    n["EnronShare"] = pc(A["enron_401k_own_stock"], lang)
    n["EnronAge"] = f(A["enron_sale_age"], lang)
    n["WcomBefore"] = f(A["worldcom_stock_before"], lang)
    n["WcomAfter"] = f(A["worldcom_stock_after"] * 100, lang)
    n["NortelBefore"] = f(A["nortel_staff_2000"], lang)
    n["NortelAfter"] = f(A["nortel_staff_2001"], lang)
    n["VaExempt"] = f(A["virginia_dc_exemption_fy2025"], lang, 1)
    n["TenStatesExempt"] = f(A["ten_states_dc_exemptions"], lang, 1)
    n["MagSeven"] = pc(A["mag7_share_sp500"], lang, 1)
    n["TopTenSpend"] = pc(A["top10_spending_share"], lang, 1)
    n["KoreaRetail"] = pc(A["korea_leveraged_etf_retail"], lang)
    n["CwDebt"] = f(A["coreweave_debt_q3_2026"], lang, 1)
    n["CwSecured"] = f(A["coreweave_secured_assets_q3_2026"], lang, 1)
    # the same two crises in the euro area and in China
    n["BubNasdaqGfc"] = pc(fall("nasdaq_2007_peak", "nasdaq_2009_trough"), lang, 1)
    n["EaGdpQ"] = pc(fall("ea_gdp_2002q4", "ea_gdp_2003q1"), lang, 2)
    n["EaGdpGfc"] = pc(fall("ea_gdp_2008_peak", "ea_gdp_2009_trough"), lang, 1)
    for k, key in (("EaUnDotLow", "ea_unemp_2001_low"), ("EaUnDotHigh", "ea_unemp_2004_high"),
                   ("EaUnGfcLow", "ea_unemp_2008_low"), ("EaUnGfcHigh", "ea_unemp_2010_high"),
                   ("EaUnDebt", "ea_unemp_2013_high"), ("CnUnDotLow", "cn_unemp_2000"), ("CnUnDotHigh", "cn_unemp_2003"),
                   ("CnUnGfcLow", "cn_unemp_2007"), ("CnUnGfcHigh", "cn_unemp_2009"),
                   ("CnUnSurvey", "cn_unemp_survey_avg"), ("CnUnOfficial", "cn_unemp_official_avg"),
                   ("CnGdpA", "cn_gdp_growth_2000"), ("CnGdpB", "cn_gdp_growth_2001"), ("CnGdpC", "cn_gdp_growth_2007"),
                   ("CnGdpD", "cn_gdp_growth_2008"), ("CnGdpE", "cn_gdp_growth_2009"), ("CnGdpQ", "cn_gdp_q1_2009_yoy")):
        n[k] = pc(A[key] / 100, lang, 1)
    n["EaJobsGfc"] = f((A["ea_emp_2008_peak"] - A["ea_emp_2010_trough"]) / 1000, lang, 1)
    n["EaJobsGfcPct"] = pc(fall("ea_emp_2008_peak", "ea_emp_2010_trough"), lang, 1)
    n["EaJobsDebt"] = f((A["ea_emp_2011_peak"] - A["ea_emp_2013_trough"]) / 1000, lang, 1)
    n["DaxDot"] = pc(fall("dax_2000_peak", "dax_2003_trough"), lang, 1)
    n["CacDot"] = pc(fall("cac_2000_peak", "cac_2003_trough"), lang, 1)
    n["SxGfc"] = pc(fall("sx5e_2007_peak", "sx5e_2009_trough"), lang, 1)
    n["ShcDot"] = pc(fall("shc_2001_peak", "shc_2005_trough"), lang, 1)
    n["ShcGfc"] = pc(fall("shc_2007_peak", "shc_2008_trough"), lang, 1)
    n["CnMigrants"] = f(A["cn_migrants_jobless"], lang)
    n["CnMigrantsTotal"] = f(A["cn_migrants_total"], lang)
    n["CnStimulus"] = f(A["cn_stimulus"], lang)
    n["CnStimBorrowed"] = pc(A["cn_stimulus_borrowed"], lang)
    n["CnLoansA"] = f(A["cn_new_loans_2008"], lang, 1)
    n["CnLoansB"] = f(A["cn_new_loans_2009"], lang, 1)
    # numbers the text used to type by hand: two round-trip pairs, the BIS sample, Oracle's commitment from OpenAI,
    # CoreWeave's two largest customers, the defense cloud ceiling, the span to the end of 2030
    rt = pd.read_csv(TAB / "roundtrip_pairs.csv").set_index(["investor", "investee"])
    for k, pair in (("Amzn", ("amazon", "openai")), ("Msft", ("microsoft", "openai"))):
        r = rt.loc[pair]
        n[f"Rt{k}Inv"] = f(r.investment_bn, lang)
        n[f"Rt{k}Buy"] = f(r.purchases_back_bn, lang)
        n[f"Rt{k}Share"] = pc(r.roundtrip_bn / r.purchases_back_bn, lang)
        n[f"Rt{k}Rest"] = f(r.purchases_back_bn - r.roundtrip_bn, lang)
    fc = pd.read_csv(ROOT / "data" / "flows_companies.csv").set_index("flow_id")
    n["OrOpenAi"] = f(fc.loc["C183", "stock_mid"], lang)
    n["BisFirms"] = f(A["bis_firms_count"], lang)
    n["CwTopTwo"] = pc(A["coreweave_top2_customers_q3_2026"], lang)
    # what the sellers file about their own customers, what insuring their debt costs, the giants' cash
    n["NvRecTop"] = pc(A["nvidia_receivables_top5"], lang)
    n["NvRecFirst"] = pc(A["nvidia_receivables_largest"], lang)
    n["NvRecFifth"] = pc(A["nvidia_receivables_fifth"], lang)
    n["NvTopCust"] = pc(A["nvidia_top_direct_customer_q2fy27"], lang)
    n["MsOai"] = f(A["msft_openai_revenue_q1fy27"], lang, 1)
    n["MsOaiShare"] = pc(A["msft_openai_revenue_q1fy27"] / A["msft_cloud_revenue_q1fy27"], lang, 1)
    n["MsFcf"] = f(A["msft_ocf_q1fy27"] - A["msft_capex_q1fy27"], lang, 1)
    n["GoFcfQb"] = f(-A["alphabet_fcf_q2_2026"], lang, 1)
    n["GoFcfQc"] = f(-A["alphabet_fcf_q3_2026"], lang, 1)
    n["GoStock"] = f(A["alphabet_stock_issued_9m_2026"], lang, 1)
    n["GoPref"] = f(A["alphabet_preferred_9m_2026"], lang, 1)
    n["GoDebt"] = f(A["alphabet_debt_issued_9m_2026"], lang, 1)
    n["GoBuyback"] = f(A["alphabet_buybacks_9m_2025"], lang, 1)
    n["AmFcf"] = f(-A["amazon_fcf_ttm_q3_2026"], lang, 1)
    n["AmFcfPrev"] = f(A["amazon_fcf_ttm_q3_2025"], lang, 1)
    n["CwCpnA"] = f(A["coreweave_2031_coupon"], lang, 2)
    n["CwYldA"] = f(A["coreweave_2031_yield_oct"], lang, 2)
    n["CdsNv"] = f(A["cds_nvidia_nov"], lang)
    n["CdsOr"] = f(A["cds_oracle_nov"], lang)
    n["CdsCw"] = f(A["cds_coreweave_nov"], lang)
    it = A["us_ipe_contrib_q3_2026"] + A["us_software_contrib_q3_2026"]
    n["UsGdpGrowth"] = f(A["us_gdp_growth_q3_2026"], lang, 1)
    n["UsItContrib"] = f(it, lang, 2)
    n["UsItShare"] = pc(it / A["us_gdp_growth_q3_2026"], lang)
    n["DcwProjects"] = f(A["dcw_projects_q2_2026"], lang)
    n["DcwValue"] = f(A["dcw_value_q2_2026"], lang)
    # Anthropic's run rate against what it actually collected over nine months
    pace = A["anthropic_revenue_9m_2026"] / 9 * 12
    n["AnRevPace"] = f(pace, lang, 1)
    n["AnTwelveRatioPace"] = f(A["anthropic_commitments_12m"] / pace, lang, 2)
    n["Jwcc"] = f(A["jwcc_ceiling"], lang)
    n["AnSpan"] = f(ANTHROPIC_SPAN_YEARS, lang, 2)
    # SoftBank, added after the review: its stake in OpenAI and what OpenAI's coverage was without it
    n["SbOai"] = f(fc.loc["A01", "stock_mid"], lang, 1)
    _fc = pd.read_csv(ROOT / "data" / "flows_companies.csv")
    n["AddN"] = str(int(((_fc.source == "softbank") & _fc.flow_id.str.startswith("A")).sum()))   # SoftBank's own flows
    n["OaEqSup"] = f(d["H1_mid"]["lab_coverage"]["openai"]["equity_from_suppliers"], lang)
    n["OaCovNoSb"] = pc((d["H1_mid"]["lab_coverage"]["openai"]["equity_all"] - fc.loc["A01", "stock_mid"])
                        / d["H1_mid"]["lab_coverage"]["openai"]["purchases_all"], lang)
    # customer concentration of a seller: 1 / HHI of its buyers, central value and the widest 90 % range
    conc = lambda s: d["H1_mid"]["seller_effective_buyers"][s]
    lo = lambda s: min(q(sc, f"effective_buyers_{s}", "p05") for sc in mc)
    hi = lambda s: max(q(sc, f"effective_buyers_{s}", "p95") for sc in mc)
    for k, s in (("Nv", "nvidia"), ("Amd", "amd"), ("Or", "oracle"), ("Cw", "coreweave")):
        n[f"Conc{k}"] = f(conc(s), lang, 1)
        n[f"Conc{k}Min"] = f(lo(s), lang, 1)
        n[f"Conc{k}Max"] = f(hi(s), lang, 1)
    nb = fc[(fc.current) & (fc.kind == "purchase")].groupby("target").source.nunique()
    n["NvBuyers"] = str(int(nb["nvidia"]))
    n["OrTopShare"] = pc(float(pd.read_csv(TAB / "seller_concentration.csv", index_col=0).loc["oracle", "top_share"]), lang)
    # if a lab stopped paying (figure chaine): OpenAI's promises seller by seller
    ch = pd.read_csv(TAB / "lab_chain_H1.csv").query("lab == 'openai'").set_index("seller")
    n["ChOaTotal"] = f(ch.promised_mid.sum(), lang)
    for k, sel in (("Or", "oracle"), ("Bc", "broadcom"), ("Ms", "microsoft"), ("Nv", "nvidia")):
        n[f"ChOa{k}"] = f(ch.loc[sel, "promised_mid"], lang)
        n[f"ChOa{k}Share"] = pc(ch.loc[sel, "share_of_seller_inflow"], lang)
    # the cloud giants' cash, last quarter filed (figure tresorerie)
    cash = pd.read_csv(ROOT / "data" / "hyperscaler_cash.csv").sort_values("period_end")
    last = cash.groupby("company").tail(1).set_index("company")
    n["CashNeg"] = str(int((last.fcf_bn < 0).sum()))
    n["CashCos"] = str(len(last))
    n["AmOcfQc"] = f(last.loc["amazon", "ocf_bn"], lang, 1)
    n["AmCapexQc"] = f(last.loc["amazon", "capex_bn"], lang, 1)
    n["AmGapQc"] = f(-last.loc["amazon", "fcf_bn"], lang, 1)
    n["OrGapQc"] = f(-last.loc["oracle", "fcf_bn"], lang, 1)
    n["MetaGapQc"] = f(-last.loc["meta", "fcf_bn"], lang, 1)
    n["McLevel"] = pc(0.95 - 0.05, lang)            # the Monte Carlo intervals run from the 5th to the 95th percentile
    n["McSeed"] = str(M["conventions"]["seed"])
    n.update(debt_numbers(lang))
    return n


def debt_numbers(lang: str) -> dict[str, str]:
    """Compute the numbers of the debt layer (results/debt.json, results/debt/), formatted for one language.

    Totals, borrowers, holders, collateral, maturities.

    Parameters
    ----------
    lang : {"fr", "en"}
        The language of the formatting.

    Returns
    -------
    dict of str to str
        Macro name without its ``N`` prefix (for example ``"DtMid"``) to its LaTeX text.
    """
    import re
    t, b, sh, inv = D["totals"], D["by_borrower"], D["shares_mid"], D["inventory"]
    mat, gpu, fil = D["maturities"], D["gpu_secured"], D["maturities"]["filings"]
    cw, orc, eq = b["coreweave"], b["oracle"], D["debt_vs_equity"]
    tr = pd.read_csv(DEBT_CLEAN / "tranches.csv")
    ins = pd.read_csv(DEBT_CLEAN / "instruments.csv")
    o = tr[tr.issuer == "oracle"]
    first, last = o.offering_date.min(), o.offering_date.max()
    cwb = ins[(ins.final_borrower == "coreweave") & (ins.instrument == "bond")]
    cwb = cwb[cwb.coupon_or_margin.str.fullmatch(r"[0-9.]+%")]   # the dollar notes; the euro note says "(EUR ...)"
    cwc = cwb.coupon_or_margin.map(lambda x: float(re.match(r"([0-9.]+)%", x).group(1)))
    lt = sh["by_lender_type"]
    cwg = ins[(ins.final_borrower == "coreweave") & ins.counted & (ins.collateral == "gpu")].bn_mid.sum()
    d = sh["direct_only"]

    def guar(who: str, keep) -> float:
        """Sum the ceilings of the guarantees one company gives.

        Parameters
        ----------
        who : str
            Company id of the guarantor, as in the ``guarantor`` column.
        keep : callable
            Predicate on a ``contingent.rows`` entry of ``debt.json``; only the rows it accepts are summed.

        Returns
        -------
        float
            Sum of ``bn_high`` over the selected contingent rows, billions of US dollars.
        """
        return sum(r["bn_high"] or 0.0 for r in D["contingent"]["rows"].values() if r["guarantor"] == who and keep(r))
    n = {
        # inventory of the layer
        "DtRows": str(inv["rows"]), "DtRowsDebt": str(inv["rows_counted_as_debt"]), "DtRowsPress": str(inv["rows_press"]),
        "DtRowsPrimary": str(inv["rows_primary_source"]), "DtBorrowers": str(inv["final_borrowers"]),
        "DtLenders": str(inv["lenders"]), "DtTranches": str(inv["tranches"]), "DtVehicles": str(inv["vehicles"]),
        "DtPrimaryShare": pc(t["primary_source_share_mid"], lang),
        # the three readings
        "DtLow": f(t["ai_debt"]["low"], lang, 1), "DtMid": f(t["ai_debt"]["mid"], lang, 1),
        "DtHigh": f(t["ai_debt"]["high"], lang, 1), "DtDirect": f(t["ai_debt_direct_mid"], lang, 1),
        "DtEra": f(t["ai_debt_ai_era_mid"], lang, 1), "DtLegacy": f(t["legacy_mid"], lang, 1),
        "DtUndrawn": f(t["undrawn_high"], lang, 1),
        # CoreWeave
        "DtCw": f(cw["debt_mid"], lang, 1), "DtCwValue": f(cw["value_bn_usd"], lang),
        "DtCwOverValue": f(cw["debt_mid_over_value"], lang, 2),
        "DtCwOverLabs": f(cw["debt_mid_over_labs_promises_mid"], lang, 2),
        "DtCwLabs": f(cw["labs_promises_mid"], lang, 1),
        "DtCwDue": f(fil["coreweave"]["due_by_end_2030"], lang, 1),
        "DtCwDueShare": pc(fil["coreweave"]["share_by_end_2030"], lang, 1),
        "DtCwCpnLo": f(cwc.min(), lang, 2), "DtCwCpnHi": f(cwc.max(), lang, 2),
        "DtCwDebtShare": pc(eq["coreweave"]["debt_share_vs_all_equity"], lang),
        "DtCwRows": str(int(cw["n_rows_counted"])), "DtCwGpu": f(cwg, lang, 1), "DtCwGpuShare": pc(cwg / cw["debt_mid"], lang),
        # Oracle
        "DtOr": f(orc["debt_mid"], lang, 1), "DtOrOff": f(orc["off_balance_mid"], lang, 1),
        "DtOrBal": f(orc["balance_sheet_mid"], lang, 1), "DtOrLegacy": f(orc["legacy_mid"], lang, 1),
        "DtOrOverValue": f(orc["debt_mid_over_value"], lang, 2),
        "DtOrOverLabs": f(orc["debt_mid_over_labs_promises_mid"], lang, 2),
        "DtOrLeases": f(D["lease_commitments_not_commenced"]["oracle"]["bn"], lang),
        "DtOrCpnOldLo": f(o[o.offering_date == first].coupon_pct.min(), lang, 2),
        "DtOrCpnOldHi": f(o[o.offering_date == first].coupon_pct.max(), lang, 2),
        "DtOrCpnNewLo": f(o[o.offering_date == last].coupon_pct.min(), lang, 2),
        "DtOrCpnNewHi": f(o[o.offering_date == last].coupon_pct.max(), lang, 2),
        "DtOrDueShare": pc(fil["oracle"]["share_by_end_2030"], lang, 1),
        "DtOrDebtShare": pc(eq["oracle"]["debt_share_vs_all_equity"], lang),
        # other borrowers
        "DtSoftbank": f(b["softbank"]["debt_mid"], lang, 1), "DtMetaOff": f(b["meta"]["off_balance_mid"], lang, 1),
        "DtAnUndrawn": f(b["anthropic"]["undrawn_high"], lang), "DtOaUndrawn": f(b["openai"]["undrawn_high"], lang, 1),
        "DtAnEquity": f(eq["anthropic"]["equity_dataset_companies_mid"] + eq["anthropic"]["equity_markets_mid"], lang, 1),
        "DtOaEquity": f(eq["openai"]["equity_dataset_companies_mid"] + eq["openai"]["equity_markets_mid"], lang),
        # who holds it, mid reading
        "DtBondShare": pc(lt["bond_market"], lang, 1), "DtBankShare": pc(lt["bank"], lang, 1),
        "DtPrivShare": pc(lt["private_credit"], lang, 1),
        "DtPrivPlusShare": pc(sh["private_credit_incl_private_placements"], lang, 1),
        "DtDirBankShare": pc(d["by_lender_type"]["bank"], lang, 1),
        "DtDirPrivShare": pc(d["private_credit_strict"], lang, 1),
        "DtJpm": f(D["lenders_top"]["jpmorgan"]["bn_mid"], lang, 1),
        # collateral and balance sheet
        "DtDirSecured": pc(d["gpu_or_data_center"], lang, 1), "DtDirOff": pc(d["off_balance"], lang, 1),
        "DtSecured": pc(sh["gpu_or_data_center"], lang, 1), "DtOff": pc(sh["off_balance"], lang, 1),
        "DtGpu": f(gpu["bn_mid"], lang, 1), "DtGpuLow": f(gpu["bn_low"], lang, 1),
        "DtGpuTenor": f(gpu["weighted_tenor_years"], lang, 1), "DtGpuKnown": f(gpu["with_known_tenor_mid"], lang, 1),
        "DtGpuUnknown": f(gpu["unknown_maturity_mid"], lang, 1),
        "DtDirGpuShare": pc(gpu["bn_mid"] / t["ai_debt_direct_mid"], lang, 1),
        "DtGpuLifeLo": str(D["conventions"]["gpu_life_years"][0]), "DtGpuLifeHi": str(D["conventions"]["gpu_life_years"][1]),
        # maturities
        "DtDue": f(mat["due_before_2031_mid"], lang, 1), "DtDueShare": pc(mat["share_due_before_2031_of_known"], lang, 1),
        "DtUnknownMat": f(mat["unknown_maturity_mid"], lang),
        # guarantees and leases, kept apart
        "DtMetaRvg": f(D["contingent"]["by_guarantor_high"]["meta"], lang, 1),
        "DtGoogleGuar": f(guar("google", lambda r: r["final_borrower"] == "fluidstack"), lang, 1),
        "DtGoogleBackstops": f(guar("google", lambda r: r["instrument"] == "lease_backstop" and r["status"] == "active"), lang),
        "DtGoogleFuture": f(guar("google", lambda r: r["status"] != "active"), lang, 1),
        "DtGoogleEnergyTpu": f(guar("google", lambda r: r["instrument"] in ("financial_guarantee", "repurchase_guarantee")), lang, 1),
        "DtNvGuarOther": f(guar("nvidia", lambda r: r["final_borrower"] != "openai" and r["status"] == "active"
                                and r["instrument"] != "capacity_buyback_commitment"), lang),
        "DtNvBackstop": f(guar("nvidia", lambda r: r["instrument"] == "capacity_buyback_commitment"), lang),
        "DtAmdGuar": f(guar("amd", lambda r: r["instrument"] != "capacity_buyback_commitment"), lang, 1),
        "DtAmdBackstop": f(guar("amd", lambda r: r["instrument"] == "capacity_buyback_commitment"), lang, 1),
        "DtBroadcomGuar": f(guar("broadcom", lambda r: True), lang),
        "DtAnVeh": f(b["anthropic"]["debt_mid"], lang, 1),
        "DtMsftLeases": f(D["lease_commitments_not_commenced"]["microsoft"]["bn"], lang, 1),
        "DtGoogleLeases": f(D["lease_commitments_not_commenced"]["google"]["bn"], lang, 1),
        "DtCwLeases": f(D["lease_commitments_not_commenced"]["coreweave"]["bn"], lang, 1),
        "DtNvLeases": f(D["lease_commitments_not_commenced"]["nvidia"]["bn"], lang),
        "DtMetaLeases": f(D["lease_commitments_not_commenced"]["meta"]["bn"], lang),
        "DtAmznLeases": f(D["lease_commitments_not_commenced"]["amazon"]["bn"], lang),
        "DtAnLeases": f(D["lease_commitments_not_commenced"]["anthropic"]["bn"], lang),
        # the BIS cross-check
        "DtBisOurs": f(D["bis_crosscheck"]["hyperscaler_bonds_2026_jan_sep_in_layer"], lang, 1),
        "DtBis": f(D["bis_crosscheck"]["bis_bulletin_140_value"], lang),
    }
    return n


ROWS = [  # (macro, status, FR label, EN label)
    ("Flows", "mes", "Flux entre entreprises dans le relevé", "Flows between companies in the dataset"),
    ("Current", "mes", "dont en cours", "of which current"),
    ("TotPurch", "mes", "Achats en cours chiffrés, Md\\$, $H=1$", "Current priced purchases, \\$bn, $H=1$"),
    ("TotInv", "mes", "Investissements en cours chiffrés, Md\\$", "Current priced investments, \\$bn"),
    ("LinkedShareDollars", "mes", "Dollars investis liés à un achat", "Invested dollars linked to a purchase"),
    ("RtShare", "mes", "Part d'aller-retour, valeur centrale", "Round-trip share, central value"),
    ("RtShareLow", "mes", "Part d'aller-retour, valeur basse", "Round-trip share, low value"),
    ("McDraws", "mes", "Tirages par hypothèse", "Draws per assumption"),
    ("McRtMax", "mes", "Part d'aller-retour, plus haut des quatre hypothèses", "Round-trip share, highest of the four hypotheses"),
    ("RtGuar", "mes", "Part d'aller-retour avec la garantie de Nvidia", "Round-trip share with Nvidia's guarantee"),
    ("Fci", "mes", "Indice de Finn, valeur centrale", "Finn cycling index, central value"),
    ("McFciMax", "mes", "Indice de Finn, plus haut des quatre hypothèses", "Finn cycling index, highest of the four hypotheses"),
    ("OaCov", "mes", "Couverture d'OpenAI par les participations", "OpenAI's coverage by stakes"),
    ("AnCov", "mes", "Couverture d'Anthropic par les participations", "Anthropic's coverage by stakes"),
    ("AnCommit", "rap", "Promesses d'achat d'Anthropic, Md\\$", "Anthropic's purchase commitments, \\$bn"),
    ("AnRun", "rap", "Revenu annualisé d'Anthropic, Md\\$", "Anthropic's annual run-rate revenue, \\$bn"),
    ("AnTwelveRatio", "mes", "Anthropic, douze mois de promesses / revenu", "Anthropic, twelve months of commitments / revenue"),
    ("AnPerYearRatio", "mes", "Anthropic, promesse annuelle jusqu'en 2030 / revenu", "Anthropic, yearly commitment to 2030 / revenue"),
    ("OaCommit", "rap", "Promesses d'OpenAI, Md\\$", "OpenAI's commitments, \\$bn"),
    ("OaRun", "rap", "Revenu annualisé d'OpenAI, Md\\$", "OpenAI's annual run-rate revenue, \\$bn"),
    ("OaRunFt", "rap", "Revenu annualisé d'OpenAI selon le FT, Md\\$", "OpenAI's annualized revenue per the FT, \\$bn"),
    ("OaRunAxios", "rap", "Revenu annualisé d'OpenAI selon Axios, Md\\$", "OpenAI's annualized revenue per Axios, \\$bn"),
    ("OaPerYearRatio", "mes", "OpenAI, promesse annuelle / revenu", "OpenAI, yearly commitment / revenue"),
    ("OaPerYearRatioAxios", "mes", "OpenAI, promesse annuelle / revenu selon Axios", "OpenAI, yearly commitment / revenue per Axios"),
    ("ExOracle", "mes", "Exposition d'Oracle", "Oracle's exposure"),
    ("ExCoreLow", "mes", "Exposition de CoreWeave, valeur basse", "CoreWeave's exposure, low value"),
    ("ExAmd", "mes", "Exposition d'AMD", "AMD's exposure"),
    ("ExNvidia", "mes", "Exposition de Nvidia", "Nvidia's exposure"),
    ("ExGapAmd", "mes", "CoreWeave bas / AMD", "CoreWeave low / AMD"),
    ("ConcOr", "mes", "Clients d'Oracle, acheteurs de même poids", "Oracle's customers, equal-weight buyers"),
    ("ConcNv", "mes", "Clients de Nvidia, acheteurs de même poids", "Nvidia's customers, equal-weight buyers"),
    ("SbOai", "rap", "Participation de SoftBank dans OpenAI, Md\\$", "SoftBank's stake in OpenAI, \\$bn"),
    ("ExGapCerebras", "mes", "CoreWeave bas / Cerebras", "CoreWeave low / Cerebras"),
    ("StSub", "rap", "Subventions publiques en cours, Md\\$", "Current public subsidies, \\$bn"),
    ("StRentPriced", "mes", "Flux publics chiffrés vers un loueur de calcul", "Priced public flows to a compute renter"),
    ("ChnShare", "mes", "Part des dollars chiffrés qui touchent la Chine, $H=1$", "Share of priced dollars touching China, $H=1$"),
    ("BubGdpDot", "est", "PIB réel américain, baisse du pic au creux, 2001", "US real GDP, peak-to-trough fall, 2001"),
    ("BubGdpGfc", "est", "PIB réel américain, baisse du pic au creux, 2008 et 2009", "US real GDP, peak-to-trough fall, 2008 to 2009"),
    ("BubJobsDot", "est", "Emplois salariés perdus de 2001 à 2003, millions", "Payroll jobs lost from 2001 to 2003, millions"),
    ("BubJobsGfc", "est", "Emplois salariés perdus de 2007 à 2010, millions", "Payroll jobs lost from 2007 to 2010, millions"),
    ("BubNasdaqDot", "est", "Baisse du Nasdaq, mars 2000 à octobre 2002", "Nasdaq fall, March 2000 to October 2002"),
    ("ImfIgNow", "rap", "Part des géants du \\emph{cloud} dans les émissions obligataires de qualité, 2026", "Hyperscalers' share of investment-grade bond issuance, 2026"),
    ("PjmCost", "rap", "Surcoût de capacité dû aux centres de données (PJM), Md\\$", "Capacity cost added by data centers (PJM), \\$bn"),
    ("DtMid", "mes", "Dette liée à l'IA, lecture du milieu, Md\\$", "AI-related debt, middle reading, \\$bn"),
    ("DtLow", "mes", "Dette liée à l'IA, lecture basse (dette directe ferme), Md\\$", "AI-related debt, low reading (firm direct debt), \\$bn"),
    ("DtHigh", "mes", "Dette liée à l'IA, lecture haute, Md\\$", "AI-related debt, high reading, \\$bn"),
    ("DtCw", "rap", "Dette de CoreWeave au 30 septembre 2026, Md\\$", "CoreWeave's debt at Sept. 30, 2026, \\$bn"),
    ("DtCwOverValue", "mes", "CoreWeave, dette / valeur boursière", "CoreWeave, debt / market value"),
    ("DtCwOverLabs", "mes", "CoreWeave, dette / promesses des deux laboratoires", "CoreWeave, debt / the two labs' commitments"),
    ("DtCwDueShare", "mes", "CoreWeave, part de la dette due avant 2031", "CoreWeave, share of debt due before 2031"),
    ("DtOr", "mes", "Dette d'Oracle liée à l'IA, lecture du milieu, Md\\$", "Oracle's AI-related debt, middle reading, \\$bn"),
    ("DtOrOff", "mes", "dont hors bilan, chez les promoteurs (presse), Md\\$", "of which off balance sheet, at developers (press), \\$bn"),
    ("DtOrCpnNewHi", "rap", "Oracle, coupon le plus haut de novembre 2026, en \\%", "Oracle, highest coupon of November 2026, in \\%"),
    ("DtOrLeases", "rap", "Oracle, baux pas encore commencés, Md\\$", "Oracle, leases not yet commenced, \\$bn"),
    ("DtBondShare", "mes", "Part de la dette du milieu tenue par le marché obligataire", "Share of middle-reading debt held through bonds"),
    ("DtBankShare", "mes", "Part tenue par les banques", "Share held by banks"),
    ("DtPrivPlusShare", "mes", "Part du crédit privé, placements privés compris", "Private credit share, private placements included"),
    ("DtDirSecured", "mes", "Dette directe garantie par des GPU ou des centres de données", "Direct debt secured on GPUs or data centers"),
    ("DtDirOff", "mes", "Dette directe hors bilan", "Direct debt off balance sheet"),
    ("DtGpu", "mes", "Dette garantie par des GPU, lecture du milieu, Md\\$", "GPU-secured debt, middle reading, \\$bn"),
    ("DtGpuTenor", "mes", "Durée moyenne connue de la dette garantie par des GPU, années", "Known average tenor of GPU-secured debt, years"),
    ("DtDueShare", "mes", "Dette d'échéance connue due avant 2031", "Debt of known maturity due before 2031"),
    ("DtBisOurs", "mes", "Obligations des géants du \\emph{cloud}, janvier à septembre 2026, Md\\$", "Hyperscaler bonds, January to September 2026, \\$bn"),
    ("DtBis", "rap", "La même grandeur selon la BRI, Md\\$", "The same quantity per the BIS, \\$bn"),
    ("McLabsMin", "mes", "Part des deux laboratoires, plus bas (non retenue)", "Share of the two labs, lowest (not retained)"),
    ("McLabsMax", "mes", "Part des deux laboratoires, plus haut (non retenue)", "Share of the two labs, highest (not retained)"),
]


def proof_table(n: dict[str, str], lang: str) -> str:
    """Write the appendix table of key numbers with their proof status, as a LaTeX longtable.

    Parameters
    ----------
    n : dict of str to str
        The numbers, as returned by :func:`build` for the same language.
    lang : {"fr", "en"}
        The language of the caption, the headers and the labels.

    Returns
    -------
    str
        The LaTeX source of the table, one line per entry of ``ROWS``, ending with a newline.

    Raises
    ------
    KeyError
        When a key of ``ROWS`` is missing from ``n``.

    Notes
    -----
    The status of each row is the LaTeX macro named by its tag (``mes`` measured, ``rap`` reported,
    ``est`` estimated), defined by the report.
    """
    fr = lang == "fr"
    head = ("Les nombres clés et leur statut de preuve" if fr else "Key numbers and their proof status")
    lines = ["% GENERATED by report/tools/gen_numbers.py; do not edit.",
             "\\begin{longtable}{@{}p{0.62\\linewidth}rl@{}}",
             f"\\caption{{{head}}}\\label{{tab:tab-preuves}}\\\\",
             "\\toprule " + ("Nombre & Valeur & Statut" if fr else "Number & Value & Status") + "\\\\ \\midrule\\endfirsthead",
             "\\toprule " + ("Nombre & Valeur & Statut" if fr else "Number & Value & Status") + "\\\\ \\midrule\\endhead",
             "\\bottomrule\\endlastfoot"]
    for k, tag, lfr, len_ in ROWS:
        lines.append(f"{lfr if fr else len_} & {n[k]} & \\{tag}\\\\")
    lines.append("\\end{longtable}")
    return "\n".join(lines) + "\n"


def main() -> None:
    """Write ``gen/<lang>/nombres.tex`` and ``gen/<lang>/tab-preuves.tex`` for French and English."""
    for lang in ("fr", "en"):
        out = HERE / "gen" / lang
        out.mkdir(parents=True, exist_ok=True)
        n = build(lang)
        lines = ["% GENERATED by report/tools/gen_numbers.py from results/measures.json; do not edit."]
        lines += [f"\\newcommand{{\\N{k}}}{{{v}}}" for k, v in sorted(n.items())]
        (out / "nombres.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (out / "tab-preuves.tex").write_text(proof_table(n, lang), encoding="utf-8")
    print("wrote gen/{fr,en}/nombres.tex and tab-preuves.tex")


if __name__ == "__main__":
    main()
