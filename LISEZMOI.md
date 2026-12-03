# L'argent de l'IA tourne-t-il en rond ?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)

<p align="center"><a href="figures/boucle-fr.svg"><img src="figures/boucle-fr.png" width="100%" alt="La boucle de l'argent de l'IA est ouverte : les achats (en bleu) écrasent les participations des vendeurs (en orange) entre modèles, calcul et matériel"></a></p>

<p align="center"><em>La boucle de l'argent de l'IA est ouverte : les achats (en bleu, 3 136 milliards de dollars) écrasent les participations des vendeurs chez leurs clients (en orange). L'épaisseur est proportionnelle au montant. Flux par flux, sur la <a href="https://deraison.ai/blog/argent-ia-tourne-en-rond/qui-paie-qui">carte interactive</a>.</em></p>

Nvidia investit chez OpenAI, qui lui achète des puces : l'argent de l'IA tournerait-il en rond ? Ce dépôt réunit les
données, le code et les figures de l'étude qui le mesure, flux par flux, entre 80 entreprises qui fabriquent ou
achètent l'IA et les États qui les financent.

- Billet : [L'argent de l'IA tourne-t-il en rond ?](https://deraison.ai/blog/argent-ia-tourne-en-rond)
- Carte interactive : [Qui paie qui dans l'IA, à l'échelle du monde](https://deraison.ai/blog/argent-ia-tourne-en-rond/qui-paie-qui)
- Rapport technique (PDF) : [`report/l-argent-de-l-ia-tourne-t-il-en-rond.pdf`](report/l-argent-de-l-ia-tourne-t-il-en-rond.pdf)

## Pourquoi ce dépôt existe

Le billet [L'argent de l'IA tourne-t-il en rond ?](https://deraison.ai/blog/argent-ia-tourne-en-rond) donne la
réponse en mots simples ; le rapport technique
([PDF sur deraison.ai](https://deraison.ai/assets/pdf/l-argent-de-l-ia-tourne-t-il-en-rond.pdf),
[le même PDF ici](report/l-argent-de-l-ia-tourne-t-il-en-rond.pdf)) donne chaque nombre avec sa source, son statut de
preuve et sa méthode. Ce dépôt est ce sur quoi les deux reposent :

- **vérifier** : chaque nombre du billet et du rapport remonte à une ligne de table, à sa source et à son calcul, sans
  avoir à croire qui que ce soit sur parole ;
- **recalculer** : `make all` refait chaque résultat à partir des tables, et changer une hypothèse montre aussitôt ce
  qui bouge et ce qui ne bouge pas ;
- **réutiliser** : les tables sont libres d'usage sous licence CC BY 4.0, pour une thèse, un article, une rédaction ou
  un régulateur ;
- **compléter** : un flux qui manque, ou un montant publié depuis, peut être ajouté et toute l'étude recalculée.

## Ce que disent les données, en un paragraphe

Le relevé compte 552 flux d'argent entre entreprises, dont 471 en cours au 1er décembre 2026, et 142 flux entre des
États et ces entreprises. Chaque flux a sa source, sa date (au jour près quand une source la donne), son statut et son montant, ou la mention « non
publié ». Les participations des vendeurs chez leurs clients couvrent 6,4 % des 3 136 milliards de dollars d'achats
en cours : la boucle existe, mais elle est petite. L'essentiel repose sur les promesses de deux laboratoires d'IA,
OpenAI et Anthropic, et les loueurs de calcul du milieu empruntent pour construire. Le rapport donne chaque nombre
avec son statut de preuve : rapporté, estimé ou mesuré.

## Les tables

GitHub affiche chaque fichier CSV ci-dessous comme un tableau consultable, avec recherche : cliquez pour le parcourir.

| table | lignes | contenu |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | 552 | chaque flux entre deux entreprises : qui paie qui, achat ou investissement, montant, année, statut, source, calcul |
| [`data/flows_states.csv`](data/flows_states.csv) | 142 | chaque flux entre un État (ou un fonds public) et une entreprise |
| [`data/nodes.csv`](data/nodes.csv) | 80 | les entreprises : zone, couche (matériel, calcul, modèles, usages), valeur en Bourse et sa source |
| [`data/external_anchors.csv`](data/external_anchors.csv) | 159 | les nombres pris hors des flux (comptes déposés, revenus, émissions d'obligations), chacun avec sa source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | 206 | la dette liée à l'IA : obligations, prêts, véhicules de centres de données, garanties, avec la citation exacte de la source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | 203 | les tranches d'obligations, recopiées des fiches de prix et des avis d'émission |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | 38 | les prêteurs et leur type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | 24 | les échéanciers des comptes déposés |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | 7 | les capitaux levés en Bourse |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | 55 | flux de trésorerie d'exploitation et dépenses d'investissement d'Amazon, Alphabet, Microsoft, Meta et Oracle, trimestre par trimestre depuis 2024, d'après leurs comptes déposés à la SEC (refait par `tools/sec_cash.py` à partir des données XBRL gardées dans `data/sec/`) |

La description colonne par colonne est dans [DICTIONNAIRE.md](DICTIONNAIRE.md).

Les résultats calculés à partir de ces tables sont dans [`results/`](results/) : `measures.json` et `debt.json`
portent chaque nombre clé, `results/tables/` les tables que lisent les figures et le rapport (paires d'aller-retour,
exposition de chaque vendeur, flux entre couches et entre zones, dette par emprunteur et par prêteur, les 2 000
tirages de chaque scénario de Monte-Carlo).

## Les figures

[`figures/`](figures/) contient les dix figures de l'étude en français et en anglais, chacune en SVG, PDF et PNG, et
une version téléphone (360 de large, `-mobile`) des neuf figures du billet. `make figures` les redessine toutes à
partir des tables, avec le code de ce dépôt et aucune bibliothèque de figures extérieure : le SVG est écrit à la
main (`src/csai/svg.py`, `src/csai/figures.py`, `src/csai/figmobile/`), les logos sont posés à poids visuel égal,
mesurés sur leur encre (`src/csai/marks.py`), et rsvg-convert tire de chaque SVG un PDF et un PNG. Les logos servent
à nommer les entreprises, comme dans un journal.

| figure | fichier (français) |
|---|---|
| La boucle de l'argent de l'IA est ouverte | [`figures/boucle-fr.svg`](figures/boucle-fr.svg) |
| Ce que chaque aller-retour rend au vendeur | [`figures/aller-retour-fr.svg`](figures/aller-retour-fr.svg) |
| Les mesures de la boucle bougent peu d'une hypothèse à l'autre, la concentration beaucoup | [`figures/robustesse-fr.svg`](figures/robustesse-fr.svg) |
| Ce que les deux laboratoires promettent de payer chaque année, face à ce qu'ils encaissent | [`figures/promesses-fr.svg`](figures/promesses-fr.svg) |
| Qui porte les promesses des deux laboratoires, rapportées à sa propre valeur | [`figures/exposition-fr.svg`](figures/exposition-fr.svg) |
| L'argent public de l'IA entre par les deux extrémités de la chaîne | [`figures/etats-fr.svg`](figures/etats-fr.svg) |
| Deux bulles, deux chemins de la perte : où se place l'IA | [`figures/bulles-fr.svg`](figures/bulles-fr.svg) |
| Qui emprunte pour l'IA, combien, et auprès de qui | [`figures/dette-fr.svg`](figures/dette-fr.svg) |
| Si OpenAI cessait de payer : qui attend son argent et ce que chacun doit déjà | [`figures/chaine-fr.svg`](figures/chaine-fr.svg) |
| Ce que les géants du cloud encaissent et ce qu'ils dépensent pour bâtir | [`figures/tresorerie-fr.svg`](figures/tresorerie-fr.svg) |

## Tout recalculer

Les mesures, la couche dette et chaque nombre cité dans le rapport se recalculent à partir de `data/` avec le code de
`src/csai/`.

```bash
conda env create -f environment.yaml      # ou : pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make all                                  # results/, results/debt/ et report/gen/*/nombres.tex
make figures                              # chaque figure, en SVG, PDF et PNG (il faut rsvg-convert et les polices de fonts/)
make report                               # les deux rapports PDF (il faut TeX Live avec LuaLaTeX et biber)
make check                                # contrôles de cohérence de chaque table de data/
```

- `src/csai/amounts.py` lit les montants tels qu'ils sont écrits dans les tables (`13`, `≈ 41/yr`, `up to 40`,
  `at least 110`, `≈ 5–10`, `n.d.`) et en tire une valeur basse, médiane et haute avec un statut de preuve.
- `src/csai/measures.py` calcule la part d'aller-retour, l'indice de recyclage de Finn, l'exposition de chaque
  vendeur, la concentration des acheteurs et les fourchettes de Monte-Carlo.
- `src/csai/debt.py` calcule la couche dette : totaux, emprunteurs, prêteurs, garanties, échéances.
- `src/csai/figures.py` et `src/csai/figmobile/` dessinent les figures à partir de `results/` et de `data/` ; aucun
  nombre n'y est tapé.
- `tools/sec_cash.py` refait `data/hyperscaler_cash.csv` à partir des données XBRL de la SEC gardées dans `data/sec/`.
- `report/tools/gen_numbers.py` écrit chaque nombre du rapport comme une macro LaTeX : les chapitres ne tapent jamais
  un nombre qui vient des données.

## Lire un montant

Les montants sont en milliards de dollars. Un montant annuel (`/yr`, `/an`) compte pour un an dans les résultats
principaux et pour cinq ans dans les tests de robustesse. La valeur basse ne garde que l'argent ferme (un plafond
compte zéro), la médiane est le chiffre que la source affiche, la haute prend chaque plafond au pied de la lettre. Un
montant marqué `≈` est une estimation : la colonne `calculation_fr` dit comment il a été obtenu et sur quelles
hypothèses il repose.

## Licences

- Code (`src/`, `tools/`, `report/tools/`, `report/build.sh`, `Makefile`) : [BSD 3-Clause](LICENSE).
- Données, résultats, figures et rapport : [CC BY 4.0](LICENSE-DATA.md). Crédit : Warith Harchaoui, *L'argent de
  l'IA tourne-t-il en rond ?*, deraison.ai, 2026.
- Les logos (`data/logos/`) restent les marques de leurs propriétaires ; l'origine et la licence de chaque fichier
  sont dans [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv). Les drapeaux (`data/flags/`) sont dans le domaine
  public ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Les polices (`fonts/`) : Latin Modern, de la GUST e-foundry, sous la
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Citer

Voir [CITATION.cff](CITATION.cff), ou :

> Warith Harchaoui (2026). *L'argent de l'IA tourne-t-il en rond ?* deraison.ai.
> https://deraison.ai/blog/argent-ia-tourne-en-rond

En BibTeX :

```bibtex
@misc{harchaoui2026argentia,
  author       = {Harchaoui, Warith},
  title        = {L'argent de l'{IA} tourne-t-il en rond~?},
  year         = {2026},
  month        = dec,
  publisher    = {deraison.ai},
  howpublished = {\url{https://deraison.ai/blog/argent-ia-tourne-en-rond}},
  note         = {Rapport technique, données et code : \url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}. Données CC BY 4.0, code BSD 3-Clause},
  language     = {french}
}
```

## Un flux manque ?

Cette étude ne demande qu'à s'agrandir. Ouvrez un ticket pour un [flux manquant](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml)
ou une [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), avec sa source, ou écrivez à Warith Harchaoui à
[warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). Ce qui rend un flux utilisable, et la suite, sont dans
[CONTRIBUTING.md](CONTRIBUTING.md#français).
