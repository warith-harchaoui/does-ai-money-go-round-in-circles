# Dictionnaire des données

Chaque table de `data/` et de `results/`, colonne par colonne. Les montants sont en milliards de dollars. Les tables
de `results/` sont calculées à partir de `data/` par `make all` ; rien n'y est modifié à la main.

## `nodes.csv` (80 lignes, une par entreprise)

| colonne | sens |
|---|---|
| `id` | identifiant repris dans toutes les tables de flux |
| `label` | nom affiché |
| `role_en`, `role_fr` | le métier de l'entreprise, tel que le relevé l'écrit |
| `region`, `region_en` | usa, canada, inde, europe, golfe, chine, taiwan ou coree |
| `layer`, `layer_fr` | matériel, calcul, modèles ou usages  |
| `layer_note` | la raison du choix de la couche |
| `value_measure` | capitalisation, valorisation (dernier tour privé), actifs, aucune |
| `value_bn_usd` | valeur en milliards de dollars à la date `value_date` (clôture du 20 novembre 2026 pour les cotées) |
| `value_source_url` | source de la valeur |

## `flows_companies.csv` (un flux documenté entre deux entreprises par ligne, 552)

| colonne | sens |
|---|---|
| `flow_id` | identifiant stable : C… et A… pour les flux entre entreprises |
| `source`, `target` | qui paie, qui est payé : l'acheteur paie le vendeur, l'investisseur paie l'investi |
| `kind` | `purchase` (biens, services, calcul, licences) ou `investment` (participation, obligation convertible, engagement de prise de participation) |
| `amount_text_en`, `amount_text_fr` | le montant tel que le relevé l'écrit |
| `stock_low/mid/high` | partie ponctuelle du montant, en milliards de dollars |
| `yearly_low/mid/high` | partie annuelle, en milliards de dollars par an |
| `disclosed` | faux quand le montant n'est pas publié (« n.p. ») |
| `proof` | `reported` (rapporté : publié tel quel), `estimated` (estimé : « ≈ », calcul d'un analyste ou le nôtre), `undisclosed` (non publié) |
| `bound` | `exact`, `ceiling` (« jusqu'à »), `floor` (« au moins », « plus de »), `range`, `mixed`, `partial`, `with_high` (« X (jusqu'à Y) » : Y n'est que la valeur haute) |
| `partial` | vrai quand une partie publiée s'accompagne d'une partie non publiée |
| `year` | année de l'événement dont vient le montant |
| `date` | date la plus précise de cet événement : `AAAA-MM-JJ`, sinon `AAAA-MM`, sinon `AAAA` quand aucune source n'en dit plus |
| `date_kind` | ce que marque la date : `announced` (annonce), `signed` (signature), `closed` (clôture), `filed` (dépôt d'un document, dont la période peut être l'année d'avant), `reported` (premier article daté), `awarded` (attribution d'un contrat ou d'une aide publique) |
| `date_source_url` | la source qui porte la date (souvent celle de la ligne) |
| `status` | actif, réduit, annoncé, évoqué, pourparlers, passé (en anglais dans la table) |
| `current` | vrai pour actif, réduit et annoncé |
| `confidence` | haute, moyenne, faible : la confiance du relevé dans l'existence du flux tel que décrit |
| `cross_border` | vrai quand les deux entreprises sont dans deux zones différentes |
| `source_region`, `target_region`, `source_layer`, `target_layer` | repris de `nodes.csv` |
| `source_url` | la source primaire ou de presse |
| `calculation_en`, `calculation_fr` | comment le montant a été obtenu |

**Bas, central, haut.** Le bas ne garde que l'argent ferme : un plafond compte zéro, un plancher son plancher,
une fourchette son bas. Le central est le chiffre que la source met en avant (le plafond pour « jusqu'à », le
milieu d'une fourchette). Le haut prend chaque plafond à sa valeur. Un plancher reste à son plancher dans les
trois cas, puisque rien ne documente davantage.

**Flux annuels.** Un montant annuel compte pour H années. La convention du relevé est H = 1. Tout résultat qui
dépend de H est donné pour H = 1 et H = 5 (la durée des plus gros engagements pluriannuels).

## `flows_states.csv` (un flux impliquant un État ou un véhicule public par ligne, 142)

| colonne | sens |
|---|---|
| `flow_id` | de S001 à S136 (identifiants stables) |
| `country`, `country_en`, `country_fr` | le pays (ou l'Union européenne) |
| `vehicle`, `vehicle_en`, `vehicle_fr` | le gouvernement, le ministère, la banque publique ou le fonds souverain qui paie |
| `company` | l'identifiant de l'entreprise (ou `etats_unis`, `campus` pour un engagement d'État à État ou un projet public) |
| `direction` | pays_vers_entreprise (l'État paie une entreprise), entreprise_vers_pays, pays_vers_pays |
| `kind` | achat ou investissement, comme dans la table des entreprises |
| `nature_en`, `nature_fr` | subvention, contrat public, participation, portefeuille coté, total national… |
| `money_type` | nos cinq classes : `subsidy` (subvention), `public_purchase` (achat public), `equity_or_commitment` (participation ou engagement), `portfolio` (portefeuille coté), `national_purchases` (achats d'un pays) |
| colonnes de montant | comme dans la table des entreprises |
| `year`, `date`, `date_kind`, `date_source_url` | comme dans la table des entreprises |
| `status`, `current`, `confidence`, `source_url`, `note_en`, `note_fr` | comme dans la table des entreprises |

`national_purchases` n'est pas de l'argent public : c'est ce que les entreprises d'un pays achètent à des vendeurs
étrangers, additionné à partir de ce que les vendeurs déclarent vendre dans ce pays (la Chine, dix vendeurs). Ces
flux restent à part dans tout compte de l'argent public.

## `external_anchors.csv` (159 lignes, les nombres pris hors des flux)

| colonne | sens |
|---|---|
| `key` | nom utilisé par le code (par exemple `openai_run_rate`, `hyperscalers_bonds_2026`) |
| `value`, `unit` | le nombre et son unité (milliards de dollars, part, nombre…) |
| `date` | la date à laquelle le nombre se rapporte |
| `proof` | `reported` (rapporté) ou `estimated` (estimé), comme dans les tables de flux |
| `source_title`, `source_url` | le document déposé, le communiqué ou l'article |
| `quote_or_note` | la phrase de la source, ou la façon dont le nombre a été lu |

## `hyperscaler_cash.csv` (55 lignes, une par entreprise et par trimestre depuis 2024)

Refait par `python tools/sec_cash.py` à partir des données XBRL de la SEC gardées dans `data/sec/` (récupérées le
3 décembre 2026). Le tableau des flux de trésorerie d'un 10-Q court depuis le début de l'exercice : un trimestre est
le montant sur trois mois quand il est déposé, sinon le cumul depuis le début de l'exercice moins celui du trimestre
précédent.

| colonne | sens |
|---|---|
| `company` | le nœud du relevé (`google` pour Alphabet) |
| `filer` | l'entreprise qui dépose ses comptes à la SEC |
| `period_end` | dernier jour du trimestre de l'exercice (ceux d'Oracle finissent en février, mai, août et novembre) |
| `ocf_bn` | flux de trésorerie d'exploitation, en milliards de dollars |
| `capex_bn` | achats d'immobilisations tels que déposés, bruts, en milliards de dollars (hors contrats de location-financement) |
| `fcf_bn` | `ocf_bn` moins `capex_bn` |
| `capex_concept` | le concept XBRL lu pour `capex_bn` |
| `form`, `accession`, `source_url` | le dernier dépôt qui donne le trimestre, et son dossier sur EDGAR |

## `results/`

`results/measures.json` contient chaque nombre cité dans le rapport, avec les conventions ci-dessus.
`results/tables/*.csv` contient les tables que lisent les figures et le rapport. `results/tables/montecarlo_*.csv`
contient les 2 000 tirages de chaque scénario d'incertitude (graine aléatoire 20261122).
`results/tables/lab_chain_H1.csv` donne, pour chacun des deux laboratoires et chaque vendeur auquel il achète, ce
que le laboratoire promet (`promised_mid`, `promised_low`, un an pour les contrats annuels), sa part dans tout ce que
les acheteurs du relevé promettent à ce vendeur (`share_of_seller_inflow`) et la promesse rapportée à la valeur du
vendeur (`promised_over_value`).


## `debt/instruments.csv` (206 lignes, une par instrument de dette, ligne de crédit, garantie ou engagement de loyer)

| colonne | sens |
|---|---|
| `debt_id` | D001 à D100 |
| `final_borrower` | l'entreprise dont l'argent construit la capacité d'IA et dont les paiements le remboursent : un identifiant de `data/nodes.csv`, ou `firmus`, `sharonai` (hors des 80 entreprises), ou `undisclosed` quand l'emprunteur n'est pas nommé |
| `borrower_vehicle`, `vehicle_label` | l'emprunteur juridique quand c'est un véhicule (coentreprise, SPV, promoteur, mineur), sinon vide |
| `instrument` | la nature de l'instrument, en code anglais : obligations (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), prêts (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), crédit de fournisseur ou de client (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), garanties (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) et `lease` (bail) |
| `layer` | `debt` (dû aujourd'hui : la seule couche jamais additionnée comme dette), `undrawn` (non tiré), `contingent` (garantie), `lease_commitment` (loyers de baux pas encore commencés), `repaid` (remboursé), `converted` (converti), `talks` (en discussion) |
| `ai_link` | `direct` (prêt sur GPU, véhicule de centre de données, dette d'un néo-cloud ou d'un laboratoire, ou obligation que l'émetteur lie à sa capacité d'IA), `ai_era` (dette générale d'un grand investisseur émise depuis sept. 2025), `legacy` (dette plus ancienne du même bilan) |
| `lender_id`, `lender_type` | le prêteur (voir `lenders.csv`) et son rôle sur la ligne : banque, crédit privé, marché obligataire, fournisseur, bailleur, véhicule, non publié |
| `private_placement` | vrai pour les obligations placées sous la règle 144A ou en privé (souvent ancrées par un gérant d'actifs) |
| `lenders_named` | les banques ou investisseurs que la source nomme |
| `amount_text`, `currency` | le montant tel que la source le donne, dans sa devise (dollar sauf mention) |
| `as_of` | date du montant ; les devises sont converties au taux BCE de cette date |
| `issue_date`, `maturity`, `maturity_first`, `maturity_last` | dates publiées ; première et dernière année d'échéance |
| `tranche_keys` | liens vers `tranches.csv` (séparés par `;`) quand la fiche de prix donne chaque tranche |
| `coupon_or_margin` | coupon, marge ou taux effectif publiés |
| `collateral` | aucune, GPU, centre de données, équipement, loyers, actions, compte en espèces, tous actifs, non publiée, ou une courte description quand la garantie est particulière (par exemple les puces et les baux qu'elles servent) |
| `guarantor` | le garant (garantie de valeur résiduelle de Meta, garanties de Google, garantie de Nvidia) |
| `off_balance` | vrai quand la dette n'est pas au bilan de l'emprunteur final |
| `recourse_to_final_borrower` | recours entier, limité, nul, ou sa forme |
| `status`, `confidence` | active, remboursée, en discussion ; haute, moyenne, faible |
| `source_type` | `primary` (dépôt réglementaire, fiche de prix, communiqué de l'emprunteur ou du prêteur) ou `press` (presse) |
| `quote_checked` | `document_read` (page ouverte) ou `search_snippet` (citation tirée d'un résultat de recherche) |
| `source_title`, `source_url`, `source_date`, `quote` | la source et une courte citation exacte |
| `note_en`, `note_fr` | comment le montant est obtenu, en anglais et en français |

## Autres fichiers de la dette

| fichier | contenu |
|---|---|
| `lenders.csv` | 38 prêteurs : identifiant, nom, type par défaut, région, `dataset_node` quand le prêteur est l'une des 80 entreprises |
| `tranches.csv` | 203 tranches obligataires copiées des fiches de prix et des avis d'émission : émetteur, date, devise, année d'échéance, taux variable, principal (Md, devise locale), coupon |
| `maturities.csv` | échéanciers de remboursement des dépôts réglementaires (Oracle, CoreWeave, Meta, SpaceX) |
| `equity_raises.csv` | capital levé en bourse par les mêmes entreprises (hors relevé), pour la comparaison dette-capital |

## `results/debt/`

`instruments.csv` ajoute à `data/debt/instruments.csv` `stock_low/mid/high` (devise locale), `proof` (`reported`, `reported_converted`,
`estimated`), `bound`, `usd_per_unit`, `bn_low/mid/high` (dollars), `counted` (couche dette et statut actif),
`due_before_2031_share` (d'après les tranches, sinon les années d'échéance, sinon vide), `issue_year`. `tranches.csv`
ajoute la valeur en dollars à l'émission. `lenders.csv` ajoute le montant milieu que porte chaque prêteur.

## `results/debt.json` et les tables de la dette

`debt.json` : totaux (bas, milieu, haut), par emprunteur, parts (garantie, hors bilan, crédit privé, type de prêteur,
instrument), prêteurs, échéances, dette garantie par des GPU face à une durée de vie de 3 à 6 ans, garanties,
baux non commencés, dette face au capital ainsi qu'un recoupement avec le Bulletin 140 de la BRI. Tables :
`debt_by_borrower.csv`, `debt_by_lender.csv`, `debt_by_lender_type.csv`, `debt_by_collateral.csv`,
`debt_by_instrument.csv`, `debt_maturities_rows.csv`, `debt_maturities_filings.csv`, `debt_gpu_tenor.csv`,
`debt_contingent_leases_undrawn.csv`, `debt_vs_equity.csv`.
