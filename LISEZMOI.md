# L'argent de l'IA tourne-t-il en rond ?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)

<p align="center"><a href="figures/boucle-fr.svg"><img src="figures/boucle-fr.png" width="100%" alt="La boucle de l'argent de l'IA est ouverte : les achats (en bleu) écrasent les participations des vendeurs (en orange) entre modèles, calcul et matériel"></a></p>

<p align="center"><em>La boucle de l'argent de l'IA est ouverte : les achats (en bleu, 3 432 milliards de dollars) écrasent les participations des vendeurs chez leurs clients (en orange). L'épaisseur est proportionnelle au montant.</em></p>

Nvidia investit chez OpenAI, qui lui achète des puces : l'argent de l'IA tournerait-il en rond ? Ce dépôt réunit les
données, le code et les figures d'une étude qui mesure ce mouvement flux par flux. Elle suit 732 entreprises de 40
pays qui fabriquent ou achètent l'IA, ainsi que les États qui les financent.

## Pourquoi ce dépôt existe

Chaque nombre de l'étude vient avec sa source, son statut de preuve et sa méthode. Ce dépôt est ce sur quoi elle
repose :

- **vérifier** : chaque nombre remonte à une ligne de table, à sa source et à son calcul, sans
  avoir à croire qui que ce soit sur parole ;
- **recalculer** : `make all` refait chaque résultat à partir des tables ; changer une hypothèse montre aussitôt ce
  qui bouge et ce qui ne bouge pas ;
- **réutiliser** : les tables sont libres d'usage sous licence CC BY 4.0, pour une thèse, un article, une rédaction ou
  un régulateur ;
- **compléter** : un flux qui manque, ou un montant publié depuis, peut être ajouté et toute l'étude recalculée.

## Ce que disent les données, en un paragraphe

Le relevé compte 1 503 flux d'argent entre entreprises, dont 1 316 en cours au 20 décembre 2026. S'y ajoutent 371
flux entre des États et ces entreprises. Chaque flux a sa source, sa date (au jour près quand une source la donne),
son statut et son montant, à défaut la mention « non publié ». Les participations des vendeurs chez leurs clients
couvrent 5,9 % des 3 432 milliards de dollars d'achats en cours : la boucle existe, mais elle est petite. Deux
laboratoires d'IA, OpenAI et Anthropic, paient ou promettent à eux seuls 58 % de ces achats. Les loueurs de calcul
du milieu empruntent pour construire. La dette liée à l'IA atteint 1 079 milliards de dollars en lecture médiane.
Chaque nombre dit s'il est publié, estimé ou non communiqué.

## Le recensement

Jusqu'au 14 décembre 2026, l'étude suivait 80 entreprises. Un recensement fusionné le 15 décembre fait passer ce
nombre à 553, dans 29 pays. Le 19 décembre, les mêmes seuils s'appliquent à tous les pays. Chaque zone d'étude est
ensuite fouillée de nouveau, à la recherche des entreprises que le premier passage avait manquées. Chaque entreprise
laissée dehors a été réexaminée : le chiffre qui lui manquait a été cherché dans les dépôts, les présentations de
résultats et la presse du pays, ou estimé par une méthode écrite quand rien n'était publié. L'étude suit désormais
732 entreprises dans 16 zones d'étude et 40 pays. Les États-Unis en comptent 210, la Chine 130 (Hong Kong compris),
l'Europe 112, le Japon 69, Taïwan 69, la Corée du Sud 47, l'Inde 16, Israël 15, le Canada 14, le Golfe 12, Singapour
12, l'Asie du Sud-Est 9, l'Australie 8, l'Amérique latine 6 (le Brésil seul), la Russie 2 puis la Turquie 1. Aucune
entreprise ne passe le seuil en Afrique, en Nouvelle-Zélande ni en Asie centrale.

Une entreprise entre quand elle passe le seuil écrit de sa couche :

- **modèles** : elle entraîne ses propres modèles de fondation, en a publié un ou a levé au moins 100 millions de
  dollars ;
- **calcul** : au moins 100 MW de capacité d'IA annoncés, ou au moins 500 millions de dollars levés pour le calcul
  d'IA ; un colocataire compte quand une source nomme un locataire d'IA ;
- **matériel** : au moins 1 milliard de dollars de revenu ou de valeur, dont les centres de données d'IA font au
  moins 20 % du revenu ou 1 milliard.

Le siège décide du pays : un dépôt réglementaire d'abord, le lieu de fondation sinon. Chaque valeur a sa source et sa
date. Une valeur de plus de deux ans le signale. Après la fusion, un lecteur neuf a rouvert les sources de 25 flux
nouveaux tirés au hasard. Six d'entre eux portaient une erreur. Aucune ne touchait le sens d'un paiement. Les six
sont corrigées.

Le 19 décembre 2026, une vague de recherche a ajouté 275 flux entre entreprises, 39 lignes d'argent public et 17 de dette.
Chacune des 2 003 lignes que comptait alors le relevé est retournée à sa source première : le dépôt réglementaire (SEC,
cninfo, HKEXnews, EDINET, Companies House, bourses du Golfe), le texte officiel pour l'argent public, le dépôt de
l'émetteur pour la dette. Parmi elles, 699 reposaient déjà sur une telle source. Il a fallu en corriger 86, en retirer 3 (deux contredites par
un dépôt, un doublon), puis en faire passer 196 d'un article de presse au dépôt. Les 960 lignes qu'aucun dépôt ne
mentionne, surtout des estimations ou des contrats trop petits pour être déclarés, gardent leur source. Les dépôts qui
ne s'ouvrent que dans un navigateur (MOPS à Taïwan, KIND en Corée du Sud, Tadawul, MAYA à Tel-Aviv, SGXNet) y ont été
lus à un rythme humain. Pour 62, le dépôt est resté hors d'atteinte, surtout derrière DART en Corée du Sud, dont le
robots.txt interdit la visionneuse, ou derrière des registres qui demandent un compte.

Le 20 décembre, les cas que la recherche n'avait pas encore rouverts l'ont été : 36 entreprises ou flux en Chine, en
Corée du Sud, à Taïwan, en Europe, au Japon et aux États-Unis. Huit entreprises entrent, dont Cognition et Perplexity
dans les usages, parce qu'elles achètent du calcul et des modèles aux entreprises suivies. Les autres restent dehors,
chacune avec la recherche qui l'a écartée. DART bloquait 36 lignes. Elles ont été relues sans clé : par KIND dans un
navigateur, par les rapports que SK Telecom et KT déposent aussi à la SEC, par la recherche d'EDINET qui n'en demande
pas. Dix-neuf reposent désormais sur un dépôt, cinq y ont été corrigées. Un rachat payé en actions se compte une
seule fois, dans l'investissement que les actionnaires de la cible y avaient mis.

## Comment les données ont été réunies

L'étude relève chaque transfert d'argent connu entre les entreprises qu'elle suit : un achat, une prise de
participation, un prêt, une subvention. Chaque transfert est un **flux**, une ligne de tableau.

**D'où viennent les flux.** Pour chaque entreprise, la recherche a porté sur ses contrats, ses clients, ses
investisseurs et ses prêteurs, dans la langue de son pays. Les sources se classent par confiance. Viennent d'abord
les documents qu'une entreprise cotée remet au régulateur de sa bourse, car elle répond de ce qu'elle y écrit. Ces
régulateurs sont la SEC aux États-Unis, cninfo en Chine, EDINET au Japon, DART et KIND en Corée du Sud, MOPS à
Taïwan. Le communiqué de l'entreprise vient ensuite, puis la presse reconnue quand rien d'officiel n'existe. Un
chiffre lu dans la presse est ensuite cherché dans le document officiel, qui remplace l'article une fois trouvé. Un
client ou un sens de paiement nommé par un seul témoin fragile demande une seconde source, indépendante.

**Ce que dit un flux.** Chaque ligne nomme qui paie et qui est payé. Elle donne la nature du flux (achat ou
investissement), son statut (payé, signé, annoncé, en discussion, terminé), sa date, au jour près quand la source la
donne, avec l'adresse de la source. Le montant s'écrit comme la source l'écrit, car « jusqu'à 40 », « 4 par an » ou
« au moins 1 » ne pèsent pas pareil.

**Quand aucun montant n'est publié.** Une ligne dont le montant échappe à toute méthode garde « non communiqué » : le
lien existe, son montant reste inconnu. Quand une méthode raisonnable existe, le montant devient une estimation, tirée par exemple d'un prix unitaire multiplié par un volume, ou de la part d'un tour de table au prorata des investisseurs connus. La ligne écrit alors son calcul, donne une fourchette plutôt qu'un chiffre exact, avec `proof` = estimated et
`confidence` = low. Une estimation cède sa place dès qu'un chiffre publié paraît.

**Ne jamais compter deux fois le même argent.** L'argent qui circule à l'intérieur d'un groupe ne compte pas. Un prêt
d'une banque publique va dans la dette, sans figurer aussi dans les subventions. Un rachat payé en actions ne crée pas de flux
nouveau, car l'investissement des actionnaires dans la cible porte déjà cette valeur. L'argent va à l'entreprise qui
l'a reçu, pas à celle qui l'a rachetée plus tard.

**L'argent public et la dette.** Deux tableaux à part complètent les flux entre entreprises. L'un relève l'argent
des États et des fonds publics, lu dans les textes officiels. L'autre relève la dette liée à l'IA (obligations,
prêts, garanties, loyers promis), avec la phrase de la source recopiée mot pour mot.

**Relire.** Après chaque vague de recherche, chaque ligne est rouverte face à sa source première. Un relecteur qui ne
les a pas écrites tire des flux au hasard pour mesurer le taux d'erreur. `make check` vérifie enfin que chaque
entreprise citée existe, que chaque montant écrit correspond aux nombres rangés à côté, que chaque ligne a une source
et une date.

**Limites.** Faute de montant publié pour une moitié environ des flux, les mesures donnent des fourchettes. Les
tirages de Monte Carlo comptent ces montants pour zéro dans une lecture. Dans l'autre, chacun prend le montant publié
d'un flux semblable, de même nature entre les mêmes couches. Les entreprises américaines publient davantage : leurs
flux reposent plus souvent sur un document officiel. Certains registres restent fermés sans compte ou sans clé, comme
DART en Corée du Sud ou une partie d'EDINET au Japon. Leurs chiffres passent par d'autres voies, notées flux par
flux. L'étude ne voit que l'argent qui a laissé une trace publique.

## Les tables

GitHub affiche chaque fichier CSV ci-dessous comme un tableau consultable, avec recherche : cliquez pour le parcourir.

| table | lignes | contenu |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | 1 503 | chaque flux entre deux entreprises : qui paie qui, achat ou investissement, montant, année, statut, source, calcul |
| [`data/flows_states.csv`](data/flows_states.csv) | 371 | chaque flux entre un État (ou un fonds public) et une entreprise |
| [`data/nodes.csv`](data/nodes.csv) | 732 | les entreprises : zone d'étude, pays, couche (matériel, calcul, modèles, usages), valeur et sa source |
| [`data/external_anchors.csv`](data/external_anchors.csv) | 174 | les nombres pris hors des flux (comptes déposés, revenus, émissions d'obligations), chacun avec sa source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | 403 | la dette liée à l'IA : obligations, prêts, véhicules de centres de données, garanties, avec la citation exacte de la source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | 203 | les tranches d'obligations, recopiées des fiches de prix et des avis d'émission |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | 78 | les prêteurs et leur type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | 24 | les échéanciers des comptes déposés |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | 7 | les capitaux levés en Bourse |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | 55 | flux de trésorerie d'exploitation et dépenses d'investissement d'Amazon, Alphabet, Microsoft, Meta et Oracle, trimestre par trimestre depuis 2024, d'après leurs comptes déposés à la SEC (refait par `tools/sec_cash.py` à partir des données XBRL gardées dans `data/sec/`) |

La description colonne par colonne est dans [DICTIONNAIRE.md](DICTIONNAIRE.md).

Les résultats calculés à partir de ces tables sont dans [`results/`](results/) : `measures.json` et `debt.json`
portent chaque nombre clé, `results/tables/` les tables que lisent les figures (paires d'aller-retour,
exposition de chaque vendeur, flux entre couches et entre zones, dette par emprunteur et par prêteur, les 2 000
tirages de chaque scénario de Monte-Carlo).

## Les figures

[`figures/`](figures/) contient les onze figures de l'étude en français et en anglais, chacune en SVG, PDF et PNG.
Neuf d'entre elles ont aussi une version téléphone de 360 de large (`-mobile`). `make figures` les redessine à partir
des tables avec le seul code de ce dépôt, sans bibliothèque de figures extérieure. Le SVG est écrit à la main
(`src/csai/svg.py`, `src/csai/figures.py`, `src/csai/figmobile/`). Les logos sont posés à poids visuel égal, mesuré
sur leur encre (`src/csai/marks.py`), puis rsvg-convert tire de chaque SVG un PDF et un PNG. Comme dans un journal,
un logo nomme l'entreprise.

| figure | fichier (français) |
|---|---|
| La boucle de l'argent de l'IA est ouverte | [`figures/boucle-fr.svg`](figures/boucle-fr.svg) |
| Ce que chaque aller-retour rend au vendeur | [`figures/aller-retour-fr.svg`](figures/aller-retour-fr.svg) |
| Les mesures de la boucle bougent peu d'une hypothèse à l'autre, la concentration beaucoup | [`figures/robustesse-fr.svg`](figures/robustesse-fr.svg) |
| Ce que les deux laboratoires promettent de payer chaque année, face à ce qu'ils encaissent | [`figures/promesses-fr.svg`](figures/promesses-fr.svg) |
| Qui porte les promesses des deux laboratoires, rapportées à sa propre valeur | [`figures/exposition-fr.svg`](figures/exposition-fr.svg) |
| L'argent public de l'IA entre par les deux extrémités de la chaîne | [`figures/etats-fr.svg`](figures/etats-fr.svg) |
| Deux bulles, deux chemins de la perte : où se place l'IA | [`figures/bulles-fr.svg`](figures/bulles-fr.svg) |
| Qui emprunte pour l'IA, combien et auprès de qui | [`figures/dette-fr.svg`](figures/dette-fr.svg) |
| Si OpenAI cessait de payer : qui attend son argent et ce que chacun doit déjà | [`figures/chaine-fr.svg`](figures/chaine-fr.svg) |
| Ce que les géants du cloud encaissent et ce qu'ils dépensent pour bâtir | [`figures/tresorerie-fr.svg`](figures/tresorerie-fr.svg) |
| Toutes les puces avancées passent par ASML, peu de leur argent | [`figures/asml-fr.svg`](figures/asml-fr.svg) |

## Le ratio de dépendance, en temps

Pour chaque relation d'achat en cours, dans les deux sens, [`src/csai/dependence.py`](src/csai/dependence.py)
calcule le ratio de dépendance T_rétablissement / T_survie. Le numérateur mesure le délai dont le dépendant a besoin pour
retrouver le service sans aide du détenteur. Le dénominateur mesure combien de jours son activité se poursuit après
la décision de coupure. Les deux durées sont en jours et viennent de la littérature des chaînes d'approvisionnement
(Simchi-Levi, 2014 et 2020 ; ISO 22301). Aucun agrégat n'est exprimé ni pondéré en dollars. La chaîne compte treize étapes, des
matériaux et de la lithographie jusqu'aux applications. Les durées sourcées sont
dans [`data/dependence/`](data/dependence/), les résultats dans `results/dependence/`, les deux figures dans
`figures/dependence/`. Lancer `make dependence`.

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
graphiques dans `figures/cascade/`. Lancer `make cascade` pour la recalculer.

## Tout recalculer

Les mesures et la couche dette se recalculent à partir de `data/` avec le code de
`src/csai/`.

```bash
conda env create -f environment.yaml      # ou : pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make all                                  # results/ et results/debt/
make figures                              # chaque figure, en SVG, PDF et PNG (il faut rsvg-convert et les polices de fonts/)
make check                                # contrôles de cohérence de chaque table de data/
make dependence                           # le ratio de dépendance en temps : results/dependence/ et ses figures
make cascade                              # la cascade de défaut en argent : results/cascade/ et ses figures
make test                                 # tests de csai.nature ; chaque fichier de results/ contre son empreinte publiée
```

- `src/csai/amounts.py` lit les montants tels que les tables les écrivent (`13`, `≈ 41/yr`, `up to 40`,
  `at least 110`, `≈ 5–10`, `n.d.`). Il en tire une valeur basse, une médiane et une haute, avec un statut de
  preuve.
- `src/csai/nature.py` dit de quelle sorte d'argent relève chaque montant, sa périodicité et la durée d'un engagement
  (voir [Nature et horizon des montants](#nature-et-horizon-des-montants)).
- `src/csai/measures.py` calcule la part d'aller-retour, l'indice de recyclage de Finn, l'exposition de chaque
  vendeur, la concentration des acheteurs et les fourchettes de Monte-Carlo.
- `src/csai/debt.py` calcule la couche dette : totaux, emprunteurs, prêteurs, garanties, échéances.
- `src/csai/figures.py` et `src/csai/figmobile/` dessinent les figures à partir de `results/` et de `data/` ; aucun
  nombre n'y est tapé.
- `src/csai/i18n.yaml` réunit chaque texte français et anglais des figures, une clé par texte ; `src/csai/i18n.py`
  le lit (`tr(clé, langue)`). Ajouter une langue revient à ajouter une entrée sous chaque clé.
- `tools/sec_cash.py` refait `data/hyperscaler_cash.csv` à partir des données XBRL de la SEC gardées dans `data/sec/`.
- `tools/vendor_survival.py` refait `data/dependence/vendor_survival.csv`, trésorerie et carnet de huit vendeurs en mois, à partir du même `data/sec/` ; il refait aussi `data/dependence/backlog_allocation.csv`, la part du carnet de chaque vendeur que tient chaque client.
- `src/csai/dependence.py` et `src/csai/cascade.py` calculent le ratio de dépendance en temps et la cascade de
  défaut en argent ; `src/csai/figdependence.py` et `src/csai/figcascade.py` en dessinent les figures.
- `tools/cascade_finances.py` refait `data/cascade/finances.csv`, chiffre d'affaires, flux d'exploitation et
  liquidités des vendeurs, à partir du même `data/sec/` et de `data/cascade/finances_filed.csv` pour les vendeurs qui
  déposent ailleurs.

## Lire un montant

Les montants sont en milliards de dollars. Un montant annuel (`/yr`, `/an`) compte pour un an dans les résultats
principaux et pour cinq ans dans les tests de robustesse. La valeur basse ne garde que l'argent ferme (un plafond
compte zéro), la médiane est le chiffre que la source affiche, la haute prend chaque plafond au pied de la lettre. Un
montant marqué `≈` est une estimation : la colonne `calculation_fr` dit comment il a été obtenu et sur quelles
hypothèses il repose.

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

Parmi les flux en cours, en lecture médiane, un montant annuel compté un an, 634 milliards de dollars sont versés,
2 773 milliards promis par contrat et 218 milliards annoncés. Sur ces montants, 545 milliards reposent sur un
plafond (« jusqu'à »), 2 061 milliards sur une estimation (« ≈ ») et 381 milliards sur des flux annuels.
`results/measures.json` garde ces sommes sous la clé `amount_nature`.

Depuis le 14 décembre 2026, les mesures et la cascade lisent chaque durée publiée et chaque date de fin publiée. Une
promesse sans l'une ni l'autre retombe sur leur convention : cinq ans dans la cascade, trois, cinq ou huit dans les
mesures. Avant cette date, elles ne lisaient une durée que si une note l'écrivait « over 5 years » ou « 10-year ».
Vingt achats en cours à montant ponctuel y ont gagné un horizon, si bien que la part d'aller-retour sur une année est passée de 16,6 % à
15,0 %. Le recensement fusionné le 15 décembre 2026 l'a ensuite portée à 14,1 %.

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
- Données, résultats et figures : [CC BY 4.0](LICENSE-DATA.md). Crédit : Warith Harchaoui, *L'argent de l'IA
  tourne-t-il en rond ?*, 2026.
- Les logos (`data/logos/`) restent les marques de leurs propriétaires ; l'origine et la licence de chaque fichier
  sont dans [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv), tirés de Wikimedia Commons ou du site de la
  société. Les drapeaux (`data/flags/`) sont dans le domaine
  public ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Les polices (`fonts/`) : Latin Modern, de la GUST e-foundry, sous la
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Citer

Voir [CITATION.cff](CITATION.cff), ou :

> Warith Harchaoui (2026). *L'argent de l'IA tourne-t-il en rond ?* Données et code.
> https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles

En BibTeX :

```bibtex
@misc{harchaoui2026argentia,
  author       = {Harchaoui, Warith},
  title        = {L'argent de l'{IA} tourne-t-il en rond~?},
  year         = {2026},
  month        = dec,
  howpublished = {\url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}},
  note         = {Données et code. Données CC BY 4.0, code BSD 3-Clause},
  language     = {french}
}
```

## Un flux manque ?

L'étude ne demande qu'à s'agrandir. Ouvrez un ticket pour un [flux manquant](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml)
ou une [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), avec sa source, ou écrivez à Warith Harchaoui à
[warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). Ce qui rend un flux utilisable et ce qui se passe ensuite sont dans
[CONTRIBUTING.md](CONTRIBUTING.md#français).
