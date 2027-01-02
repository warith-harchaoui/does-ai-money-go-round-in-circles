"""Les nombres du papier 2, lus dans le dépôt does-ai-money-go-round-in-circles.

Le dépôt fait foi : les figures et la vérification du texte (verifier_nombres.py) prennent ici chacun
de leurs nombres, sans en recopier aucun. Le chemin du dépôt vient de la variable CSAI_DEPOT, sinon
~/does-ai-money-go-round-in-circles. Après un « make results debt cascade » dans le dépôt, relancer
build.py suffit à mettre les figures à jour ; la vérification signale toute phrase que le dépôt dément.
"""
import csv
import json
import os
import sys
from pathlib import Path

DEPOT = Path(os.environ.get("CSAI_DEPOT", Path(__file__).resolve().parents[2]))
RES = DEPOT / "results"
sys.path.insert(0, str(DEPOT / "src"))
from csai.conventions import STUDY_DATE, init_logging
from csai.measures import TRANCHE_OF

# every script of the paper imports this module: its messages go out through os_helper from here on
init_logging()

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")


def _json(nom):
    with open(RES / nom, encoding="utf-8") as f:
        return json.load(f)


def _csv(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fr(x, nd=1):
    """Nombre à la française : virgule décimale, espace fine insécable pour les milliers."""
    s = f"{x:,.{nd}f}".replace(",", " ").replace(".", ",")
    return s


def date_fr(iso):
    """Date ISO (2026-12-28) en toutes lettres : 28 décembre 2026."""
    a, m, j = (int(x) for x in iso.split("-"))
    return f"{j}{'er' if j == 1 else ''} {MOIS[m - 1]} {a}"


# Date d'étude du relevé, celle de csai.conventions, que les pieds de figure et les cartouches impriment.
ETUDE = date_fr(STUDY_DATE)


def pct(x, nd=1):
    """Part (entre 0 et 1) en pourcentage à la française, sans le signe."""
    return fr(100 * x, nd)


M = _json("measures.json")
D = _json("debt.json")
C = _json("cascade.json")
H1 = M["deterministic"]["H1_mid"]
MC = M["montecarlo"]

# Flux du relevé, pour les montants et les dates du triangle de la figure 1.
FLUX = {r["flow_id"]: r for r in _csv(DEPOT / "data" / "flows_companies.csv")}
COUCHE_DE = {r["id"]: r["layer"] for r in _csv(DEPOT / "data" / "nodes.csv")}
COUCHES = {}
for r in _csv(DEPOT / "data" / "nodes.csv"):
    COUCHES[r["layer"]] = COUCHES.get(r["layer"], 0) + 1


def flux(fid):
    """Montant central d'un flux du relevé, en milliards de dollars."""
    return float(FLUX[fid]["stock_mid"] or 0) + float(FLUX[fid]["yearly_mid"] or 0)


def mois_flux(fid):
    """Mois et année d'un flux du relevé, en toutes lettres : mai 2025."""
    a, m = FLUX[fid]["date"].split("-")[:2]
    return f"{MOIS[int(m) - 1]} {a}"


# Achats d'une couche à l'autre (lignes : acheteur, colonnes : vendeur), en milliards de dollars.
ACHATS = {r["source_layer"]: {k: float(v) for k, v in r.items() if k != "source_layer"}
          for r in _csv(RES / "tables" / "layers_purchase_H1_mid.csv")}
PARTICIPATIONS = {r["source_layer"]: {k: float(v) for k, v in r.items() if k != "source_layer"}
                  for r in _csv(RES / "tables" / "layers_investment_H1_mid.csv")}

# Argent public en cours, par nature et par couche : nombre de flux et montants.
PUBLIC_N = {r["money_type"]: {k: int(v) for k, v in r.items() if k != "money_type"}
            for r in _csv(RES / "tables" / "states_count_type_layer.csv")}
PUBLIC_BN = {r["money_type"]: {k: float(v) for k, v in r.items() if k != "money_type"}
             for r in _csv(RES / "tables" / "states_by_type_layer.csv")}

# Exposition des vendeurs : promesses reçues des deux laboratoires et valeur de l'entreprise.
EXPO = {r["target"]: {k: float(v) if k not in ("label", "layer", "region", "value_measure") else v
                      for k, v in r.items() if k != "target" and v != ""}
        for r in _csv(RES / "tables" / "exposure_sellers_H1.csv")}

# Défauts simulés quand OpenAI cesse de payer, horizon d'un an, par entreprise et niveau de marché.
DEFAUTS = {}
# Comment chaque entreprise est testée : sur ses comptes publiés, ou par la règle de concentration faute de comptes.
TEST = {}
for r in _csv(RES / "cascade" / "firms.csv"):
    if r["scenario"] == "openai":
        TEST[r["company"]] = {"accounts": "comptes publiés", "concentration rule": "règle de concentration"}.get(
            r["tested"], r["tested"])
    if r["horizon_years"] == "1":
        DEFAUTS.setdefault(r["scenario"], {}).setdefault(r["company"], {})[float(r["refi"])] = (
            float(r["share_failed"]), float(r["lost_revenue_mean_bn_per_year"]))


def defaut(scenario, entreprise, refi):
    """Part des tirages où l'entreprise fait défaut dans l'année (0 si elle n'apparaît pas)."""
    return DEFAUTS.get(scenario, {}).get(entreprise, {}).get(refi, (0.0, 0.0))[0]


def perdu(scenario, entreprise):
    """Commandes perdues par an, en milliards de dollars, au plus fort des trois niveaux de marché."""
    return max(v[1] for v in DEFAUTS[scenario][entreprise].values())


def scenario(nom, refi, horizon=1):
    """Résultats agrégés d'un scénario de la cascade."""
    for s in C["scenarios"]:
        if s["scenario"] == nom and s["refi"] == refi and s["horizon_years"] == horizon:
            return s
    raise KeyError((nom, refi, horizon))


def variante(lecture, nom="both", refi=0.0, horizon=1):
    """Résultats agrégés d'un scénario sous une lecture des garanties de Broadcom et des prêts versés aux véhicules."""
    for r in _csv(RES / "cascade" / "guarantee_variants_scenarios.csv"):
        if (r["rvg_reading"], r["scenario"], float(r["refi"]), int(r["horizon_years"])) == (lecture, nom, refi, horizon):
            return {k: float(v) for k, v in r.items() if k not in ("rvg_reading", "scenario")}
    raise KeyError((lecture, nom, refi, horizon))


def _bornes(cle):
    """Plus petite et plus grande valeur d'une mesure sur les quatre jeux d'hypothèses (5e et 95e centiles)."""
    return (min(MC[h][cle]["p05"] for h in MC), max(MC[h][cle]["p95"] for h in MC))


LEND = {r["lender_id"]: r for r in _csv(RES / "debt" / "lenders.csv")}
_regions = {}
for r in LEND.values():
    _regions[r["region"]] = _regions.get(r["region"], 0.0) + float(r["bn_mid_counted"] or 0)
# dette directe (rattachée à l'IA) dont les créanciers ne sont pas publiés, région « world » du dépôt
_directe_non_publiee = sum(
    float(r["bn_mid"] or 0) for r in _csv(RES / "debt" / "instruments.csv")
    if r["counted"] == "True" and r["ai_link"] == "direct" and LEND[r["lender_id"]]["region"] == "world")


# Cartes 1 et 2 : corridors d'achats entre pays, argent public reçu (carte 1) ou émis (carte 2), participations privées.
_PAYS = {r["id"]: r["country_en"] for r in _csv(DEPOT / "data" / "nodes.csv")}
CORRIDORS = {}
for _i, _r in FLUX.items():
    if _r["kind"] == "purchase" and _r["current"] == "True" and flux(_i) > 0:
        _a, _b = _PAYS[_r["source"]], _PAYS[_r["target"]]
        if _a and _b and _a != _b:
            CORRIDORS[(_a, _b)] = CORRIDORS.get((_a, _b), 0.0) + flux(_i)
PUBLIC_RECU, PUBLIC_EMIS, ETAT_A_ETAT = {}, {}, {}
for _r in _csv(DEPOT / "data" / "flows_states.csv"):
    _m = float(_r["stock_mid"] or 0) + float(_r["yearly_mid"] or 0)
    # une entreprise qui paie un État (SMIC rachetant en actions les parts publiques de SMNC) n'est pas de l'argent
    # public, comme dans csai.measures.states et les figures du dépôt
    if _r["current"] != "True" or _m <= 0 or _r["direction"] == "entreprise_vers_pays":
        continue
    _c = {"United States": "USA"}.get(_r["country_en"], _r["country_en"])
    # une tranche (S061) est déjà comptée dans sa promesse (S057) : le pays émetteur ne la compte qu'une fois
    if _r["flow_id"] not in TRANCHE_OF:
        for _e in (("France", "United Arab Emirates") if _c == "France and UAE" else (_c,)):
            PUBLIC_EMIS[_e] = PUBLIC_EMIS.get(_e, 0.0) + _m / (2 if _c == "France and UAE" else 1)
    if _r["company"] in ("etats_unis", "investai"):   # promesse publique sans entreprise destinataire (S057, InvestAI)
        ETAT_A_ETAT[_c] = ETAT_A_ETAT.get(_c, 0.0) + _m
    elif _PAYS.get(_r["company"]):
        PUBLIC_RECU[_PAYS[_r["company"]]] = PUBLIC_RECU.get(_PAYS[_r["company"]], 0.0) + _m
PRIVE_RECU, PRIVE_EMIS = {}, {}
for _i, _r in FLUX.items():
    if _r["kind"] == "investment" and _r["current"] == "True" and flux(_i) > 0:
        for _d, _n in ((PRIVE_RECU, _r["target"]), (PRIVE_EMIS, _r["source"])):
            if _PAYS[_n]:
                _d[_PAYS[_n]] = _d.get(_PAYS[_n], 0.0) + flux(_i)
_ACTIFS = {c for c in _PAYS.values() if c}
EUROPE = {"France", "Germany", "Netherlands", "Italy", "Spain", "United Kingdom", "European Union", "Sweden", "Finland",
          "Denmark", "Belgium", "Austria", "Ireland", "Poland", "Czech Republic", "Portugal", "Norway", "Switzerland",
          "Luxembourg", "Malta", "Slovenia", "Serbia", "Albania"}
GOLFE = {"Saudi Arabia", "United Arab Emirates", "Qatar", "Kuwait", "Oman"}

# Les nombres que le texte et les figures citent, chacun avec sa provenance dans le dépôt.
N = {
    "flux": M["inventory"]["flows"],
    "flux_en_cours": M["inventory"]["current"],
    "entreprises": M["inventory"]["companies"],
    "flux_publies": M["inventory"]["proof_counts_current"]["reported"],
    "flux_estimes": M["inventory"]["proof_counts_current"]["estimated"],
    "flux_muets": M["inventory"]["proof_counts_current"]["undisclosed"],
    "achats": H1["total_purchases"],
    "aller_retour_bn": H1["roundtrip_dollars"],
    "aller_retour": H1["roundtrip_share_of_purchases"],
    "aller_retour_bornes": _bornes("roundtrip_share_of_purchases"),
    "aller_retour_an": M["roundtrip_variants"]["yearly"]["roundtrip_share_default_5y"],
    "aller_retour_an_3": M["roundtrip_variants"]["yearly"]["roundtrip_share_default_3y"],
    "aller_retour_an_8": M["roundtrip_variants"]["yearly"]["roundtrip_share_default_8y"],
    "duree_publiee_bn": M["roundtrip_variants"]["yearly"]["published_duration_promises_bn"],
    "garantie_nvidia_bn": M["roundtrip_variants"]["nvidia_guarantee_bn"],
    "aller_retour_garantie": M["roundtrip_variants"]["roundtrip_share_with_nvidia_guarantee"],
    "finn_max": max(_bornes("fci_all_money")[1], H1["fci_all_money"]),
    "finn_achats_max": max(M["deterministic"][k]["fci_purchases_only"] for k in M["deterministic"]),
    "leontief": H1["leontief_roundtrip_share"],
    "leontief_bornes": _bornes("leontief_roundtrip_share"),
    "multiplicateur": H1["leontief_multiplier"],
    "tirages": M["conventions"]["n_draws"],
    "investissements": M["investment_links"]["investments_current"],
    "investissements_lies": M["investment_links"]["linked_by_trade"],
    "investissements_lies_dollars": M["investment_links"]["linked_share_dollars"],
    "anthropic_promesses": M["labs_balance"]["anthropic"]["declared_commitments_bn"],
    "anthropic_12m": M["labs_balance"]["anthropic"]["due_next_12m_bn"],
    "anthropic_rythme": M["labs_balance"]["anthropic"]["run_rate_revenue_bn"],
    "anthropic_9m": M["labs_balance"]["anthropic"]["revenue_9m_bn"],
    "anthropic_9m_an": M["labs_balance"]["anthropic"]["revenue_9m_annualised_bn"],
    "anthropic_12m_sur_9m_an": M["labs_balance"]["anthropic"]["due_12m_over_revenue_9m_annualised"],
    "openai_promesses": M["labs_balance"]["openai"]["declared_commitments_bn"],
    "openai_rythme": M["labs_balance"]["openai"]["run_rate_revenue_bn"],
    "openai_annee_sur_revenu": M["labs_balance"]["openai"]["yearly_commitment_over_run_rate"],
    "oracle_part_labs": EXPO["oracle"]["labs_share_of_inflow"],
    "expo_nvidia": EXPO["nvidia"]["labs_over_value_mid"],
    "lignes_dette": D["inventory"]["rows"],
    "lignes_comptees_dette": D["inventory"]["rows_counted_as_debt"],
    "expo_coreweave": EXPO["coreweave"]["labs_over_value_mid"],
    "expo_coreweave_ferme": EXPO["coreweave"]["labs_over_value_low"],
    "dette": D["totals"]["ai_debt"]["mid"],
    "dette_bas": D["totals"]["ai_debt"]["low"],
    "dette_haut": D["totals"]["ai_debt"]["high"],
    "dette_directe": D["totals"]["ai_debt_direct_mid"],
    "part_obligataire": D["shares_mid"]["by_lender_type"]["bond_market"],
    "part_banques": D["shares_mid"]["by_lender_type"]["bank"],
    "banques_directe": D["shares_mid"]["direct_only"]["by_lender_type"]["bank"],
    "credit_prive_directe": D["shares_mid"]["direct_only"]["private_credit_strict"],
    "gages_directe": D["shares_mid"]["direct_only"]["gpu_or_data_center"],
    "jpmorgan_bn": float(LEND["jpmorgan"]["bn_mid_counted"]),
    "jpmorgan_prets": int(float(LEND["jpmorgan"]["n_rows"])),
    "prets_puces_bn": D["gpu_secured"]["bn_mid"],
    "prets_puces_duree": D["gpu_secured"]["weighted_tenor_years"],
    "coreweave_dette": D["maturities"]["filings"]["coreweave"]["total"],
    "coreweave_avant_2031": D["maturities"]["filings"]["coreweave"]["share_by_end_2030"],
    "coreweave_avec_promoteurs": D["by_borrower"]["coreweave"]["debt_mid"],
    "coreweave_promoteurs": D["by_borrower"]["coreweave"]["off_balance_mid"],
    "coreweave_dette_sur_valeur": D["by_borrower"]["coreweave"]["debt_mid_over_value"],
    "coreweave_dette_sur_promesses": D["by_borrower"]["coreweave"]["debt_mid_over_labs_promises_mid"],
    "oracle_dette": D["by_borrower"]["oracle"]["debt_mid"],
    "oracle_hors_bilan": D["by_borrower"]["oracle"]["off_balance_mid"],
    "anthropic_dette": D["by_borrower"]["anthropic"]["debt_mid"],
    "anthropic_non_tire": D["by_borrower"]["anthropic"]["undrawn_high"],
    "preteurs_europeens": _regions.get("europe", 0.0),
    "porteurs_non_publies": _regions.get("world", 0.0),
    "directe_non_publiee": _directe_non_publiee,
    "labos_materiel": ACHATS["models"]["hardware"],
    "labos_calcul": ACHATS["models"]["compute"],
    "calcul_materiel": ACHATS["compute"]["hardware"],
    "participations_calcul_labos": PARTICIPATIONS["compute"]["models"],
    "participations_materiel_labos": PARTICIPATIONS["hardware"]["models"],
    "achats_hors_figure": H1["total_purchases"] - ACHATS["models"]["hardware"] - ACHATS["models"]["compute"]
    - ACHATS["compute"]["hardware"],
    "couches": COUCHES,
    "publics_en_cours": sum(sum(v.values()) for v in PUBLIC_N.values()),
    "subventions_materiel_bn": PUBLIC_BN["subsidy"]["hardware"],
    "subventions_materiel_n": PUBLIC_N["subsidy"]["hardware"],
    "subventions_n": sum(PUBLIC_N["subsidy"].values()),
    "participations_publiques_labos_n": PUBLIC_N["equity_or_commitment"]["models"],
    "participations_publiques_labos_bn": PUBLIC_BN["equity_or_commitment"]["models"],
    # dont le montant est publié ou estimé à partir des sources
    "participations_publiques_labos_chiffrees": sum(
        1 for r in _csv(DEPOT / "data" / "flows_states.csv")
        if r["current"] == "True" and r["money_type"] == "equity_or_commitment" and r["proof"] != "undisclosed"
        and COUCHE_DE.get(r["company"]) == "models"),
    "chine_vers_usa": {r["source_region"]: float(r["usa"]) for r in _csv(RES / "tables" / "regions_all_H1_mid.csv")}["chine"],
    "recettes_an": M["roundtrip_variants"]["yearly"]["receipts_per_year_bn"],
    "materiel_perdu_an": scenario("openai", 1.0)["lost_hardware_bn_per_year_p50"],
    # Broadcom, Nvidia et AMD, les trois concepteurs de puces de la figure 6 : la somme de leurs commandes perdues
    # (moyennes des tirages, entreprise par entreprise), plus haute que la médiane de toute la couche matériel
    "puces_trois_perdu_an": sum(perdu("openai", k) for k in ("broadcom", "nvidia", "amd")),
    # les deux laboratoires en défaut, marché fermé, un an : part des tirages où Broadcom tombe quand ses garanties de
    # valeur résiduelle ne sont pas appelées dans l'horizon (results/cascade/guarantee_variants.csv, lecture none)
    "broadcom_deux_sans_garanties": next(
        float(r["share_failed"]) for r in _csv(RES / "cascade" / "guarantee_variants.csv")
         if r["rvg_reading"] == "none" and r["scenario"] == "both" and r["horizon_years"] == "1"
         and float(r["refi"]) == 0.0 and r["company"] == "broadcom"),
    # les deux laboratoires en défaut, marché fermé, un an : part des tirages où Broadcom tombe quand ses garanties
    # couvrent chaque baie prévue dans l'horizon, livrée à un locataire qui ne paie plus (lecture haute, filed)
    "broadcom_deux_garanties_hautes": next(
        float(r["share_failed"]) for r in _csv(RES / "cascade" / "guarantee_variants.csv")
         if r["rvg_reading"] == "filed" and r["scenario"] == "both" and r["horizon_years"] == "1"
         and float(r["refi"]) == 0.0 and r["company"] == "broadcom"),
    "dette_en_defaut": scenario("openai", 0.0)["debt_in_default_mid_p5_p50_p95"][1],
    # les deux laboratoires en défaut, marché fermé, un an : dette des véhicules hors bilan qu'aucune autre entreprise ne
    # rembourse à leur place, puis le total avec la dette en défaut (médiane, 95e centile). Chaque valeur est un couple :
    # les baies livrées au dernier dépôt de Broadcom (« started »), puis l'argent versé à la date d'étude (« to_date »)
    "vehicules_deux": tuple(variante(k)["lab_vehicles_mid"] for k in ("started", "to_date")),
    "dette_avec_vehicules_deux": tuple(variante(k)["debt_in_default_with_vehicles_mid_p50"]
                                       for k in ("started", "to_date")),
    "dette_avec_vehicules_deux_p95": tuple(variante(k)["debt_in_default_with_vehicles_mid_p95"]
                                           for k in ("started", "to_date")),
    "dette_en_defaut_non_publiee": scenario("openai", 0.0)["unpublished_holders_mid_p50"],
    # les deux laboratoires en défaut, marché fermé, un an : dette en défaut (médiane, 95e centile)
    "dette_en_defaut_deux": scenario("both", 0.0)["debt_in_default_mid_p5_p50_p95"][1],
    "dette_en_defaut_deux_p95": scenario("both", 0.0)["debt_in_default_mid_p5_p50_p95"][2],
    # paiements anticipés annoncés par CoreWeave pour le trimestre suivant, et le défaut de CoreWeave sans eux
    "prepaiements_coreweave": float(next(r for r in _csv(DEPOT / "data" / "cascade" / "finances.csv")
                                         if r["company"] == "coreweave")["prepay_next_bn"]),
    "coreweave_sans_prepaiements": next(w for w in C["without_prepayments"]
                                        if w["scenario"] == "openai")["share_failed"]["coreweave"],
    # part des achats en cours écrite par OpenAI et Anthropic (montants centraux, comme total_purchases)
    "deux_labos_part_achats": sum(flux(i) for i, r in FLUX.items() if r["kind"] == "purchase" and r["current"] == "True"
                                  and r["source"] in ("openai", "anthropic"))
    / sum(flux(i) for i, r in FLUX.items() if r["kind"] == "purchase" and r["current"] == "True"),
    # cartes 1 et 2
    "corridors": CORRIDORS,
    "corridors_n": len(CORRIDORS),
    "corridors_bn": sum(CORRIDORS.values()),
    "public_recu_bn": sum(PUBLIC_RECU.values()),
    "public_recu_pays": len(PUBLIC_RECU),
    "prive_recu_bn": sum(PRIVE_RECU.values()),
    "prive_recu_pays": len(PRIVE_RECU),
    "public_emis_bn": sum(PUBLIC_EMIS.values()),
    "public_emis_pays": len(PUBLIC_EMIS),
    "prive_emis_bn": sum(PRIVE_EMIS.values()),
    "prive_emis_pays": len(PRIVE_EMIS),
    "pays_sans_investissement": len(_ACTIFS - set(PUBLIC_EMIS) - set(PRIVE_EMIS)),
    "pays_sans_flux_carte1": len(_ACTIFS - {c for k in CORRIDORS for c in k} - set(PUBLIC_RECU) - set(PRIVE_RECU)),
    "public_emis": PUBLIC_EMIS,
    "prive_emis": PRIVE_EMIS,
    "etat_a_etat": ETAT_A_ETAT,
    "europe_public_emis": sum(v for c, v in PUBLIC_EMIS.items() if c in EUROPE),
    "europe_prive_emis": sum(v for c, v in PRIVE_EMIS.items() if c in EUROPE),
    "golfe_public_emis": sum(v for c, v in PUBLIC_EMIS.items() if c in GOLFE),
    "golfe_prive_emis": sum(v for c, v in PRIVE_EMIS.items() if c in GOLFE),
    # sensibilité de la part d'aller-retour : médianes extrêmes des quatre jeux d'hypothèses, part estimée en valeur
    "aller_retour_medianes": (min(MC[h]["roundtrip_share_of_purchases"]["median"] for h in MC),
                              max(MC[h]["roundtrip_share_of_purchases"]["median"] for h in MC)),
    "jeux_hypotheses": len(MC),
    "achats_estimes": M["proof_mix_current_purchases_H1"]["estimated_share"],
    "participations_estimees": M["proof_mix_current_investments"]["estimated_share"],
}
