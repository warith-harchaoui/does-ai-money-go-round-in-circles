# Dictionnaire des données

Chaque table de `data/` et de `results/`, colonne par colonne. Les montants sont en milliards de dollars.
`make everything` calcule les tables de `results/` à partir de `data/` ; personne ne les retouche à la main.
`make counts` réécrit les nombres de lignes de ce fichier d'après les tables. `make check` liste chaque fichier ou
colonne que ce dictionnaire ou son jumeau anglais, `DATA_DICTIONARY.md`, oublie.

## `nodes.csv` (<!-- n:nodes -->1 369<!-- /n --> lignes, une par entreprise)

| colonne | sens |
|---|---|
| `id` | identifiant repris dans toutes les tables de flux |
| `label` | nom affiché |
| `role_en`, `role_fr` | le métier de l'entreprise, tel que le relevé l'écrit |
| `region`, `region_en` | zone de l'étude : usa, canada, amerique_latine, europe, golfe, inde, chine, taiwan, coree, japon, singapour, asie_sud_est, israel, australie, russie ou turquie |
| `country`, `country_en` | pays du siège (le dépôt décide, sinon le lieu de fondation), mêmes identifiants que `data/flags/` |
| `layer`, `layer_fr` | matériel, calcul, modèles, usages ou finance (fonds et gestionnaires d'actifs, dont l'argent vient de leurs propres investisseurs) |
| `layer_note` | la raison du choix de la couche |
| `value_measure` | capitalisation, valorisation (dernier tour privé), dernier tour (valorisation non publiée : le montant levé, un plancher), chiffre d'affaires, aucune |
| `value_bn_usd` | valeur en milliards de dollars à la date `value_date` (clôture du 20 novembre 2026 pour les cotées) ; une valeur tirée du revenu porte la date de clôture du dernier exercice publié, donc d'avant 2026 tant que les comptes de 2026 ne sont pas publiés ; une valeur plus ancienne garde sa date quand aucune mesure de 2026 n'a été trouvée, la recherche étant écrite dans le lot qui l'a menée |
| `value_source_url` | source de la valeur |

## `flows_companies.csv` (un flux documenté entre deux entreprises par ligne, <!-- n:flows_companies -->2 737<!-- /n -->)

| colonne | sens |
|---|---|
| `flow_id` | identifiant stable : C… et A… pour les flux entre entreprises |
| `source`, `target` | qui paie, qui est payé : l'acheteur paie le vendeur, l'investisseur paie l'investi |
| `kind` | `purchase` (biens, services, calcul, licences) ou `investment` (participation, obligation convertible, engagement de prise de participation) |
| `amount_text_en`, `amount_text_fr` | le montant tel que le relevé l'écrit |
| `stock_low`, `stock_mid`, `stock_high` | partie ponctuelle du montant en lecture basse, centrale puis haute, en milliards de dollars |
| `yearly_low`, `yearly_mid`, `yearly_high` | partie annuelle dans les trois mêmes lectures, en milliards de dollars par an |
| `disclosed` | faux quand le montant n'est pas publié (« n.p. ») |
| `proof` | `reported` (rapporté : publié tel quel), `estimated` (estimé : « ≈ », calcul d'un analyste ou le nôtre), `undisclosed` (non publié) |
| `bound` | `exact`, `ceiling` (« jusqu'à »), `floor` (« au moins », « plus de »), `range`, `mixed`, `partial`, `with_high` (« X (jusqu'à Y) » : Y n'est que la valeur haute) |
| `partial` | vrai quand une partie publiée s'accompagne d'une partie non publiée |
| `year` | année de l'événement dont vient le montant |
| `date` | date la plus précise de cet événement : `AAAA-MM-JJ`, sinon `AAAA-MM`, sinon `AAAA` quand aucune source n'en dit plus |
| `date_kind` | ce que marque la date : `announced` (annonce), `signed` (signature), `closed` (clôture), `filed` (dépôt d'un document, dont la période peut être l'année d'avant), `reported` (premier article daté), `awarded` (attribution d'un contrat ou d'une aide publique) |
| `date_source_url` | la source qui porte la date (souvent celle de la ligne) |
| `status` | actif, réduit, annoncé, évoqué, pourparlers, passé (en anglais dans la table) |
| `current` | vrai pour actif, réduit et annoncé (<!-- n:flows_companies_current -->2 457<!-- /n --> lignes) |
| `confidence` | haute, moyenne, faible : la confiance du relevé dans l'existence du flux tel que décrit |
| `cross_border` | vrai quand les deux entreprises sont dans deux zones différentes |
| `source_region`, `target_region`, `source_layer`, `target_layer` | repris de `nodes.csv` (`make check` échoue quand une copie diffère) |
| `source_url` | la source primaire ou de presse |
| `calculation_en`, `calculation_fr` | comment le montant a été obtenu |

**Bas, central, haut.** Le bas ne garde que l'argent ferme : un plafond compte zéro, un minimum écrit son
minimum, une fourchette son bas. Le central est le chiffre que la source affiche (le plafond pour « jusqu'à »,
le milieu d'une fourchette). Le haut prend chaque plafond à sa valeur. Un minimum écrit garde sa valeur dans
les trois cas, puisque rien ne documente davantage.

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

## `results/tables/flows_nature.csv` (une ligne par flux entre entreprises, <!-- n:flows_companies -->2 737<!-- /n -->)

Écrite par `make results` (`csai.nature`). Les colonnes reprises de `flows_companies.csv` (`flow_id`, `source`,
`target`, `kind`, `status`, `current`, `amount_text_en`, `amount_text_fr`, `stock_mid`, `yearly_mid`) gardent leur
sens.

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

## `flows_states.csv` (un flux impliquant un État ou un véhicule public par ligne, <!-- n:flows_states -->393<!-- /n -->)

| colonne | sens |
|---|---|
| `flow_id` | S001, S002… (identifiants stables ; une ligne retirée laisse un trou) |
| `country`, `country_en`, `country_fr` | le pays (ou l'Union européenne) |
| `vehicle`, `vehicle_en`, `vehicle_fr` | le gouvernement, le ministère, la banque publique ou le fonds souverain qui paie |
| `company` | l'identifiant de l'entreprise (ou un destinataire hors du relevé : `etats_unis` pour une promesse faite aux États-Unis, `campus` pour le campus d'IA près de Paris, `investai` pour les projets qu'InvestAI choisira) |
| `direction` | pays_vers_entreprise (l'État paie une entreprise), entreprise_vers_pays, pays_vers_pays |
| `kind` | achat ou investissement, comme dans la table des entreprises |
| `nature_en`, `nature_fr` | subvention, contrat public, participation, portefeuille coté, total national… |
| `money_type` | nos cinq classes : `subsidy` (subvention), `public_purchase` (achat public), `equity_or_commitment` (participation ou engagement), `portfolio` (portefeuille coté), `national_purchases` (achats d'un pays) |
| `amount_text_en`, `amount_text_fr`, `stock_low`, `stock_mid`, `stock_high`, `yearly_low`, `yearly_mid`, `yearly_high`, `disclosed`, `proof`, `bound`, `partial` | comme dans la table des entreprises |
| `year`, `date`, `date_kind`, `date_source_url` | comme dans la table des entreprises |
| `status`, `current`, `confidence`, `source_url`, `note_en`, `note_fr` | comme dans la table des entreprises |

`national_purchases` n'est pas de l'argent public : c'est ce que les entreprises d'un pays achètent à des vendeurs
étrangers, additionné à partir de ce que les vendeurs déclarent vendre dans ce pays (la Chine, dix vendeurs). Ces
flux restent à part dans tout compte de l'argent public.

## `external_anchors.csv` (<!-- n:external_anchors -->174<!-- /n --> lignes, les nombres pris hors des flux)

| colonne | sens |
|---|---|
| `key` | nom utilisé par le code (par exemple `openai_run_rate`, `hyperscalers_bonds_2026`) |
| `value`, `unit` | le nombre et son unité (milliards de dollars, part, nombre…) |
| `date` | la date à laquelle le nombre se rapporte |
| `proof` | `reported` (rapporté) ou `estimated` (estimé), comme dans les tables de flux |
| `source_title`, `source_url` | le document déposé, le communiqué ou l'article |
| `quote_or_note` | la phrase de la source, ou la façon dont le nombre a été lu |

## `hyperscaler_cash.csv` (<!-- n:hyperscaler_cash -->55<!-- /n --> lignes, une par entreprise et par trimestre depuis 2024)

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
| `form`, `accession`, `source_url` | le dernier dépôt qui donne le trimestre, avec son dossier sur EDGAR |

## Téléchargements et leurs sources

| fichier | une ligne ou un fichier par | contenu |
|---|---|---|
| `data/sec/*.json` | entreprise qui dépose à la SEC | les données XBRL de la SEC (`https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`) telles que téléchargées ; `tools/sec_cash.py`, `tools/vendor_survival.py` et `tools/cascade_finances.py` les lisent |
| `data/sec/SOURCES.csv` | fichier téléchargé | écrit par `python tools/fetch_sec.py`, qui retélécharge les fichiers un par un, avec une pause tirée au hasard et un User-Agent qui nomme l'auteur : `local_name`, `cik` (le numéro d'entreprise de la SEC), `url`, `accessed` (date UTC), `bytes`, `sha256` |
| `data/debt/SOURCES.csv` | document lu pour la dette | `local_name` (le fichier gardé sur la machine de l'auteur), `url`, `accessed`, `bytes`, `sha256` |
| `data/debt/ecb_exr_usd_gbp_jpy_cad_per_eur.csv` | devise et jour | les taux de référence de la BCE, en unités de chaque devise pour un euro, téléchargés le 19 décembre 2026 sur le portail de données de la BCE (l'adresse figure dans `data/debt/SOURCES.csv`, ligne `ecb_fx.csv`). `csai.debt` lit `CURRENCY`, `TIME_PERIOD` et `OBS_VALUE` ; les autres colonnes sont les métadonnées SDMX du téléchargement, gardées telles quelles (`KEY`, `FREQ`, `CURRENCY_DENOM`, `EXR_TYPE`, `EXR_SUFFIX`, `OBS_STATUS`, `OBS_CONF`, `OBS_PRE_BREAK`, `OBS_COM`, `TIME_FORMAT`, `BREAKS`, `COLLECTION`, `COMPILING_ORG`, `DISS_ORG`, `DOM_SER_IDS`, `PUBL_ECB`, `PUBL_MU`, `PUBL_PUBLIC`, `UNIT_INDEX_BASE`, `COMPILATION`, `COVERAGE`, `DECIMALS`, `NAT_TITLE`, `SOURCE_AGENCY`, `SOURCE_PUB`, `TITLE`, `TITLE_COMPL`, `UNIT`, `UNIT_MULT`) |
| `data/flags/SOURCES.csv` | drapeau de `data/flags/` | `id` (l'identifiant de pays de `nodes.csv`), `commons_file`, `page`, `url`, `licence` |
| `data/logos/SOURCES.csv` | logo de `data/logos/` | `societe`, `fichier`, `page_source` (page de Commons ou de l'entreprise), `url_fichier` (adresse du fichier), `licence`, `licence_en`, `statut`, `statut_en` (statut de marque), `auteur_selon_commons`, `telecharge_le` (date du téléchargement) |

## `results/tables/` (écrites par `make results`, `csai.measures`)

Sauf mention contraire dans sa ligne, chaque mesure lit les flux en cours (statut actif, réduit ou annoncé). Une
valeur est la lecture centrale, la partie annuelle comptée H années (H1 pour un an, H5 pour cinq). Un montant non
publié compte zéro dans une somme ou une matrice.

| fichier | une ligne par | colonnes |
|---|---|---|
| `inventory_companies.csv` | sorte et statut des flux entre entreprises, en cours ou non | `kind`, `status`, `n` (nombre de flux), `disclosed` (flux au montant publié), `bn_mid_H1` (leur somme) |
| `inventory_nodes.csv` | entreprise de `nodes.csv` | `id`, `label`, `layer`, `region`, `country`, `value_measure`, `value_bn_usd`, `value_date` repris de `nodes.csv` ; `value_stale` (vrai quand `value_date` précède de plus de deux ans la date d'arrêt de l'étude, le 20 décembre 2026 ; faux quand la valeur n'a pas de date) ; `n_flows` (flux entre entreprises, tous statuts, où elle paie ou est payée ; un flux vers elle-même compte une fois) ; `n_flows_current` (ceux en cours). Une entreprise à zéro passe le seuil du recensement sans qu'aucun flux sourcé ne la relie encore à une autre ; son argent, s'il y en a, passe par `flows_states.csv` ou par la dette |
| `roundtrip_published_only.csv` | horizon (1 ou 5 ans) et lecture (`low`, `mid`, `high`) de la part d'aller-retour calculée sur les seuls montants publiés, chaque montant estimé ou non communiqué comptant zéro | `horizon_years`, `reading`, `n_purchases_published`, `n_investments_published` (flux marqués `reported` que lisent les mesures), `purchases_published_bn`, `investments_published_bn`, `roundtrip_published_bn` (en milliards de dollars), `share_published_network` (allers-retours publiés sur achats publiés), `share_published_over_all_purchases` (allers-retours publiés sur tous les achats, estimations comprises), `share_all_amounts` (la part de `deterministic` dans `measures.json`) |
| `roundtrip_pairs.csv` | investisseur et investi dont l'argent revient | `investor`, `investee`, `investment_bn` (ce que l'investisseur a mis), `purchases_back_bn` (ce que l'investi achète à son investisseur), `roundtrip_bn` (le plus petit des deux, la borne d'un aller-retour paire par paire) ; la colonne a pour somme `roundtrip_dollars` dans `measures.json` |
| `leontief_sellers_H1.csv` | vendeur qui a des ventes | `seller`, `sales_bn` (les achats qu'il reçoit), `own_money_back_bn` (la part de ces ventes payée, par n'importe quel chemin du réseau, avec le capital qu'il a mis dans les entreprises où il investit ; chaque dollar investi se dépense comme le reste de l'argent de l'investi, suivi par l'inverse de Leontief), `share` (`own_money_back_bn` sur `sales_bn`) |
| `montecarlo_H{1,5}_{impute,zero}.csv` | évaluation tirée au hasard de chaque flux (2 000 tirages, graine 20261122 plus dix fois H, plus un pour `impute`) | `labs_share_of_purchases` (part des dollars d'achat payés par OpenAI et Anthropic), `roundtrip_share_of_purchases` et `roundtrip_share_of_investments` (somme des allers-retours paire par paire rapportée à tous les achats, puis à tous les investissements), `investments_with_trade_share` (part de la valeur des investissements faits entre deux entreprises qui commercent aussi, dans un sens ou dans l'autre, la lecture du Bulletin 137 de la BRI), `fci_all_money` (indice de recyclage de Finn sur les achats plus les investissements, la part de l'argent qui traverse le réseau et revient d'où il est parti), `leontief_roundtrip_share` (le suivi de Leontief de `leontief_sellers_H1.csv` rapporté à tous les achats), `leontief_multiplier` (achats inscrits par dollar qui entre dans le réseau depuis l'extérieur), `effective_buyers` (l'inverse de l'indice de Herfindahl des parts des acheteurs), `openai_coverage_all`, `anthropic_coverage_all` (capital qu'un laboratoire reçoit rapporté aux achats qu'il promet), `openai_coverage_same_firms`, `anthropic_coverage_same_firms` (capital venu de ses fournisseurs rapporté à ses achats auprès de ses investisseurs), `effective_buyers_*` (l'inverse de l'indice de Herfindahl des acheteurs d'un vendeur, pour nvidia, amd, broadcom, cerebras, oracle, coreweave, nscale, nebius). Chaque tirage prend un plafond ou une fourchette au hasard entre sa lecture basse et sa lecture haute, multiplie une estimation par un facteur log-normal (90 % des tirages à moins d'un facteur deux) puis garde un montant rapporté exact. `zero` laisse un flux non publié à zéro ; `impute` lui donne la valeur tirée d'un flux publié de même sorte entre les deux mêmes couches (au moins trois tels donneurs, sinon de même sorte) |
| `layers_{purchase,investment}_H{1,5}_mid.csv` | couche qui paie (`source_layer`) | une colonne par couche payée (hardware, compute, models, uses, finance) : la somme des flux chiffrés de cette sorte ; la ligne finance donne les investissements des fonds |
| `regions_all_H1_mid.csv` | zone qui paie (`source_region`) | une colonne par zone payée : la somme des flux chiffrés des deux sortes |
| `exposure_sellers_H1.csv` | vendeur d'un achat en cours, le plus exposé d'abord | `target` (le vendeur), `inflow_all_mid`, `inflow_all_low` (ce que lui promettent tous les acheteurs), `inflow_labs_mid`, `inflow_labs_low` (ce que lui promettent OpenAI et Anthropic), `n_flows`, `n_undisclosed`, ses `label`, `layer`, `region`, `value_bn_usd`, `value_measure`, puis `labs_over_value_mid`, `labs_over_value_low`, `all_over_value_mid` (ces promesses rapportées à sa valeur) avec `labs_share_of_inflow` |
| `seller_concentration.csv` | vendeur aux ventes chiffrées (première colonne, sans nom) | `buyers` (acheteurs distincts, chiffrés ou non), `sales_bn`, `hhi` (indice de Herfindahl des parts de ses acheteurs), `effective_buyers` (l'inverse de `hhi`), `top_buyer`, `top_share` |
| `lab_chain_H1.csv` | laboratoire et vendeur auquel il achète | `lab`, `seller`, `promised_mid`, `promised_low` (ce que promet le laboratoire, un an pour les contrats annuels), `n_flows`, `seller_inflow_all_mid` (ce que tous les acheteurs promettent à ce vendeur), `value_bn_usd`, `layer`, `share_of_seller_inflow` (la part du laboratoire), `promised_over_value` |
| `buyers.csv` | acheteur d'un achat en cours | `source` (l'acheteur), `bn_H1`, `bn_H5` (ce qu'il promet), `n` (nombre d'achats), `undisclosed` (achats sans montant), `share_H1`, `share_H5` (sa part de tous les achats) |
| `states_by_type.csv` | `money_type` des flux publics en cours | `n`, `disclosed`, `bn_mid`, `bn_low` (H = 1) |
| `states_by_type_layer.csv`, `states_count_type_layer.csv` | `money_type` | une colonne par couche de l'entreprise payée (`public` pour `etats_unis`, `campus`, `investai` ou une entreprise hors de `nodes.csv`), la somme centrale puis le nombre de flux |
| `states_by_country.csv` | pays qui paie (`country_en`), le plus gros d'abord | `n`, `bn_mid` ; une tranche notée sur sa propre ligne au sein d'un engagement plus large (S061 dans S057) compte une fois |
| `states_to_exposed.csv` | flux public en cours vers un vendeur exposé (les laboratoires lui promettent au moins la moitié de sa valeur), vers CoreWeave ou vers Nebius | les colonnes de `flows_states.csv`, plus `v_mid`, `v_low` (sa valeur à H = 1) avec `target_layer` |

`results/measures.json` contient chaque nombre clé, selon les conventions des tables de résultats. Son bloc `finance` compte les fonds de `nodes.csv` (`nodes`) et leurs investissements en cours dans les autres entreprises (`investments_current`, `investments_disclosed`, `bn_mid_H1`). Il compte aussi les investissements en cours des fonds publics dans `flows_states.csv`, sous `state_fund_investments_current`, `state_fund_investments_disclosed` et `state_fund_bn_mid_H1`. `bn_mid_H1_all` additionne les deux montants. Les mesures du cœur portent sur les quatre couches de la chaîne et traitent l'argent des fonds comme extérieur au système.

## `debt/instruments.csv` (<!-- n:debt_instruments -->413<!-- /n --> lignes, une par instrument de dette, ligne de crédit, garantie ou engagement de loyer)

| colonne | sens |
|---|---|
| `debt_id` | D001, D002… |
| `final_borrower` | l'entreprise dont l'argent construit la capacité d'IA et dont les paiements le remboursent : un identifiant de `data/nodes.csv`, ou `undisclosed` quand l'emprunteur n'est pas nommé |
| `borrower_vehicle`, `vehicle_label` | l'emprunteur juridique quand c'est un véhicule (coentreprise, SPV, promoteur, mineur), sinon vide |
| `instrument` | la nature de l'instrument, en code anglais : obligations (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), prêts (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), crédit de fournisseur ou de client (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), garanties (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) et `lease` (bail) |
| `layer` | `debt` (dû aujourd'hui : la seule couche jamais additionnée comme dette), `undrawn` (non tiré), `contingent` (garantie), `lease_commitment` (loyers de baux pas encore commencés), `repaid` (remboursé), `converted` (converti), `talks` (en discussion) |
| `ai_link` | `direct` (prêt sur GPU, véhicule de centre de données, dette d'un néo-cloud ou d'un laboratoire, ou obligation que l'émetteur lie à sa capacité d'IA), `ai_era` (dette générale d'un grand investisseur émise depuis sept. 2025), `legacy` (dette plus ancienne du même bilan) |
| `lender_id`, `lender_type` | le prêteur (voir `data/debt/lenders.csv`) et son rôle sur la ligne : banque, crédit privé, marché obligataire, fournisseur, bailleur, véhicule, non publié |
| `private_placement` | vrai pour les obligations placées sous la règle 144A ou en privé (souvent ancrées par un gérant d'actifs) |
| `lenders_named` | les banques ou investisseurs que la source nomme ; vide par construction pour un agrégat de plusieurs émissions obligataires (D001, D058, D068, D179, D218, D223), qui n'a pas un seul syndicat de placement |
| `amount_text`, `currency` | le montant tel que la source le donne, dans sa devise (dollar sauf mention) |
| `as_of` | date du montant ; les devises sont converties au taux BCE de cette date ; les monnaies du Golfe arrimées au dollar (riyals saoudien et qatarien, dirham émirien, dinar de Bahreïn, rial omanais), que la BCE ne publie pas, à leur parité fixe |
| `issue_date`, `maturity`, `maturity_first`, `maturity_last` | dates publiées ; première et dernière année d'échéance ; `issue_date` reste vide par construction pour un bail non commencé, pour un prêt encore en négociation (pas encore émis), pour un encours de papier commercial (renouvelé sans cesse) comme pour les agrégats d'obligations anciennes (D001, D045, D058, D068, D179, D218, D223) ou les soldes d'emprunts bancaires lus dans un rapport annuel ou semestriel (D285, D286, D288 à D296, D300, D302 à D304, D308, D310, D312, D315, D339, D341), qui n'ont pas de date d'émission unique |
| `tranche_keys` | liens vers `data/debt/tranches.csv` (séparés par `;`) quand la fiche de prix donne chaque tranche |
| `coupon_or_margin` | coupon, marge ou taux effectif publiés ; vide par construction pour une garantie, un engagement de soutien ou de rachat (aucun intérêt n'y est payé) comme pour un bail non commencé |
| `collateral` | aucune, GPU, centre de données, équipement, loyers, actions, compte en espèces, tous actifs, non publiée, ou une courte description quand la garantie est particulière (par exemple les puces et les baux qu'elles servent) |
| `guarantor` | le garant (garantie de valeur résiduelle de Meta, garanties de Google, garantie de Nvidia) |
| `off_balance` | vrai quand la dette n'est pas au bilan de l'emprunteur final |
| `recourse_to_final_borrower` | recours entier, limité, nul, ou sa forme ; `none` y est une valeur, comme dans `collateral`, pas une cellule manquante |
| `status`, `confidence` | active, remboursée, en discussion ; haute, moyenne, faible |
| `source_type` | `primary` (dépôt réglementaire, fiche de prix, communiqué de l'emprunteur ou du prêteur) ou `press` (presse) |
| `quote_checked` | `document_read` (page ouverte) ou `search_snippet` (citation tirée d'un résultat de recherche) |
| `source_title`, `source_url`, `source_date`, `quote` | la source et une courte citation exacte |
| `note_en`, `note_fr` | comment le montant est obtenu, en anglais et en français |

Autres cellules vides par construction (22/12/2026). La date, l'échéance, le taux ou les prêteurs d'une ligne restent vides dans les cas suivants, chaque cellule nommant sa règle dans le lot qui l'a fermée :

- R1 : vide quand la ligne n'est pas encore exécutée (status talks ou announced) ; sans prêt signé, la ligne n'a pas encore de date, d'échéance, de taux ou de syndicat.
- R2 : vide pour une garantie, un backstop ou un engagement de rachat quand la source ne date pas le début de l'obligation couverte (bail ou livraison non commencés) ou n'en donne qu'une borne ouverte.
- R3 : vide pour un plafond ou un encours qui agrège plusieurs garanties, baux ou emprunts lus dans un dépôt périodique ; il n'a pas de date d'émission unique.
- R4 : vide quand l'échéancier publié finit par une tranche ouverte (« thereafter », « plus de cinq ans », « 2031 and after ») ; la dernière année n'est pas publiée.
- R5 : vide quand l'échéance court à partir d'un événement pas encore daté (premier tirage, introduction en bourse, accord à venir) ou que le contrat la marque N/A.
- R6 : vide pour un encours de papier commercial ; chaque billet porte son propre taux et se renouvelle.

## Autres fichiers de la dette

| fichier | une ligne par | colonnes |
|---|---|---|
| `data/debt/lenders.csv` | prêteur (<!-- n:debt_lenders -->82<!-- /n -->) | `lender_id`, `label`, `lender_type` (son rôle par défaut, comme dans `instruments.csv`), `lender_type_fr` (le même en français), `region` (une zone de `nodes.csv`, ou `world`), `dataset_node` (son identifiant dans `nodes.csv` quand le prêteur est une entreprise du relevé, fonds de la couche finance compris. Le prêt d'un fonds reste dans les fichiers de la dette, sans second passage en flux), `note_en`, `note_fr` |
| `data/debt/tranches.csv` | tranche obligataire (<!-- n:debt_tranches -->408<!-- /n -->), copiée des fiches de prix et des avis d'émission | `offering_key` (émetteur, date du prix et devise, la clé que vise `tranche_keys` ; quand deux émissions d'un même émetteur ont la même clé, la seconde prend un suffixe, `_cv` pour une convertible), `issuer`, `offering_date`, `currency`, `maturity_year`, `floating` (vrai pour un taux variable), `principal_ccy_bn` (principal, en milliards de la devise d'émission), `coupon_pct` (vide pour un taux variable), `source_url` |
| `data/debt/maturities.csv` | période d'un échéancier de remboursement déposé (Oracle, CoreWeave, Meta, SpaceX) | `borrower`, `as_of` (date de l'échéancier), `period` (telle que le dépôt la nomme), `period_end` (vide pour « au-delà »), `principal_bn_usd` (principal dû sur la période), `total_bn_usd` (le total de l'échéancier), `source_url`, `quote` (sur la première ligne de chaque échéancier) |
| `data/debt/guarantee_exposure.csv` | garantie de `instruments.csv` et horizon de la cascade (1 ou 2 ans après la date d'étude) dont les dépôts donnent moins que le plafond : baies pas encore livrées, baux pas encore commencés | `debt_id`, `reading` (`started` pour l'exposition déposée avant la date d'étude, lecture centrale de la cascade ; `to_date` pour l'exposition à la date d'étude ; `filed` pour la fin d'un horizon où chaque baie prévue est livrée), `horizon_years` (0 pour les deux premières lectures, 1 ou 2 pour `filed`), `exposure_bn_usd` (ce que la garantie expose à la fin de l'horizon, en milliards de dollars, entre 0 et le plafond ; sans ligne, la cascade lit le plafond), `method_en`, `method_fr` (comment l'exposition se lit dans le dépôt), `source_url` |
| `data/debt/vehicle_rents.csv` | prêt de `instruments.csv` contracté par un véhicule hors bilan qui loue des baies ou un campus à un laboratoire | `debt_id`, `share_started`, `share_to_date`, `share_filed_1`, `share_filed_2` (part du prêt, entre 0 et 1, qu'aucune autre entreprise ne rembourse si le laboratoire cesse de payer : sur les baies livrées au dernier dépôt de Broadcom avant la date d'étude, sur l'argent versé à la date d'étude, puis avec chaque baie prévue livrée au bout d'un et de deux ans), `method_en`, `method_fr` (comment chaque part se lit), `source_url` |
| `data/debt/equity_raises.csv` | vente d'actions en bourse par un emprunteur (hors relevé), pour la comparaison dette-capital | `raise_id` (E01, E02…), `company`, `instrument`, `amount_text`, `date`, `source_type`, `source_url`, `quote`, `note_en`, `note_fr` |

## `results/debt/`

`results/debt/instruments.csv` ajoute à `data/debt/instruments.csv` le montant lu dans sa propre devise (`stock_low`,
`stock_mid`, `stock_high`, `disclosed`, `partial`), `proof` (`reported`, `reported_converted`, `estimated`), `bound`,
`usd_per_unit` (le taux BCE de `as_of`), `bn_low`, `bn_mid`, `bn_high` (en milliards de dollars). Il ajoute aussi
`lender_label` (tiré des prêteurs), `counted` (couche dette et statut actif), `due_before_2031_share` (d'après les
tranches, sinon les années d'échéance, sinon vide) puis `issue_year`. `results/debt/tranches.csv` ajoute
`usd_per_unit` à la date d'émission avec `principal_bn_usd_at_issue`. `results/debt/lenders.csv` ajoute
`bn_mid_counted` (la dette comptée liée à l'IA, en lecture centrale, que détient chaque prêteur) avec `n_rows` (ses
lignes, toutes couches). `results/debt/maturities.csv` recopie `data/debt/maturities.csv`.

## `results/debt.json` et les tables de la dette

`debt.json` : totaux (bas, milieu, haut), par emprunteur, parts (garantie, hors bilan, crédit privé, type de prêteur,
instrument), prêteurs, échéances, dette garantie par des GPU face à une durée de vie de 3 à 6 ans, garanties,
baux non commencés, dette face au capital ainsi qu'un recoupement avec le Bulletin 140 de la BRI.

La lecture basse compte les lignes directes à leur valeur basse. La lecture centrale compte les lignes directes ou de
l'ère de l'IA à leur valeur annoncée. La lecture haute compte chaque ligne comptée à sa valeur haute, plus les lignes
non tirées.

| fichier | une ligne par | colonnes |
|---|---|---|
| `debt_by_borrower.csv` | emprunteur final, la plus grosse dette centrale d'abord | `final_borrower`, `debt_low`, `debt_mid`, `debt_high`, `balance_sheet_mid`, `off_balance_mid` (la lecture centrale selon le bilan), `legacy_mid`, `undrawn_high`, `n_rows_counted`, `reported_share_mid`, `primary_source_share_mid` (les parts de la lecture centrale qui reposent sur un montant rapporté, sur une source primaire), `in_dataset` (vrai pour une entreprise de `nodes.csv`), `value_bn_usd`, `value_measure`, `labs_promises_mid`, `labs_promises_low`, `all_promises_mid` (tirés de `exposure_sellers_H1.csv`), `debt_low_over_value`, `debt_mid_over_value`, `debt_high_over_value`, `debt_mid_over_labs_promises_mid`, `debt_mid_over_all_promises_mid` |
| `debt_by_lender_type.csv`, `debt_by_lender.csv`, `debt_by_collateral.csv`, `debt_by_instrument.csv` | type de prêteur, prêteur (`lender_id`, `lender_label`, `lender_type`), `collateral` ou `instrument` | `bn_mid` (dette comptée liée à l'IA, lecture centrale), `n` (nombre de lignes), `share_mid` (part du total) |
| `debt_maturities_rows.csv` | emprunteur final | `debt_mid`, `due_before_2031_mid` (dette centrale multipliée par sa part due d'ici 2030), `unknown_maturity_mid` (dette centrale dont la part due d'ici 2030 est inconnue) |
| `debt_maturities_filings.csv` | emprunteur de `data/debt/maturities.csv` | `borrower`, `as_of`, `total`, `due_by_end_2030`, `due_by_end_fy_ending_2031` (jusqu'à la fin d'un exercice qui se termine en 2031), `share_by_end_2030` |
| `debt_gpu_tenor.csv` | ligne comptée garantie par des GPU | `debt_id`, `final_borrower`, `borrower_vehicle`, `instrument`, `lender_id`, `issue_date`, `maturity`, `bn_mid`, `bn_low`, `tenor_years` (dernière échéance moins année d'émission), `outlives_3y_gpu`, `outlives_6y_gpu` (durée plus longue qu'une vie de GPU de trois ans, de six ans), `due_before_2031_share` |
| `debt_contingent_leases_undrawn.csv` | garantie, bail non commencé ou ligne non tirée, jamais ajoutés à la dette | `debt_id`, `layer`, `final_borrower`, `guarantor`, `lender_id`, `instrument`, `amount_text`, `bn_low`, `bn_mid`, `bn_high`, `as_of`, `source_type`, `source_url` |
| `debt_vs_equity.csv` | emprunteur final | `debt_mid`, `debt_low`, `equity_dataset_companies_mid` (investissements en cours reçus d'entreprises), `equity_dataset_states_mid` (reçus d'États), `equity_markets_mid` (tiré de `data/debt/equity_raises.csv`), `debt_share_vs_dataset_equity` (la dette rapportée à la dette plus le capital du relevé), `debt_share_vs_all_equity` (la dette rapportée à la dette plus tout le capital) |

## `dependence/` (le ratio de dépendance, en temps)

Le ratio de dépendance d'un dépendant envers un détenteur vaut `T_recovery / T_survival` (temps de rétablissement sur temps de survie). Les deux durées sont en jours, toutes deux comptées du côté du dépendant. Le numérateur mesure le délai dont le dépendant a besoin pour retrouver le service sans aide du détenteur (un autre vendeur, sa propre capacité ou le renoncement au service). Le dénominateur mesure combien de jours son activité se poursuit après la décision de coupure (stock, parc installé, préavis, contrats en cours), un jour au moins. Les noms viennent de Simchi-Levi, Schmidt et Wei (*time to recover*, HBR, 2014), de David et Edith Simchi-Levi (*time to survive* et test de résistance, HBR, 2020) et de la norme ISO 22301:2019 (objectif de temps de rétablissement, durée maximale d'interruption admissible). Le ratio n'a pas de seuil. Il se lit par son ordre de grandeur. Un ratio faible est préférable.

**Aucun indicateur, agrégat ni classement de ce dossier n'est exprimé ni pondéré en dollars.** Les montants de
`flows_companies.csv` servent seulement à repérer les relations d'achat en cours. Les agrégats comptent des relations
ou résument des durées. La dépendance du vendeur envers son client n'est pas le risque de concentration (la part des
recettes d'un vendeur tenue par peu de clients), que `results/tables/seller_concentration.csv` mesure en argent et
que ce dossier laisse intact.

| fichier | une ligne par | colonnes |
|---|---|---|
| `stages.csv` | acteur de `nodes.csv` | `node`, `stage` (étape : materials, lithography, equipment, foundry, memory, chip_design, systems, power_cooling, datacenter_host, cloud, model, data_services, application), `note_en`, `note_fr` |
| `recovery_times.csv` | durée de rétablissement | `id`, `scope` (`stage` : valeur par défaut d'une étape ; `shift` : report des volumes sur un vendeur de la même étape déjà employé ; `case` : cas observé ou déclaré gardé comme repère), `stage`, `case_en`, `case_fr`, `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status` (observed, declared, estimated), `money_not_limiting` (True quand davantage d'argent ne raccourcirait pas la durée), `basis_en`, `basis_fr`, `source_url` (vide pour une convention de notre fait, R11) |
| `survival_factors.csv` | mécanisme de survie | `id`, `side` (buyer, seller, reference), `stage`, `mechanism_en`, `mechanism_fr`, `t_survival_low_days`, `t_survival_high_days`, `status`, `basis_en`, `basis_fr`, `source_url` (vide pour une convention de notre fait : S15, V01 à V03) |
| `seller_recovery_times.csv` | étape du vendeur | temps pour remplacer la demande d'un client perdu ou réduire la capacité : `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status`, `basis_en`, `basis_fr` |
| `vendor_survival.csv` | vendeur déposant à la SEC | survie d'un vendeur qui perd un client, d'après son dernier dépôt trimestriel (écrite par `tools/vendor_survival.py` à partir de `data/sec/`, ou lue à la main quand le XBRL ne couvre pas la période : 6-K de Nebius, S-1/A de Nscale, segment des centres de données de Galaxy, dont la trésorerie compte pour zéro) : `vendor`, `covered` (no : `reason_en`, `reason_fr` disent pourquoi, `source_url` donne la page lue), `period_end`, `form`, `period_months`, `cash_months` (trésorerie hors fonds bloqués, moins les avances de clients à rembourser dans l'année, ÷ dépenses mensuelles, chiffre d'affaires moins résultat d'exploitation), `backlog_months` (obligations de prestation restantes ou loyers encore à recevoir, le plus grand des deux, ÷ chiffre d'affaires mensuel), `backlog_concept`, les montants qui les donnent (`cash_bn`, `monthly_expenses_bn`, `monthly_revenue_bn`, `backlog_bn`, en milliards de dollars, pour vérification seulement), `accession`, `source_url` ; un vendeur couvert laisse `reason_en` et `reason_fr` vides, un vendeur non couvert laisse vides les colonnes de période et de montant |
| `backlog_allocation.csv` | couple (client, vendeur couvert) | la part du carnet déposé du vendeur qui part avec ce client (écrite par `tools/vendor_survival.py`) : `buyer`, `seller`, `allocation_rule` (`contract` : le contrat du client est connu, ou bien un achat annuel estimé est pris sur l'horizon par défaut de l'étude, cinq ans, pour qu'un petit client n'hérite jamais d'une part égale d'un gros carnet ; `revenue_share` : le dépôt publie sa part des recettes, appliquée au carnet ; `equal` : ce que les deux premières règles laissent du carnet, partagé à parts égales entre les clients restants), `contract_bn`, `revenue_share`, `lost_backlog_bn` (les parts d'un vendeur somment au plus son carnet : les contrats publiés et les parts de recettes le prennent d'abord, les achats annuels estimés ce qu'ils laissent ; un niveau qui demande plus que le reste garde ses parts ramenées à ce reste, écrit dans `allocation_source` ; arrondi au million de dollars inférieur), `whole_amount` (`yes` : les dates ne séparent pas la part du contrat que tient le carnet déposé, le montant entier est retenu), `allocation_source` ; `contract_bn` et `whole_amount` restent vides hors de la règle `contract`, `revenue_share` hors de la règle `revenue_share` |
| `holder_returns.csv` | coupure décidée par un détenteur | `id`, `holder`, `dependant`, `resource`, `cut_date`, `return_date`, `days`, `scope_en`, `scope_fr`, `source_url` (`cut_date` et `days` restent vides pour une ressource jamais livrée avant la règle, H06) ; le retour du détenteur est noté ici et n'entre jamais dans le ratio |
| `SOURCES_METHOD.csv` | référence de méthode | `key`, `url` |

`python -m csai.dependence` (ou `make dependence`) écrit `results/dependence/`. Un dépendant est exposé quand son
rétablissement médian dure plus longtemps que sa survie médiane.

| fichier | une ligne par | colonnes |
|---|---|---|
| `ratios_by_relation.csv` | relation d'achat en cours et sens | `dependant`, `holder`, `direction` (`buyer_on_seller`, `seller_on_client`), `stage` (celle du vendeur), `dependant_region`, `holder_region`, `alternatives` (autres vendeurs de cette étape déjà employés par l'acheteur, ou autres clients du vendeur), `recovery_row`, `survival_row` (les lignes de `data/dependence` employées), `allocation_rule` (côté vendeur d'un vendeur couvert, la règle qui a donné le carnet du client perdu), `t_recovery_p50_days`, `t_survival_p50_days` (médianes), `ratio_p10`, `ratio_p50`, `ratio_p90`, `order_of_magnitude` (`floor(log10(ratio_p50))`), `deprivation_p50_days` (rétablissement médian moins survie médiane, zéro quand la survie dure plus), `share_draws_recovery_exceeds_survival` |
| `relations_by_order_of_magnitude.csv` | `direction` | une colonne par ordre de grandeur du ratio médian (-1 pour un ratio entre 0,1 et 1, 0 entre 1 et 10…), le nombre de relations |
| `ratios_by_stage.csv` | sens et étape | `direction`, `stage`, `relations`, `ratio_p50_median`, `t_recovery_p50_median_days`, `t_survival_p50_median_days`, `exposed` (relations dont le rétablissement dépasse la survie dans au moins la moitié des tirages) |
| `european_dependants.csv` | sens et région du détenteur, pour les dépendants basés en Europe | `direction`, `holder_region`, `relations`, `ratio_p50_median` |
| `stress_test.csv` | scénario | `scenario` (`openai_default`, `tsmc_halt`, `asml_refused`, `us_cloud_cut_eu`), `description`, `relations_cut`, `dependants`, `exposed_p50`, `exposed_in_90pct_draws` (rétablissement plus long que la survie dans au moins 90 % des tirages), `ratio_p50_median`, `ratio_p50_min`, `ratio_p50_max`, `deprivation_p50_median_days` ; chaque scénario coupe ses relations d'un coup puis les tire à nouveau avec les solutions de rechange qui restent |
| `stress_relations.csv` | relation coupée par un scénario | `scenario`, `dependant`, `holder`, `direction`, `stage`, `alternatives`, `t_survival_p50_days`, `t_recovery_p50_days`, `ratio_p50`, `deprivation_p50_days` |
| `allocation_sensitivity.csv` | vendeur couvert, ses relations côté vendeur tirées sous le partage de `backlog_allocation.csv` (suffixe `_hierarchy`) puis sous l'ancienne part égale (suffixe `_equal`) | `seller`, `relations`, `above_1_hierarchy`, `above_1_equal` (relations dont le ratio médian dépasse 1), `ratio_p50_median_hierarchy`, `ratio_p50_median_equal`, `t_survival_p50_median_days_hierarchy`, `t_survival_p50_median_days_equal`, `rule_contract`, `rule_revenue_share`, `rule_equal` (relations par règle de partage) |

`results/dependence.json` contient les comptes et le test de résistance. Chaque durée est tirée 2 000 fois (loi
triangulaire pour le rétablissement, loi log-uniforme pour la survie, graine aléatoire 20261209).

## `cascade/` (la cascade de défaut, en argent)

Une mesure de concentration et de dette, distincte du ratio de dépendance de `dependence/`.

| fichier | une ligne par | colonnes |
|---|---|---|
| `finances.csv` | vendeur aux comptes déposés | écrit par `tools/cascade_finances.py` à partir de `data/sec/` et de `finances_filed.csv` (converti au taux BCE de la fin de période) : `company` (nœud), `filer`, `period_end`, `span` (quatre derniers trimestres, ou dernier exercice), `revenue_bn`, `ocf_bn` (flux de trésorerie d'exploitation ; pour IREN, moins la hausse sur quatre trimestres de ses passifs sur contrats, avances de clients qui ne se renouvellent pas), `cash_bn` (trésorerie et équivalents), `liquidity_bn` (trésorerie plus placements à court terme ou titres négociables courants), `cash_date`, `form`, `accession`, `source_url`, `prepay_next_bn` (paiements anticipés et dépôts de clients annoncés pour le trimestre suivant, CoreWeave seulement), `prepay_source_url`, tous deux vides pour un vendeur qui n'annonce aucun montant de ce genre ; milliards de dollars |
| `finances_filed.csv` | vendeur qui dépose hors de la SEC (Al Moammar, Larsen & Toubro, Datasection) | relevé à la main dans les comptes déposés : `company`, `filer`, `period_end`, `span`, `currency`, `revenue_m`, `ocf_m`, `cash_m`, `liquidity_m` (millions de la devise du dépôt), `cash_date`, `form`, `source_url`, `quote` |

`python -m csai.cascade` (ou `make cascade`) écrit `results/cascade/` avec `results/cascade.json`. Un scénario vaut
`openai`, `anthropic`, `both` ou `openai_half` ; `horizon_years` vaut 1 ou 2 ; `refi` est la part du principal échu
que le marché refinance (1, 0,5 ou 0).

| fichier | une ligne par | colonnes |
|---|---|---|
| `scenarios.csv` | `scenario`, `horizon_years` et `refi` | `n_failed_p5`, `n_failed_p50`, `n_failed_p95` (entreprises que le choc fait tomber, centiles sur les tirages), `rounds_p50`, `share_draws_chipmaker_failed` (Nvidia, AMD ou Broadcom), `debt_of_failed_labs_mid` (la dette propre du laboratoire défaillant, les véhicules qui lui louent mis à part), `lab_vehicles_mid` (dette des véhicules hors bilan qu'aucune autre entreprise ne rembourse à la place des laboratoires défaillants, chaque prêt compté pour sa part `share_started` de `data/debt/vehicle_rents.csv`, la même à chaque tirage), `debt_in_default_with_vehicles_mid_p5`, `debt_in_default_with_vehicles_mid_p50`, `debt_in_default_with_vehicles_mid_p95` (la dette en défaut plus celle de ces véhicules, tirage par tirage), `debt_in_default_low_p50`, `debt_in_default_mid_p5`, `debt_in_default_mid_p50`, `debt_in_default_mid_p95`, `debt_in_default_high_p50` (dette des entreprises tombées, lectures de `results/debt.json`), `unpublished_holders_mid_p50`, `european_lenders_mid_p50`, `european_borrowers_mid_p50`, `european_borrowers_mid_p95`, `off_balance_mid_p50` (parts de cette dette), `gpu_secured_p50`, `gpu_uncovered_p50`, `gpu_secured_mean`, `gpu_uncovered_mean` (dette garantie par des GPU, puis la part que des GPU amortis sur 3 à 6 ans ne couvrent plus ; la moyenne bouge moins quand un emprunteur tombe dans environ la moitié des tirages), `lost_hardware_bn_per_year_p50`, `lost_compute_bn_per_year_p50`, `lost_models_bn_per_year_p50`, `lost_uses_bn_per_year_p50` (recettes annuelles perdues par couche) |
| `firms.csv` | scénario, horizon, niveau de refinancement et entreprise touchée | `scenario`, `horizon_years`, `refi`, `company`, `layer`, `region`, `share_failed` (part des tirages où le choc la fait tomber), `share_failed_without_shock`, `lost_revenue_mean_bn_per_year`, `tested` (`accounts`, `concentration rule`, `not tested`) |
| `central_paths.csv` | scénario, horizon, niveau de refinancement et entreprise touchée, aux valeurs centrales | `scenario`, `horizon_years`, `refi`, `company`, `layer`, `region`, `lost_bn_per_year`, `failed`, `round` (0 pour le laboratoire du choc), `reason`, `tested` |
| `sensitivity.csv` | essai du défaut d'OpenAI aux valeurs centrales, une hypothèse portée seule à une borne | `assumption` (`central` pour l'essai sans écart), `value`, `horizon`, `refi`, `failed` (les entreprises qui tombent, jointes par `;`), `n_failed` |
| `guarantee_variants.csv` | lecture des garanties de valeur résiduelle de Broadcom, scénario où Anthropic cesse de payer (`anthropic`, `both`), horizon, niveau de refinancement (1,0 ou 0,0) et entreprise que le choc fait tomber dans au moins un tirage sous l'une des lectures | `rvg_reading` (`started`, la lecture centrale de `firms.csv`, pour les seuls baux commencés au dernier dépôt de Broadcom avant la date d'étude, puis `to_date` pour l'exposition à la date d'étude, puis `filed`, le cas haut, pour toutes les baies prévues dans l'horizon, puis `none` pour aucun appel dans l'horizon), `scenario`, `horizon_years`, `refi`, `company`, `tested`, `share_failed` (part des tirages où le choc la fait tomber, les mêmes tirages sous chaque lecture) |
| `guarantee_variants_scenarios.csv` | lecture des garanties de valeur résiduelle, scénario, horizon et niveau de refinancement de `guarantee_variants.csv` | `rvg_reading`, `scenario`, `horizon_years`, `refi`, `n_failed_p50` (nombre médian de défauts causés par le choc), `debt_in_default_mid_p5`, `debt_in_default_mid_p50`, `debt_in_default_mid_p95` (dette de ces défauts en lecture médiane, en milliards de dollars), `lab_vehicles_mid` (dette des véhicules qu'aucune autre entreprise ne rembourse à la place des laboratoires défaillants, chaque prêt compté pour sa part de `data/debt/vehicle_rents.csv` sous cette lecture, celle de `started` pour `none`), `debt_in_default_with_vehicles_mid_p50`, `debt_in_default_with_vehicles_mid_p95` (la somme des deux), `share_draws_chipmaker_failed` |
| `time_vs_money_openai.csv` | vendeur, défaut d'OpenAI sur un an | `company`, `ratio_time_p50`, `exposed_in_time` (d'après `results/dependence/stress_relations.csv`), `share_failed_refi_100`, `share_failed_refi_50`, `share_failed_refi_0` (part des tirages où il tombe, à chaque niveau de refinancement), `tested_in_money`, `diverge` (les deux lectures se contredisent), `reason` |

Chaque scénario compte 1 000 tirages (graine 20261210).

## `archive.csv` (une ligne par adresse citée)

Écrit par `python tools/archive_sources.py`, qui demande à la Wayback Machine la copie existante la plus proche de
chaque source des flux et des instruments de dette, une requête à la fois. Pour une adresse sans copie, `--save`
demande une capture nouvelle à Save Page Now (une à la fois, à 8 à 15 s d'intervalle, avec un journal hors de
`data/` qui permet de reprendre) ; `--recheck` interroge ensuite de nouveau ces adresses, pour que les copies
nouvelles entrent dans cette table.

| colonne | sens |
|---|---|
| `url` | l'adresse citée (`source_url` ou `date_source_url` d'un flux ou d'un instrument de dette) |
| `archive_url` | la copie la plus proche dans la Wayback Machine, vide quand il n'y en a pas |
| `archive_timestamp` | son heure de capture, `AAAAMMJJhhmmss` |
| `status` | `archived`, `none` (aucune copie) ou `error` (aucune réponse après les relances) |
| `checked_on` | le jour de la vérification |

## Les preuves du recensement et des vérifications

Écrites par `python tools/evidence_tables.py` à partir des fichiers de travail du recensement (privés, voir la
docstring du script).

| fichier | une ligne par | colonnes |
|---|---|---|
| `inclusion.csv` | entreprise de `nodes.csv` (<!-- n:nodes -->1 369<!-- /n -->) | `id` ; `inclusion_rule`, le seuil qu'elle passe (`legacy_80` pour les 80 entreprises choisies avant que les seuils ne soient écrits, `models_release`, `models_raise`, `compute_mw`, `compute_funding`, `compute_tenant`, `compute_telecom` pour un opérateur de télécoms dont le calcul d'IA est publié en EFLOPS ou retenu par la règle de l'étude sur les opérateurs, `hardware_share` pour une part d'IA d'au moins 20 % du revenu, `hardware_value` pour un revenu d'IA d'au moins 1 Md$, `hardware_exposure` pour une valeur de plus de 1 Md$ avec une exposition aux centres de données d'IA qu'aucun chiffre ne mesure, `uses_buyer` pour une application d'IA qui achète à une entreprise suivie, `uses_seller` pour un vendeur de données d'entraînement à qui un laboratoire suivi achète, `uses_own_model`, `finance_commitment` pour un fonds qui a engagé au moins 1 Md$ dans des entreprises suivies, en fonds propres ou en dette, sur source, `unknown`) ; `inclusion_evidence_en`, `inclusion_evidence_fr`, le chiffre et sa source ; `estimated`, vrai quand le chiffre est notre estimation ; `source_url` |
| `excluded.csv` | entreprise examinée puis laissée dehors (<!-- n:data/excluded.csv -->2 601<!-- /n -->) | `id`, `name`, `country`, `layer` ; `threshold_missed` (`hardware_share`, `hardware_value`, `hardware_exposure` pour un service public sans contrat nommé avec une entreprise suivie (décision 80), `uses_buyer` pour un éditeur de logiciels ou un constructeur automobile sans achat sourcé (décisions 71, 77, 79), `compute_mw_or_funding`, `compute_tenant`, `models_release_or_raise`, `models_own_model`, `subsidiary` pour une filiale comptée chez sa mère, `public_body` pour un laboratoire ou un véhicule public gardé dans `flows_states.csv`, `out_of_layers`, `headquarters_elsewhere`, `no_value_found`) ; `value_found`, le chiffre trouvé ou estimé ; `sources_searched` ; `reason_en`, `reason_fr` ; `examined_on`, le jour du dernier examen ; `status`, `out` ou `to_reopen` quand la dernière recherche demande un nouvel examen |
| `flows_evidence.csv` | flux de `flows_companies.csv` puis de `flows_states.csv` (<!-- n:data/flows_evidence.csv -->3 130<!-- /n -->) | `flow_id` ; `source_type` (`filing`, `official_text`, `company_release`, `press`, `estimate` quand `proof` vaut estimated, `other` pour une encyclopédie ou une base de levées), lu dans le domaine de `source_url` ; `quote`, la phrase de la source quand une vérification la cite ; `quote_of`, ce que cette phrase prouve (`amount` le montant, `link` le lien entre les deux parties, `input` la donnée d'entrée d'une estimation, prix, volume ou part du revenu ; vide quand la vérification ne le dit pas ou que la phrase vient du calcul) ; `verification`, le dernier verdict de la relecture à la source première (`confirmed_filing`, `source_upgraded`, `corrected`, `not_in_filings`, `filing_unreachable`, `still_undisclosed`, `confirmed_second_reader`, `not_checked`) ; `checked_on` |
| `errata.csv` | cellule de fond modifiée sur une ligne publiée | `table`, `row_id`, `column` (`row` pour une ligne retirée), `old_value`, `new_value`, `reason_en`, `reason_fr`, `source_url`, `date` du commit qui a publié le changement |
