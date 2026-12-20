# Dictionnaire des données

Chaque table de `data/` et de `results/`, colonne par colonne. Les montants sont en milliards de dollars. Les tables
de `results/` sont calculées à partir de `data/` par `make all` ; rien n'y est modifié à la main.

## `nodes.csv` (732 lignes, une par entreprise)

| colonne | sens |
|---|---|
| `id` | identifiant repris dans toutes les tables de flux |
| `label` | nom affiché |
| `role_en`, `role_fr` | le métier de l'entreprise, tel que le relevé l'écrit |
| `region`, `region_en` | zone de l'étude : usa, canada, inde, europe, golfe, chine, taiwan, coree, japon, singapour, israel ou australie |
| `country`, `country_en` | pays du siège (le dépôt décide, sinon le lieu de fondation), mêmes identifiants que `data/flags/` |
| `layer`, `layer_fr` | matériel, calcul, modèles ou usages  |
| `layer_note` | la raison du choix de la couche |
| `value_measure` | capitalisation, valorisation (dernier tour privé), dernier tour (valorisation non publiée : le montant levé, un plancher), chiffre d'affaires, aucune |
| `value_bn_usd` | valeur en milliards de dollars à la date `value_date` (clôture du 20 novembre 2026 pour les cotées) |
| `value_source_url` | source de la valeur |

## `flows_companies.csv` (un flux documenté entre deux entreprises par ligne, 1 503)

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

## `flows_nature_overrides.csv` (surcharges manuelles de la nature d'un montant)

`csai.nature` tire de règles la nature, la périodicité et l'horizon de chaque flux entre entreprises ; cette table
corrige les lignes que les règles classent mal, une ligne par flux. Une case vide garde la valeur des règles.

| colonne | sens |
|---|---|
| `flow_id` | le flux de `flows_companies.csv` |
| `amount_nature` | `paid`, `committed` ou `announced` |
| `horizon_years`, `horizon_source` | l'horizon en années et son origine (`published`, `end_date`, `default`, ou `none` pour l'ôter) |
| `source_url` | la source du flux |
| `quote` | les mots qui tranchent, copiés de la note `calculation_en` du flux, qui cite ou lit la source (`make check` les y retrouve) |
| `reason` | pourquoi les règles se trompent |

## `results/tables/flows_nature.csv` (une ligne par flux entre entreprises, 1 503)

Écrite par `make results` (`csai.nature`). Les colonnes reprises de `flows_companies.csv` gardent leur sens.

| colonne | sens |
|---|---|
| `amount_nature` | `paid` (versement : investissement clos, achat passé ou livré, achat annuel mesuré sur une période écoulée), `committed` (engagement : contrat signé, engagement déposé, bail, tranche d'investissement à venir), `announced` (annonce sans contrat : discussions, lettre d'intention, protocole d'accord, objectif d'échelle, licence d'export, offre) |
| `nature_rule` | la règle qui a donné la nature, de `r1` à `r6` (écrites dans `csai.nature.nature`), ou `override` |
| `bound`, `proof` | comme dans `flows_companies.csv` : un plafond vaut `ceiling` (ou `mixed` avec une part « up to »), une estimation `estimated` |
| `periodicity` | `one_off` (ponctuel), `yearly` (annuel), `both` (les deux), vide quand le montant n'est pas publié |
| `horizon_years` | durée d'une promesse en années, vide quand elle ne s'applique pas (montant versé, flux annuel sans terme publié) |
| `horizon_source` | `published` (une source publie la durée), `end_date` (une source donne la date de fin ; l'horizon court depuis la `date` du flux), `default` (aucune source ne donne l'une ou l'autre : les cinq ans de l'étude), vide. `csai.cascade` et `csai.measures` lisent les horizons `published` et `end_date`, jamais l'horizon `default` |

`results/measures.json` somme les flux en cours sous la clé `amount_nature`, en lecture médiane, un montant annuel
compté un an, en milliards de dollars. `by_nature_bn` et `by_nature_n` donnent les sommes et les nombres par nature,
`by_nature_and_kind_bn` les répartit par sorte de flux. `ceiling_bn`, `estimated_bn` et `yearly_bn` donnent ce qui
repose sur un plafond, sur une estimation et sur des flux annuels. Les trois se recouvrent parfois. `crosstab_bn`
croise chacun avec la nature.

## `flows_states.csv` (un flux impliquant un État ou un véhicule public par ligne, 371)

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

`results/measures.json` contient chaque nombre clé, avec les conventions ci-dessus.
`results/tables/*.csv` contient les tables que lisent les figures. `results/tables/montecarlo_*.csv`
contient les 2 000 tirages de chaque scénario d'incertitude (graine aléatoire 20261122).
`results/tables/lab_chain_H1.csv` donne, pour chacun des deux laboratoires et chaque vendeur auquel il achète, ce
que le laboratoire promet (`promised_mid`, `promised_low`, un an pour les contrats annuels), sa part dans tout ce que
les acheteurs du relevé promettent à ce vendeur (`share_of_seller_inflow`) et la promesse rapportée à la valeur du
vendeur (`promised_over_value`).


## `debt/instruments.csv` (403 lignes, une par instrument de dette, ligne de crédit, garantie ou engagement de loyer)

| colonne | sens |
|---|---|
| `debt_id` | D001 à D100 |
| `final_borrower` | l'entreprise dont l'argent construit la capacité d'IA et dont les paiements le remboursent : un identifiant de `data/nodes.csv`, ou `undisclosed` quand l'emprunteur n'est pas nommé |
| `borrower_vehicle`, `vehicle_label` | l'emprunteur juridique quand c'est un véhicule (coentreprise, SPV, promoteur, mineur), sinon vide |
| `instrument` | la nature de l'instrument, en code anglais : obligations (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), prêts (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), crédit de fournisseur ou de client (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), garanties (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) et `lease` (bail) |
| `layer` | `debt` (dû aujourd'hui : la seule couche jamais additionnée comme dette), `undrawn` (non tiré), `contingent` (garantie), `lease_commitment` (loyers de baux pas encore commencés), `repaid` (remboursé), `converted` (converti), `talks` (en discussion) |
| `ai_link` | `direct` (prêt sur GPU, véhicule de centre de données, dette d'un néo-cloud ou d'un laboratoire, ou obligation que l'émetteur lie à sa capacité d'IA), `ai_era` (dette générale d'un grand investisseur émise depuis sept. 2025), `legacy` (dette plus ancienne du même bilan) |
| `lender_id`, `lender_type` | le prêteur (voir `lenders.csv`) et son rôle sur la ligne : banque, crédit privé, marché obligataire, fournisseur, bailleur, véhicule, non publié |
| `private_placement` | vrai pour les obligations placées sous la règle 144A ou en privé (souvent ancrées par un gérant d'actifs) |
| `lenders_named` | les banques ou investisseurs que la source nomme |
| `amount_text`, `currency` | le montant tel que la source le donne, dans sa devise (dollar sauf mention) |
| `as_of` | date du montant ; les devises sont converties au taux BCE de cette date ; les monnaies du Golfe arrimées au dollar (riyals saoudien et qatarien, dirham émirien, dinar de Bahreïn, rial omanais), que la BCE ne publie pas, à leur parité fixe |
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
| `lenders.csv` | 78 prêteurs : identifiant, nom, type par défaut, région, `dataset_node` quand le prêteur est l'une des 732 entreprises |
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

## `dependence/` (le ratio de dépendance, en temps)

Le ratio de dépendance d'un dépendant envers un détenteur vaut `T_recovery / T_survival` (temps de rétablissement sur
temps de survie). Les deux durées sont en jours, toutes deux comptées du côté du dépendant. Le
numérateur mesure le délai dont le dépendant a besoin pour retrouver le service sans aide du détenteur (un autre
vendeur, sa propre capacité, ou le renoncement au service). Le dénominateur mesure combien de jours son activité se
poursuit après la décision de coupure (stock, parc installé, préavis, contrats en cours), un jour au moins. Les noms viennent de Simchi-Levi, Schmidt et Wei (*time to recover*,
HBR, 2014), de David et Edith Simchi-Levi (*time to survive* et test de résistance, HBR, 2020) et de la norme
ISO 22301:2019 (objectif de temps de rétablissement, durée maximale d'interruption admissible). Le ratio n'a pas de
seuil. Il se lit par son ordre de grandeur. Un ratio faible est préférable.

**Aucun indicateur, agrégat ni classement de ce dossier n'est exprimé ni pondéré en dollars.** Les montants de
`flows_companies.csv` servent seulement à repérer les relations d'achat en cours. Les agrégats comptent des relations
ou résument des durées. La dépendance du vendeur envers son client n'est pas le risque de concentration (la part des
recettes d'un vendeur tenue par peu de clients), que `results/tables/seller_concentration.csv` mesure en argent et
que ce dossier laisse intact.

| fichier | une ligne par | colonnes |
|---|---|---|
| `stages.csv` | acteur de `nodes.csv` | `node`, `stage` (étape : materials, lithography, equipment, foundry, memory, chip_design, systems, power_cooling, datacenter_host, cloud, model, data_services, application), `note_en`, `note_fr` |
| `recovery_times.csv` | durée de rétablissement | `id`, `scope` (`stage` : valeur par défaut d'une étape ; `shift` : report des volumes sur un vendeur de la même étape déjà employé ; `case` : cas observé ou déclaré gardé comme repère), `stage`, `case_en`, `case_fr`, `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status` (observed, declared, estimated), `money_not_limiting` (True quand davantage d'argent ne raccourcirait pas la durée), `basis_en`, `basis_fr`, `source_url` |
| `survival_factors.csv` | mécanisme de survie | `id`, `side` (buyer, seller, reference), `stage`, `mechanism_en`, `mechanism_fr`, `t_survival_low_days`, `t_survival_high_days`, `status`, `basis_en`, `basis_fr`, `source_url` |
| `seller_recovery_times.csv` | étape du vendeur | temps pour remplacer la demande d'un client perdu ou réduire la capacité : `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status`, `basis_en`, `basis_fr` |
| `vendor_survival.csv` | vendeur déposant à la SEC | survie d'un vendeur qui perd un client, d'après son dernier dépôt trimestriel (écrite par `tools/vendor_survival.py` à partir de `data/sec/`) : `vendor`, `covered` (no : `reason_en`, `reason_fr` disent pourquoi), `period_end`, `form`, `period_months`, `cash_months` (trésorerie hors fonds bloqués ÷ dépenses mensuelles, chiffre d'affaires moins résultat d'exploitation), `backlog_months` (obligations de prestation restantes ou loyers encore à recevoir, le plus grand des deux, ÷ chiffre d'affaires mensuel), `backlog_concept`, les montants qui les donnent (`cash_bn`, `monthly_expenses_bn`, `monthly_revenue_bn`, `backlog_bn`, en milliards de dollars, pour vérification seulement), `accession`, `source_url` |
| `backlog_allocation.csv` | couple (client, vendeur couvert) | la part du carnet déposé du vendeur qui part avec ce client (écrite par `tools/vendor_survival.py`) : `buyer`, `seller`, `allocation_rule` (`contract` : le contrat du client est connu ; `revenue_share` : le dépôt publie sa part des recettes, appliquée au carnet ; `equal` : ce que les deux premières règles laissent du carnet, partagé à parts égales entre les clients restants), `contract_bn`, `revenue_share`, `lost_backlog_bn` (borné par le carnet), `whole_amount` (`yes` : les dates ne séparent pas la part du contrat que tient le carnet déposé, le montant entier est retenu), `allocation_source` |
| `holder_returns.csv` | coupure décidée par un détenteur | `holder`, `dependant`, `resource`, `cut_date`, `return_date`, `days`, `scope_en`, `scope_fr`, `source_url` ; le retour du détenteur est noté ici et n'entre jamais dans le ratio |
| `SOURCES_METHOD.csv` | référence de méthode | `key`, `url` |

`python -m csai.dependence` (ou `make dependence`) écrit `results/dependence/` ; le détail des colonnes est dans
[DATA_DICTIONARY.md](DATA_DICTIONARY.md). Chaque durée est tirée 2 000 fois (loi triangulaire pour le rétablissement,
loi log-uniforme pour la survie, graine aléatoire 20261209).

## `cascade/` (la cascade de défaut, en argent)

Une mesure de concentration et de dette, distincte du ratio de dépendance de `dependence/`.

| fichier | une ligne par | colonnes |
|---|---|---|
| `finances.csv` | vendeur aux comptes déposés | écrit par `tools/cascade_finances.py` à partir de `data/sec/` et de `finances_filed.csv` (converti au taux BCE de la fin de période) : `company` (nœud), `filer`, `period_end`, `span` (quatre derniers trimestres, ou dernier exercice), `revenue_bn`, `ocf_bn` (flux de trésorerie d'exploitation), `cash_bn` (trésorerie et équivalents), `liquidity_bn` (trésorerie plus placements à court terme ou titres négociables courants), `cash_date`, `form`, `accession`, `source_url`, `prepay_next_bn` (paiements anticipés et dépôts de clients annoncés pour le trimestre suivant, CoreWeave seulement), `prepay_source_url` ; milliards de dollars |
| `finances_filed.csv` | vendeur qui dépose hors de la SEC (Al Moammar, Larsen & Toubro, Datasection) | relevé à la main dans les comptes déposés : `company`, `filer`, `period_end`, `span`, `currency`, `revenue_m`, `ocf_m`, `cash_m`, `liquidity_m` (millions de la devise du dépôt), `cash_date`, `form`, `source_url`, `quote` |

`python -m csai.cascade` (ou `make cascade`) écrit `results/cascade/` et `results/cascade.json` :

| fichier | contenu |
|---|---|
| `scenarios.csv` | par scénario (`openai`, `anthropic`, `both`, `openai_half`), horizon (1, 2 ans) et niveau de refinancement (`refi` : 1, 0,5, 0) : entreprises qui tombent (`n_failed_p5`, `_p50`, `_p95`), tours, part des tirages où Nvidia, AMD ou Broadcom fait défaut, dette propre du laboratoire défaillant, dette en défaut (lectures basse, centrale, haute de `results/debt.json`), sa part sans porteurs publiés, hors bilan, due à des prêteurs européens, due par des emprunteurs européens, garantie par des GPU et laissée sans couverture par des GPU amortis sur 3 à 6 ans (médiane, plus la moyenne, plus stable quand un emprunteur fait défaut dans environ la moitié des tirages), recettes annuelles perdues par couche (milliards de dollars) |
| `firms.csv` | par scénario, horizon, niveau de refinancement et entreprise touchée : `share_failed` (part des tirages où le choc la fait tomber), `share_failed_without_shock`, `lost_revenue_mean_bn_per_year`, `tested` (`accounts`, `concentration rule`, `not tested`) |
| `central_paths.csv` | la cascade aux valeurs centrales, tour par tour : recettes perdues, défaut, tour, raison |
| `sensitivity.csv` | le défaut d'OpenAI aux valeurs centrales, chaque hypothèse portée seule à chaque borne : les entreprises qui tombent |
| `time_vs_money_openai.csv` | par vendeur, le défaut d'OpenAI lu en temps (`ratio_time_p50`, `exposed_in_time`, d'après `results/dependence/stress_relations.csv`) et en argent (`share_failed_refi_100`, `_50`, `_0`), `diverge`, `reason` |

Chaque scénario compte 1 000 tirages (graine 20261210).
