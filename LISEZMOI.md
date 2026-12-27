# L'argent de l'IA tourne-t-il en rond ?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)
[![full](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/full.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/full.yml)

<p align="center"><a href="figures/boucle-fr.svg"><img src="figures/boucle-fr.png" width="100%" alt="La boucle de l'argent de l'IA est ouverte : les achats (en bleu) écrasent les participations des vendeurs (en orange) entre modèles, calcul et matériel"></a></p>

<p align="center"><em>La boucle de l'argent de l'IA est ouverte : les achats (en bleu, <!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3 700<!-- /n --> milliards de dollars) écrasent les participations des vendeurs chez leurs clients (en orange). L'épaisseur est proportionnelle au montant.</em></p>

Nvidia investit chez OpenAI, qui lui achète des puces : l'argent de l'IA tournerait-il en rond ? Ce dépôt réunit les
données, le code et les figures d'une étude qui mesure ce mouvement flux par flux. Elle suit
<!-- n:nodes -->1 328<!-- /n --> entreprises et fonds dans <!-- n:countries -->55<!-- /n --> pays, ainsi que les États qui financent l'IA.
Les tables reflètent la mise à jour du recensement du 27 décembre 2026, après la version 2.0.0.

- [METHODE.md](METHODE.md) définit chaque mesure par sa formule, ses hypothèses et un exemple chiffré.
- [REGLES.md](REGLES.md) donne les règles de comptage, chacune avec une ligne de `data/` qui l'applique.
- [CHANGELOG.md](CHANGELOG.md) retrace les changements d'une version à l'autre, avec un résumé en français.

## Pourquoi ce dépôt existe

Chaque nombre de l'étude vient avec sa source, son statut de preuve et sa méthode. Ce dépôt sert à :

- **vérifier** : chaque nombre remonte à une ligne de table, à sa source et à son calcul, sans
  avoir à croire qui que ce soit sur parole ;
- **recalculer** : `make everything` refait chaque résultat et chaque figure à partir des tables ; un changement
  d'hypothèse montre aussitôt quels résultats bougent ;
- **réutiliser** : les tables sont libres d'usage sous licence CC BY 4.0, pour une thèse, un article, une rédaction ou
  un régulateur ;
- **compléter** : un flux qui manque, ou un montant publié depuis, entre dans les tables, puis toute l'étude se
  recalcule.

## Ce que disent les données, en un paragraphe

Le relevé compte <!-- n:flows_companies -->2 699<!-- /n --> flux d'argent entre entreprises, dont <!-- n:flows_companies_current -->2 419<!-- /n --> en cours au 27 décembre 2026. S'y ajoutent <!-- n:flows_states -->390<!-- /n -->
flux entre des États et ces entreprises. Chaque flux a sa source, sa date (au jour près quand une source la donne),
son statut et son montant, à défaut la mention « non communiqué ». Les participations des vendeurs chez leurs
clients couvrent <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5,6<!-- /n --> % des <!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3 700<!-- /n --> milliards de dollars d'achats en cours. Deux laboratoires d'IA, OpenAI et Anthropic,
paient ou promettent <!-- n:results/measures.json:deterministic.H1_mid.labs_share_of_purchases|pct -->54,6<!-- /n --> % de ces achats. Les loueurs de
calcul du milieu empruntent pour construire. La dette liée à l'IA atteint <!-- n:results/debt.json:totals.ai_debt.mid|int -->1 077<!-- /n --> milliards de dollars en lecture
médiane. Chaque nombre est marqué publié, estimé ou non communiqué.

### À côté du Bulletin 137 de la BRI

La Banque des règlements internationaux mesure elle aussi la circularité de l'argent de l'IA, sur une autre base
(Frost, Kansal, Rishabh, Shreeti et Zhang, « Circular relationships among AI firms », BIS Bulletin no 137, 1er octobre
2026). Son échantillon réunit 1 246 entreprises d'IA avec leurs opérations de 2021 à 2025 recensées par PitchBook et
FactSet. Là, 46,4 % de la valeur des investissements entre deux entreprises d'IA va à une entreprise qui commerce
aussi avec son investisseur, dans un sens ou dans l'autre, chaque tour compté en entier. En nombre, 16,1 % de ces
opérations sont dans ce cas. Selon la définition de la BRI, le relevé donne <!-- n:results/measures.json:deterministic.H1_mid.investments_with_trade_share|pct -->80,9<!-- /n --> % de la valeur des
investissements en cours entre entreprises, faits entre deux entreprises qui commercent aussi. En nombre de couples
investisseur-cible, la part vaut <!-- n:results/measures.json:deterministic.H1_mid.investment_pairs_with_trade_share|pct -->17,1<!-- /n --> % (`investments_with_trade_share` et `investment_pairs_with_trade_share` dans
`results/measures.json`). Les parts en nombre concordent. Les parts en valeur s'écartent, car le relevé chiffre chaque
engagement en cours en décembre 2026 quand la BRI additionne la valeur publiée des tours conclus de 2021 à 2025. Les
<!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5,6<!-- /n --> % plus haut sont une lecture plus étroite. De chaque participation, ils ne retiennent que la part que
couvrent les achats du client à son investisseur, rapportée à tous les achats en cours.

## Le recensement

L'étude suit <!-- n:nodes -->1 328<!-- /n --> entreprises et fonds dans <!-- n:countries -->55<!-- /n --> pays répartis entre les <!-- n:zones -->18<!-- /n --> zones d'étude.
Les États-Unis en comptent <!-- n:nodes_in:usa -->521<!-- /n -->, l'Europe <!-- n:nodes_in:europe -->198<!-- /n --> et la Chine <!-- n:nodes_in:chine -->217<!-- /n -->, Hong Kong compris. Les dernières entrées comprennent
des entreprises dont le siège est en Afrique du Sud, en Nouvelle-Zélande, au Bangladesh et à Chypre. Chaque entreprise garde à
la fois son pays et sa zone d'étude. Une zone d'étude est un pays ou un groupe de pays que la recherche a parcouru
d'un seul tenant.

Une entreprise entre quand elle passe le seuil écrit de sa couche :

- **modèles** : elle entraîne ses propres modèles de fondation, en a publié un ou a levé au moins 100 millions de
  dollars ;
- **calcul** : au moins 100 MW de capacité d'IA liés à un engagement (financement, chantier commencé ou client
  signé), ou au moins 500 millions de dollars levés pour le calcul d'IA ; un colocataire compte quand une source
  nomme un locataire d'IA ;
- **matériel** : au moins 1 milliard de dollars de revenu ou de valeur, dont les centres de données d'IA font au
  moins 20 % du revenu ou 1 milliard ;
- **usages** : une application ou une plateforme d'IA valant au moins 1 milliard de dollars qui achète, sur source,
  du calcul ou des modèles à une entreprise déjà suivie (par exemple Palantir, Databricks, Cognition, Perplexity).

Quand une entreprise ne publie pas sa part d'IA, une estimation à méthode écrite tranche, recoupée par des sources.
Le siège décide du pays : un dépôt réglementaire d'abord, le lieu de fondation sinon. Chaque valeur a sa source et sa
date. Une valeur vieille de plus de deux ans est signalée comme ancienne. La raison d'entrée de chaque entreprise est
dans [`data/inclusion.csv`](data/inclusion.csv), les entreprises restées dehors dans
[`data/excluded.csv`](data/excluded.csv).

<!-- n:nodes_without_flows -->81<!-- /n --> de ces entreprises n'apparaissent encore dans aucun flux entre
entreprises. Elles passent le seuil de leur couche, mais aucun flux sourcé ne les relie pour l'instant à une autre
entreprise du relevé. La plupart fabriquent du matériel (Daikin, Eaton, Texas Instruments, GlobalFoundries) ;
d'autres vendent du logiciel ou des services de cloud (Adobe, IBM, Cloudflare). Treize ont une ligne dans
`flows_states.csv` ou dans `debt/instruments.csv`. Le recensement les garde pour rendre visibles les endroits où les
flux entre entreprises restent à documenter.

Le recensement est passé de 80 entreprises le 14 décembre 2026 à sa taille actuelle vague après vague, comme le
raconte [CHANGELOG.md](CHANGELOG.md).

## Comment les données ont été réunies

L'étude relève chaque transfert d'argent connu entre les entreprises qu'elle suit : un achat, une prise de
participation, un prêt, une subvention. Chaque transfert est un **flux**, une ligne de tableau.

**D'où viennent les flux.** Pour chaque entreprise, la recherche a examiné ses contrats, ses clients, ses
investisseurs et ses prêteurs, dans la langue de son pays. Les sources se classent par confiance. Viennent d'abord
les documents qu'une entreprise cotée remet au régulateur de sa bourse (la SEC aux États-Unis, cninfo en Chine,
EDINET au Japon, DART et KIND en Corée du Sud, MOPS à Taïwan), car elle répond de ce qu'elle y écrit. Le communiqué
de l'entreprise vient ensuite, puis la presse reconnue quand rien d'officiel n'existe. Un chiffre lu dans la presse
est alors cherché dans le document officiel, qui remplace l'article une fois trouvé. Un client ou un sens de
paiement nommé par une seule source fragile demande une seconde source, indépendante.

**Ce que dit un flux.** Chaque ligne donne qui paie et qui est payé, s'il s'agit d'un achat ou d'un investissement,
la date (au jour près quand la source la donne), le statut (payé, signé, annoncé, en discussion, terminé) puis
l'adresse de la source. Le montant s'écrit comme la source l'écrit, car « jusqu'à 40 », « 4 par an » ou
« au moins 1 » ne pèsent pas pareil.

**Quand aucun montant n'est publié.** Une ligne dont aucune méthode n'approche le montant garde « non communiqué » :
le lien existe, son montant reste inconnu. Quand une méthode raisonnable existe, elle donne une estimation, par
exemple un prix unitaire multiplié par un volume ou la part d'un tour de table au prorata des investisseurs connus.
La ligne écrit alors son calcul et donne une fourchette plutôt qu'un chiffre exact, avec `proof` = estimated. Sa
`confidence` dit toujours la certitude du lien lui-même (règle 69). Une estimation cède sa place dès qu'un chiffre
publié paraît.

**Ne jamais compter deux fois le même argent.** L'argent qui circule à l'intérieur d'un groupe ne compte pas. Un prêt
d'une banque publique va dans la dette, jamais aussi dans les subventions. Un rachat payé en actions ne crée aucun
flux, car l'investissement des actionnaires dans la cible compte déjà cette valeur. Un flux reste attribué à
l'entreprise qui a reçu l'argent, même quand une autre la rachète plus tard. [REGLES.md](REGLES.md) donne chacune de
ces règles avec une ligne en exemple.

**L'argent public et la dette.** Deux tableaux à part complètent les flux entre entreprises. L'un relève l'argent
des États et des fonds publics, lu dans les textes officiels. L'autre relève la dette liée à l'IA (obligations,
prêts, garanties, loyers promis), avec la phrase de la source recopiée mot pour mot.

**Relire.** Après chaque vague de recherche, chaque ligne est rouverte face à sa source première. Un relecteur qui
n'a pas écrit les lignes tire des flux au hasard pour mesurer le taux d'erreur. `make check` vérifie enfin que chaque
entreprise citée existe, que chaque montant écrit correspond aux nombres rangés à côté, que chaque ligne a une source
et une date. La façon dont chaque flux a été vérifié est dans [`data/flows_evidence.csv`](data/flows_evidence.csv),
chaque correction faite à une ligne déjà publiée dans [`data/errata.csv`](data/errata.csv). [METHODE.md](METHODE.md)
décrit la méthode en entier.

## Publié, estimé, non communiqué : par zone d'étude

Seuls <!-- n:proof_pct:reported|int -->13<!-- /n --> % des flux entre entreprises ont un montant publié. Nous estimons <!-- n:proof_pct:estimated|int -->82<!-- /n --> % d'entre eux ; <!-- n:proof_pct:undisclosed|int -->5<!-- /n --> % n'ont aucun montant. Le tableau donne, pour chaque zone d'étude, la part
de ses flux dont le montant est publié, estimé ou non communiqué. La dernière colonne donne la part dont la source
est un document remis à un régulateur de marché ou à une bourse (SEC, cninfo, HKEXnews, EDINET, KIND, MOPS, Tadawul
et leurs semblables). Un flux compte dans la zone de son payeur comme dans celle de son payé, lues dans `nodes.csv`.
Un flux entre deux zones compte donc dans les deux. Les parts se calculent sur le nombre de flux, pas sur les
dollars.

<!-- table:zones -->
| zone d'étude | flux | publié | estimé | non communiqué | source déposée |
|---|---|---|---|---|---|
| États-Unis | 2 004 | 12 % | 83 % | 5 % | 15 % |
| Chine | 479 | 18 % | 76 % | 6 % | 37 % |
| Europe | 461 | 10 % | 87 % | 3 % | 14 % |
| Japon | 189 | 25 % | 67 % | 7 % | 23 % |
| Taïwan | 204 | 19 % | 65 % | 17 % | 29 % |
| Corée du Sud | 171 | 11 % | 84 % | 5 % | 35 % |
| Inde | 68 | 10 % | 81 % | 9 % | 1 % |
| Israël | 36 | 8 % | 86 % | 6 % | 11 % |
| Canada | 66 | 3 % | 95 % | 2 % | 27 % |
| Golfe | 48 | 21 % | 75 % | 4 % | 15 % |
| Singapour | 34 | 12 % | 88 % | 0 % | 18 % |
| Asie du Sud-Est | 19 | 11 % | 89 % | 0 % | 26 % |
| Australie et Nouvelle-Zélande | 37 | 22 % | 78 % | 0 % | 46 % |
| Amérique latine | 15 | 0 % | 100 % | 0 % | 7 % |
| Russie, Turquie | 3 | 0 % | 100 % | 0 % | 0 % |
| Asie du Sud | 1 | 0 % | 100 % | 0 % | 0 % |
| Afrique | 1 | 0 % | 100 % | 0 % | 0 % |
| **tous les flux** | **2 699** | **13 %** | **82 %** | **5 %** | **20 %** |
<!-- /table -->

Lu le 27 décembre 2026 dans `data/flows_companies.csv` et `data/nodes.csv`. En nombre de lignes, les dépôts à la SEC
forment le plus gros groupe de sources (<!-- n:flows_sec -->303<!-- /n --> flux). En part, les flux qui touchent les États-Unis reposent moins
souvent sur un dépôt que ceux de la Chine ou de la Corée du Sud. Toute comparaison entre zones hérite de ce biais.

## Les tables

GitHub affiche chaque fichier CSV du tableau suivant comme un tableau consultable, avec recherche : cliquez sur son nom pour le parcourir.

| table | lignes | contenu |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | <!-- n:flows_companies -->2 699<!-- /n --> | chaque flux entre deux entreprises : qui paie qui, achat ou investissement, montant, année, statut, source, calcul |
| [`data/flows_states.csv`](data/flows_states.csv) | <!-- n:flows_states -->390<!-- /n --> | chaque flux entre un État (ou un fonds public) et une entreprise |
| [`data/nodes.csv`](data/nodes.csv) | <!-- n:nodes -->1 328<!-- /n --> | les entreprises : zone d'étude, pays, couche (matériel, calcul, modèles, usages), valeur et sa source |
| [`data/inclusion.csv`](data/inclusion.csv) | <!-- n:data/inclusion.csv -->1 328<!-- /n --> | la raison d'entrée de chaque entreprise : la règle de seuil qu'elle passe, le chiffre qui la passe, sa source, s'il est estimé |
| [`data/excluded.csv`](data/excluded.csv) | <!-- n:data/excluded.csv -->2 643<!-- /n --> | les entreprises examinées et laissées dehors : le seuil manqué, le chiffre trouvé, les sources cherchées, le motif, la date |
| [`data/flows_evidence.csv`](data/flows_evidence.csv) | <!-- n:data/flows_evidence.csv -->3 089<!-- /n --> | la vérification de chaque flux des deux tables de flux : sorte de source, phrase citée, verdict, date |
| [`data/errata.csv`](data/errata.csv) | <!-- n:data/errata.csv -->709<!-- /n --> | chaque correction faite à une ligne déjà publiée : ancienne valeur, nouvelle valeur, motif, source, date |
| [`data/archive.csv`](data/archive.csv) | <!-- n:data/archive.csv -->2 634<!-- /n --> | les copies archivées des sources (Wayback Machine), remplies une requête à la fois |
| [`data/external_anchors.csv`](data/external_anchors.csv) | <!-- n:external_anchors -->174<!-- /n --> | les nombres pris hors des flux (comptes déposés, revenus, émissions d'obligations), chacun avec sa source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | <!-- n:debt_instruments -->413<!-- /n --> | la dette liée à l'IA : obligations, prêts, véhicules de centres de données, garanties, avec la citation exacte de la source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | <!-- n:debt_tranches -->408<!-- /n --> | les tranches d'obligations, recopiées des fiches de prix et des avis d'émission |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | <!-- n:debt_lenders -->82<!-- /n --> | les prêteurs et leur type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | <!-- n:data/debt/maturities.csv -->24<!-- /n --> | les échéanciers des comptes déposés |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | <!-- n:data/debt/equity_raises.csv -->7<!-- /n --> | les capitaux levés en Bourse |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | <!-- n:hyperscaler_cash -->55<!-- /n --> | flux de trésorerie d'exploitation et dépenses d'investissement d'Amazon, Alphabet, Microsoft, Meta et Oracle, trimestre par trimestre depuis 2024, d'après leurs comptes déposés à la SEC (refait par `tools/sec_cash.py` à partir des données XBRL gardées dans `data/sec/`) |

La description colonne par colonne est dans [DICTIONNAIRE.md](DICTIONNAIRE.md). `make counts` réécrit les nombres
de lignes de ce document à partir de `data/`.

Les résultats calculés à partir de ces tables sont dans [`results/`](results/). Chaque nombre clé est dans
`measures.json` et `debt.json`. Les tables que lisent les figures sont dans `results/tables/` (paires
d'aller-retour, exposition de chaque vendeur, flux entre couches et entre zones, dette par emprunteur et par
prêteur, les 2 000 tirages de chaque scénario de Monte-Carlo).

## Les figures

[Ouvrir la galerie complète des figures](FIGURES.fr.md).

[`figures/`](figures/) contient les onze figures de l'étude en français et en anglais, chacune en SVG, PDF et PNG.
Dix d'entre elles, toutes sauf la figure de robustesse, ont aussi une version téléphone de 360 de large (`-mobile`).
La dépendance et la cascade en ajoutent deux chacune, dans `figures/dependence/` et `figures/cascade/`.
`make figures` redessine les onze à partir des tables avec le code de ce dépôt, sans bibliothèque de dessin
extérieure. Le SVG est écrit à la main (`src/csai/svg.py`, `src/csai/figures.py`, `src/csai/figmobile/`). Les logos
sont posés à poids visuel égal, mesuré sur leur encre (`src/csai/marks.py`). rsvg-convert tire ensuite de chaque SVG
un PDF et un PNG. Comme dans un journal, un logo nomme l'entreprise.

| figure | ce qu'elle montre, en mots | fichier (français) |
|---|---|---|
| La boucle de l'argent de l'IA est ouverte | Achats et participations entre les entreprises, regroupés en quatre couches (matériel, calcul, modèles, usages), avec l'argent extérieur qui entre. Les achats écrasent les participations des vendeurs chez leurs clients. | [`figures/boucle-fr.svg`](figures/boucle-fr.svg) |
| Ce que chaque aller-retour rend au vendeur | Pour chaque paire où un vendeur détient une participation chez son client, ce que le client lui achète, puis la part de ces achats que la participation couvre. | [`figures/aller-retour-fr.svg`](figures/aller-retour-fr.svg) |
| Les mesures de la boucle bougent peu d'une hypothèse à l'autre, la concentration beaucoup | Médiane et intervalle à 90 % de 2 000 tirages pour chacune des quatre hypothèses (un ou cinq ans pour un flux annuel, montants non communiqués à zéro ou imputés). | [`figures/robustesse-fr.svg`](figures/robustesse-fr.svg) |
| Ce que les deux laboratoires promettent de payer chaque année, face à ce qu'ils encaissent | Les promesses d'achat de calcul déclarées par OpenAI et Anthropic, ramenées à l'année, à côté de leur chiffre d'affaires en rythme annuel. | [`figures/promesses-fr.svg`](figures/promesses-fr.svg) |
| Les vendeurs qui ont reçu le plus de promesses des deux laboratoires, rapportées à leur propre valeur | Pour chaque vendeur, les promesses d'achat reçues d'OpenAI et d'Anthropic divisées par sa capitalisation ou sa dernière valorisation, sur une échelle logarithmique. | [`figures/exposition-fr.svg`](figures/exposition-fr.svg) |
| L'argent public de l'IA entre par les deux extrémités de la chaîne | Flux en cours d'un État ou d'un véhicule public vers une entreprise, par nature d'argent (subvention, fonds propres, prêt, contrat) et par couche. | [`figures/etats-fr.svg`](figures/etats-fr.svg) |
| Deux bulles, deux chemins de la perte : où se place l'IA | Pour la bulle internet de 2000, la crise de 2008 et l'IA de 2026 : qui finance, qui porte la perte, par où elle se propage, ce qui reste. | [`figures/bulles-fr.svg`](figures/bulles-fr.svg) |
| Qui emprunte pour l'IA, combien et auprès de qui | La dette liée à l’IA par emprunteur sur une échelle logarithmique, avec les petits montants en millions de dollars, la répartition par type de prêteur, la part gagée sur des puces ou des centres de données et la part hors bilan. | [`figures/dette-fr.svg`](figures/dette-fr.svg) |
| Si OpenAI cessait de payer : qui attend son argent et ce que chacun doit déjà | Vendeur par vendeur, les promesses d'achat en cours d'OpenAI, la part d'OpenAI dans tout ce qu'on promet à ce vendeur, la promesse rapportée à la valeur du vendeur, puis la dette liée à l'IA qu'il doit, par type de prêteur. | [`figures/chaine-fr.svg`](figures/chaine-fr.svg) |
| Ce que les géants du cloud encaissent et ce qu'ils dépensent pour bâtir | Chaque trimestre depuis 2024, pour Amazon, Alphabet, Oracle, Meta et Microsoft, le flux de trésorerie d'exploitation (barres) face aux dépenses en terrains, bâtiments et serveurs (trait), d'après leurs comptes déposés à la SEC. | [`figures/tresorerie-fr.svg`](figures/tresorerie-fr.svg) |
| Toutes les puces avancées passent par ASML, peu de leur argent | Ce que reçoivent chaque année les fabricants de matériel, puis qui paie ASML, d'après les flux en cours pris au milieu des estimations. | [`figures/asml-fr.svg`](figures/asml-fr.svg) |
| Le ratio de dépendance, relation par relation | Pour chaque achat en cours, dans les deux sens, le temps de rétablissement divisé par le temps de survie (médiane des tirages), sur une échelle logarithmique. Sous 1, le dépendant se rétablit avant d'être à sec. | [`figures/dependence/ratios-fr.svg`](figures/dependence/ratios-fr.svg) |
| Le test de résistance de Simchi-Levi, quatre scénarios | Quand OpenAI cesse de payer, quand TSMC s'arrête, quand la licence d'ASML est refusée, quand le cloud américain est coupé pour les clients européens : temps de survie et temps de rétablissement des dépendants touchés, en jours. | [`figures/dependence/stress-fr.svg`](figures/dependence/stress-fr.svg) |
| Quand OpenAI cesse de payer | Recettes annuelles perdues par chaque entreprise touchée, avec la part des tirages où elle fait défaut dans l'année, selon la part des échéances de dette que le marché accepte de refinancer. | [`figures/cascade/openai-fr.svg`](figures/cascade/openai-fr.svg) |
| La dette en défaut, scénario par scénario | Dette des entreprises que le choc fait tomber dans l'année, médiane des tirages avec l'étendue du 5e au 95e centile ; la dette propre du laboratoire défaillant est donnée à part. | [`figures/cascade/debt-fr.svg`](figures/cascade/debt-fr.svg) |

## Le ratio de dépendance, en temps

Pour chaque relation d'achat en cours, dans les deux sens, [`src/csai/dependence.py`](src/csai/dependence.py)
calcule le ratio de dépendance T_rétablissement / T_survie. Le numérateur mesure le délai dont le dépendant a besoin pour
retrouver le service sans aide du détenteur. Le dénominateur mesure combien de jours son activité se poursuit après
la décision de coupure. Les deux durées sont en jours et viennent de la littérature des chaînes d'approvisionnement
(Simchi-Levi, 2014 et 2020 ; ISO 22301). Aucun agrégat n'est exprimé ni pondéré en dollars. La chaîne compte treize étapes, des
matériaux et de la lithographie jusqu'aux applications. Les durées sourcées sont
dans [`data/dependence/`](data/dependence/), les résultats dans `results/dependence/`, les deux figures dans
`figures/dependence/`. Lancer `make dependence`. [METHODE.md](METHODE.md#la-dépendance-dans-le-temps) en déroule un
exemple.

## La cascade de défaut, en argent

[`src/csai/cascade.py`](src/csai/cascade.py) écrit le scénario de Steve Eisman comme une simulation en dollars. Un laboratoire cesse de payer ses
promesses d'achat (OpenAI, Anthropic, les deux, ou OpenAI qui n'en paie que la moitié). Chaque vendeur perd la part annuelle de ces promesses. Il
fait défaut quand sa trésorerie, ses titres liquides et son flux d'exploitation ne couvrent plus ce qu'il doit sur un ou deux ans. Cette somme
réunit la marge perdue, les achats promis pour servir le client défaillant, la dette échue que le marché ne refinance pas, les garanties
appelées. Un vendeur en défaut cesse à son tour de payer ses fournisseurs. La simulation s'arrête quand plus aucun défaut n'apparaît. Le
refinancement par le marché (100 %, 50 %, 0 %) distingue les scénarios. Les paiements anticipés que CoreWeave annonce pour le trimestre suivant
comptent comme trésorerie, moins la part des clients défaillants. Les vendeurs qui déposent hors de la SEC (Al Moammar à Riyad, Larsen & Toubro
en Inde, Datasection à Tokyo) passent le même test sur leurs comptes déposés, dans
[`data/cascade/finances_filed.csv`](data/cascade/finances_filed.csv). Larsen & Toubro y répond par les comptes de tout le groupe, sa filiale de
centres de données n'en publiant pas. Chez Datasection, les revenus encaissés d'avance pour des centres pas encore ouverts sortent du flux
d'exploitation, dont ils faisaient 89 %. Les loueurs de calcul sans comptes publiés, Volta, Start Campus et Yotta compris, tombent quand leurs
acheteurs défaillants détiennent au moins la moitié des promesses qu'ils reçoivent. `results/cascade.json` donne aussi le résultat sans les
paiements anticipés de CoreWeave (`without_prepayments`). La simulation mesure la concentration et la dette, pas la dépendance dans le temps. Les
comptes des vendeurs sont dans [`data/cascade/finances.csv`](data/cascade/finances.csv), les résultats dans `results/cascade/`, les deux
graphiques dans `figures/cascade/`. Lancer `make cascade` pour la recalculer. [METHODE.md](METHODE.md#la-cascade-de-défauts)
en donne le test complet.

## Limites

Pour chacune des limites connues de l'étude, le paragraphe précise ce qui a été cherché.

- **La plupart des montants sont estimés.** Peu de flux entre entreprises ont un montant publié. La plupart portent
  une estimation, quelques-uns aucun montant (tableau plus haut, recompté par `make counts`). Les mesures donnent donc
  des fourchettes. Les tirages de Monte-Carlo
  comptent les montants manquants pour zéro dans une lecture ; dans l'autre, chacun prend le montant publié d'un flux
  semblable (même nature, mêmes couches).
- **La Corée du Sud sans DART.** DART, le registre sud-coréen, interdit sa visionneuse aux robots par son
  robots.txt. Son interface de programmation demande une clé liée à un compte. Les dépôts sud-coréens ont été lus
  sans clé, dans KIND par un navigateur à un rythme humain, puis dans les rapports que SK Telecom et KT déposent aussi
  à la SEC (EDGAR). Au 20 décembre 2026, 19 des 36 lignes que DART bloquait reposent sur un dépôt ; les autres
  gardent leur source de presse ou d'entreprise.
- **Le Japon avec une partie d'EDINET.** L'interface de programmation d'EDINET demande une clé. Sa recherche de
  documents, gratuite, a servi à la place, notamment pour lire le rapport semestriel de Datasection.
- **Taïwan à la main.** MOPS ne s'ouvre que dans un navigateur. Ses dépôts y ont été lus, une requête à la fois.
- **L'Afrique.** Aucune entreprise ne passe le seuil. Cassava Technologies (Le Cap) n'a bouclé ni 500 millions de
  dollars de financement ni 100 MW ; Igoudar Dakhla (Maroc, 500 MW) n'a ni financement bouclé ni client signé. Le
  Kenya, l'Égypte, le Nigeria et le Rwanda n'ont donné aucune entreprise au seuil. Teraco compte sous sa maison mère,
  Digital Realty.
- **L'Asie centrale.** Aucune entreprise ne passe le seuil. Kazakhtelecom a déployé environ 880 GPU ; l'Ouzbékistan
  compte deux grappes d'environ 1 MW chacune. Firebird, partenaire de Nvidia pour la vallée de centres de données
  prévue au Kazakhstan, se présente comme américaine et relève du lot des États-Unis.
- **La Turquie, une entreprise.** VNGRS y passe le seuil : elle a préentraîné le modèle de langue Kumru depuis
  zéro. Turkcell reste dehors (50 MW, part d'IA non publiée) ; le modèle BİLGE vient de TÜBİTAK, un organisme
  public.
- **L'Amérique latine réduite au Brésil.** Six entreprises y passent le seuil, toutes brésiliennes. Au Mexique,
  au Chili, en Argentine, en Colombie et en Uruguay, la capacité d'IA appartient à des opérateurs étrangers. Les
  projets locaux y manquent d'engagement (QRO3 de KIO, campus de Fermaca, Stargate Argentine, encore à l'état de
  lettre d'intention).
- **Des entreprises sans flux.** <!-- n:nodes_without_flows -->81<!-- /n --> entreprises passent le seuil sans
  aucun flux sourcé vers une autre entreprise du relevé (voir [Le recensement](#le-recensement)).
- **Des avances de clients traitées de deux façons.** Les avances de Datasection sortent de son flux d'exploitation
  dans la cascade, celles de CoreWeave y restent, car elles suivent des livraisons en cours ([REGLES.md](REGLES.md),
  règle 67).
- **Les logos.** Sept entreprises n'ont pas de logo à portée sans contourner une protection : Kinsus, Eugene
  Technology, Powerleader, TARS, DataVolt, Qai, Element Labs. Soixante-dix autres, entrées pour la plupart après le
  15 décembre 2026, n'ont pas encore de fichier de logo.
- **Les contrats secrets.** Un contrat tenu secret échappe au relevé, qui ne voit que l'argent ayant laissé une trace
  publique.

## Tout recalculer

Les mesures, la couche dette, la dépendance et la cascade se recalculent à partir de `data/` avec le code de
`src/csai/`.

```bash
conda env create -f environment.yaml      # ou : pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make everything                           # chaque résultat et chaque figure, puis les tests rapides (20 à 60 minutes)
make all                                  # results/ et results/debt/ seulement
make figures                              # chaque figure, en SVG, PDF et PNG (il faut rsvg-convert et les polices de fonts/)
make check                                # contrôles de cohérence de chaque table de data/
make dependence                           # le ratio de dépendance en temps : results/dependence/ et ses figures
make cascade                              # la cascade de défaut en argent : results/cascade/ et ses figures
make counts                               # réécrit les nombres et les tableaux marqués dans les fichiers Markdown
make test                                 # les tests ; chaque fichier de results/ contre son empreinte publiée
make test-fast                            # les tests sans le recalcul de results/ (une minute)
```

- `src/csai/amounts.py` lit les montants tels que les tables les écrivent (`13`, `≈ 41/yr`, `up to 40`,
  `at least 110`, `≈ 5–10`, `n.d.`). Il en tire une valeur basse, une médiane et une haute, avec un statut de
  preuve.
- `src/csai/nature.py` classe chaque montant selon la sorte d'argent, la périodicité et la durée d'un engagement (voir
  [Nature et horizon des montants](#nature-et-horizon-des-montants)).
- `src/csai/measures.py` calcule la part d'aller-retour, l'indice de recyclage de Finn, l'exposition de chaque
  vendeur, la concentration des acheteurs et les fourchettes de Monte-Carlo.
- `src/csai/debt.py` calcule la couche dette : totaux, emprunteurs, prêteurs, garanties, échéances.
- `src/csai/figures.py` et `src/csai/figmobile/` dessinent les figures à partir de `results/` et de `data/` ; aucun
  nombre n'y est tapé.
- `src/csai/i18n.yaml` réunit chaque texte français et anglais des figures, une clé par texte ; `src/csai/i18n.py`
  le lit (`tr(clé, langue)`). Ajouter une langue revient à ajouter une entrée sous chaque clé.
- `tools/grand_continent/` dessine les figures et lit les nombres du papier 2 pour *Le Grand Continent*, dont le texte vit dans un autre dépôt ([son README](tools/grand_continent/README.md)).
- `tools/sec_cash.py` refait `data/hyperscaler_cash.csv` à partir des données XBRL de la SEC gardées dans `data/sec/`.
- `tools/vendor_survival.py` refait `data/dependence/vendor_survival.csv` (trésorerie et carnet de commandes des vendeurs, comptés en mois) à partir du même `data/sec/`, plus trois dépôts lus à la main (Nebius, Nscale, segment des centres de données de Galaxy). Il refait aussi `data/dependence/backlog_allocation.csv`, la part du carnet de chaque vendeur que tient chaque client.
- `src/csai/dependence.py` et `src/csai/cascade.py` calculent le ratio de dépendance en temps et la cascade de
  défaut en argent ; `src/csai/figdependence.py` et `src/csai/figcascade.py` en dessinent les figures.
- `tools/cascade_finances.py` refait `data/cascade/finances.csv` (chiffre d'affaires, flux d'exploitation et liquidités
  des vendeurs) à partir du même `data/sec/`. Pour les vendeurs qui déposent ailleurs qu'à la SEC, il part de
  `data/cascade/finances_filed.csv`.

## Lire un montant

Les montants sont en milliards de dollars. Un montant annuel (`/yr`, `/an`) compte pour un an dans les résultats
principaux et pour cinq ans dans les tests de robustesse. La valeur basse ne garde que l'argent ferme (un plafond
compte zéro), la médiane est le chiffre que la source affiche, la haute prend chaque plafond au pied de la lettre. Un
montant marqué `≈` est une estimation dont la colonne `calculation_fr` donne le calcul et les hypothèses.

## Nature et horizon des montants

Une somme en dollars désigne parfois de l'argent déjà versé, parfois un contrat à honorer, parfois un chiffre lancé sur
une estrade. Le relevé les distingue. [`src/csai/nature.py`](src/csai/nature.py) lit le statut, le montant et la note
de calcul de chaque flux. Il applique des règles écrites dans son code, dans un ordre fixe, puis les surcharges
manuelles de [`data/flows_nature_overrides.csv`](data/flows_nature_overrides.csv). Chaque surcharge cite sa source et
les mots qui tranchent. Le résultat, [`results/tables/flows_nature.csv`](results/tables/flows_nature.csv), se refait
par `make results`.

- `amount_nature` vaut `paid`, `committed` ou `announced`. Un versement est un investissement clos, un achat passé ou
  livré, ou un achat annuel mesuré sur une période écoulée. Un engagement est un contrat signé, une promesse déposée
  auprès d'un régulateur, un bail ou une tranche à venir. Une annonce n'a pas de contrat derrière elle : discussions,
  lettre d'intention, protocole d'accord, objectif d'échelle, licence d'export, offre.
- `periodicity` vaut `one_off` (ponctuel), `yearly` (annuel) ou `both` (les deux).
- `horizon_years` donne la durée d'un engagement. `horizon_source` en donne l'origine : `published` quand une source
  publie la durée, `end_date` quand elle donne la date de fin, `default` pour les cinq ans de l'étude quand aucune ne
  les donne.

Parmi les flux en cours, en lecture médiane, un montant annuel compté un an, <!-- n:results/measures.json:amount_nature.by_nature_bn.paid|int -->905<!-- /n --> milliards de dollars sont versés,
<!-- n:results/measures.json:amount_nature.by_nature_bn.committed|int -->3 106<!-- /n --> milliards promis par contrat et <!-- n:results/measures.json:amount_nature.by_nature_bn.announced|int -->214<!-- /n --> milliards annoncés. Sur ces montants, <!-- n:results/measures.json:amount_nature.ceiling_bn|int -->731<!-- /n --> milliards reposent sur un
plafond (« jusqu'à »), <!-- n:results/measures.json:amount_nature.estimated_bn|int -->2 471<!-- /n --> milliards sur une estimation (« ≈ ») et <!-- n:results/measures.json:amount_nature.yearly_bn|int -->675<!-- /n --> milliards sur des flux annuels.
`results/measures.json` garde ces sommes sous la clé `amount_nature`.

Les mesures et la cascade lisent chaque durée publiée et chaque date de fin publiée. Une promesse sans durée ni
date de fin prend la convention de chaque calcul : cinq ans dans la cascade, trois, cinq ou huit dans les
mesures.

Les figures de montants (boucle, aller-retour, promesses, exposition, chaîne, ASML) partagent un code visuel, écrit
dans `src/csai/svg.py` (`nature_style`, `nature_bar`, `nature_band`) et `src/csai/figures.py` (`amount_label`,
`nature_legend`). Un aplat plein marque l'argent versé. Un aplat pâle bordé de la teinte marque la promesse sous
contrat. Un fond blanc bordé de la teinte marque un montant sans rien de ferme : une annonce ou la part d'une
promesse au-delà du minimum garanti, comme un plafond. Les étiquettes ajoutent « ≈ » quand les estimations font au
moins la moitié d'un montant, « jusqu'à » pour un plafond, « /an » pour un flux annuel et « sur 5 ans » pour la durée
d'un engagement. Aucun tireté ne marque ces nuances, car un tireté se lit comme une frontière et s'efface à
l'impression. Les scripts de figures du livre importent ces fonctions ou les recopient.

## Licences

- Code (`src/`, `tools/`, `Makefile`) : [BSD 3-Clause](LICENSE).
- Données, résultats et figures : [CC BY 4.0](LICENSE-DATA.md), au crédit de Warith Harchaoui, *L'argent de l'IA
  tourne-t-il en rond ?*, 2026.
- Les logos (`data/logos/`) restent les marques de leurs propriétaires ; l'origine et la licence de chaque fichier
  sont dans [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv), tirés de Wikimedia Commons ou du site de la
  société. Les drapeaux (`data/flags/`) sont dans le domaine
  public ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Les polices (`fonts/`) : Latin Modern, de la GUST e-foundry, sous la
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Citer

Voir [CITATION.cff](CITATION.cff), ou :

> Warith Harchaoui (2026). *L'argent de l'IA tourne-t-il en rond ?* Données et code, version 2.0.0.
> https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles

En BibTeX :

```bibtex
@misc{harchaoui2026argentia,
  author       = {Harchaoui, Warith},
  title        = {L'argent de l'{IA} tourne-t-il en rond~?},
  year         = {2026},
  month        = dec,
  version      = {2.0.0},
  howpublished = {\url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}},
  note         = {Données et code. Données CC BY 4.0, code BSD 3-Clause},
  language     = {french}
}
```

## Un flux manque ?

Ouvrez un ticket pour un [flux manquant](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) ou une [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), avec sa source, ou écrivez à Warith Harchaoui à [warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). [CONTRIBUTING.md](CONTRIBUTING.md#français) décrit ce qui rend un flux utilisable et ce qui se passe ensuite.
