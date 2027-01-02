# Méthode

[🇫🇷 METHODE.md](METHODE.md) · [🇬🇧 METHODS.md](METHODS.md)

Pour chaque mesure de l'étude, cette note donne la formule, les hypothèses et un exemple chiffré sur des lignes
réelles de `data/`. Elle décrit ensuite comment les données ont été réunies. Les définitions viennent du code de
`src/csai/`, qui fait foi quand les deux divergent. [REGLES.md](REGLES.md) donne les règles de comptage, qui
décident de ce qui devient une ligne. Les tables reflètent la mise à jour du recensement du 28 décembre 2026.

## Les mots de la note

- Un **flux** est un transfert d'argent connu entre deux entreprises, une ligne de
  [`data/flows_companies.csv`](data/flows_companies.csv). Le payeur est dans `source`, le payé dans `target`.
- Sa **nature** (`kind`) vaut `purchase` (le payeur achète des biens ou des services) ou `investment` (l'argent
  entre au capital du payé).
- Un flux est **en cours** quand son statut vaut `active`, `reduced` ou `announced`. Chaque mesure de cette note
  ne lit que les flux en cours.
- Chaque montant a trois **lectures**. La lecture **basse** ne garde que l'argent ferme : un plafond (« jusqu'à
  40 ») y compte zéro. La lecture **médiane** prend le chiffre que la source affiche. La lecture **haute** prend
  chaque plafond au pied de la lettre.
- Le **statut de preuve** (`proof`) d'un montant vaut `reported` (publié par une entreprise, un régulateur ou la
  presse, recopié tel quel), `estimated` (calculé à partir de quantités publiées, écrit « ≈ ») ou `undisclosed` (le
  flux existe, son montant n'est pas publié, écrit `n.d.`).
- L'**horizon** H dit pour combien d'années compte un montant annuel. Sous **H1**, un contrat de « 4 par an » compte
  4. Sous **H5**, il compte 20. Un montant ponctuel compte en entier sous les deux.

[`src/csai/amounts.py`](src/csai/amounts.py) tire ces nombres de chaque montant écrit. `13` donne 13 aux trois
lectures. `up to 40` donne 0, 40 et 40. `≈ 5–10` donne 5, 7,5 et 10, avec le statut `estimated`. `at least 110`
donne 110 aux trois lectures, puisque rien ne documente davantage.

## L'exemple chiffré

Trois entreprises servent d'exemple aux mesures d'argent : Nvidia (puces), OpenAI (modèles) et CoreWeave (calcul).
Huit flux en cours les relient dans `data/`, lus en lecture médiane.

| flux | payeur | payé | nature | montant écrit | valeur médiane, H1 (Md$) |
|---|---|---|---|---|---|
| C175 | OpenAI | Nvidia | achat | ≈ 200–250 | 225 |
| C185 | OpenAI | CoreWeave | achat | jusqu'à ≈ 22,4 | 22,4 |
| C167 | CoreWeave | Nvidia | achat | ≈ 13–18 | 15,5 |
| C012 | Nvidia | CoreWeave | achat | 6,3 | 6,3 |
| C016 | Nvidia | OpenAI | achat | ≈ 0,096–0,14/an | 0,118 |
| C017 | Nvidia | OpenAI | investissement | 30 | 30 |
| C013 | Nvidia | CoreWeave | investissement | ≈ 2,35 | 2,35 |
| C186 | OpenAI | CoreWeave | investissement | 0,35 | 0,35 |

Les achats entre les trois somment à 269,32 milliards de dollars sous H1, les investissements à 32,70 milliards.
Les nombres qui suivent sortent des fonctions de l'étude appliquées à ces huit lignes seules. Sur le réseau entier,
les mêmes formules donnent les résultats phares de `results/measures.json`.

## La part d'aller-retour

**Question.** Quelle part de ce qu'un vendeur vend revient d'un argent qu'il a lui-même investi chez son client ?

**Formule.** Pour chaque paire ordonnée d'entreprises (a, b), I[a, b] est ce que a a investi chez b, P[b, a] ce
que b a payé à a en achats. L'aller-retour de la paire est la plus petite des deux sommes.

```text
aller_retour(a, b) = min( I[a, b], P[b, a] )
part d'aller-retour = somme sur toutes les paires de aller_retour(a, b) / somme de tous les achats en cours
```

Le **dénominateur** est la somme de tous les achats en cours du relevé à la lecture choisie, par tous les
acheteurs, pas les seuls achats des paires (`roundtrip_share_of_purchases` dans `results/measures.json`). Le même
numérateur rapporté à tous les investissements en cours donne `roundtrip_share_of_investments`. Plusieurs flux
entre les deux mêmes entreprises se somment avant le minimum. Un montant non communiqué compte zéro. La part se
donne sous H1 et sous H5, aux lectures basse, médiane et haute (`deterministic` dans `measures.json`).

**Hypothèse.** Chaque dollar investi revient en entier quand l'investi achète à son investisseur. La borne par paire
est donc une lecture haute de l'aller-retour. La lecture de Leontief, plus bas, dépense le dollar investi comme le
reste de l'argent de l'investi, ce qui donne un chiffre plus faible.

**Exemple.** Nvidia a investi 30 chez OpenAI (C017) pendant qu'OpenAI lui achète 225 (C175) : l'aller-retour vaut
min(30, 225) = 30. Nvidia a investi 2,35 chez CoreWeave (C013), qui lui achète 15,5 (C167), d'où un aller-retour de
2,35. OpenAI a investi 0,35 chez CoreWeave (C186), qui ne lui achète rien, d'où un aller-retour nul. Sur les trois
entreprises, 32,35 / 269,32 = 12,0 % sous H1. Sous H5, le flux annuel C016 compte 0,59 au lieu de 0,118 ; les achats
montent à 269,79 et la part reste à 12,0 %.

**Deux variantes.** Une lecture **annuelle** étale chaque promesse d'achat sur sa durée, celle que publie la source
ou celle qui mène à une date de fin publiée (lue par `csai.nature`), à défaut 3, 5 ou 8 ans. Les participations
gardent leur montant entier (`roundtrip_variants.yearly`). Une lecture **avec garantie** ajoute à l'investissement
de Nvidia chez OpenAI la garantie que Nvidia donne aux baux d'OpenAI (ligne de dette D086). Les paires du réseau
entier sont listées dans `results/tables/roundtrip_pairs.csv`.

**Sur les seuls montants publiés.** Des 2 457 flux en cours, 300 portent un montant publié (`reported`), 2 104 un
montant estimé, 53 aucun montant. Une variante recalcule la part en comptant zéro pour chaque montant estimé ou non
communiqué, des deux côtés de la borne (`results/tables/roundtrip_published_only.csv`). Restent 174 achats et 115
participations, celles des fonds mises à part. En lecture médiane sous H1, l'aller-retour publié vaut 137,3
milliards de dollars. Amazon chez OpenAI en fournit 50, Google et Amazon chez Anthropic 40 et 33. Rapporté aux 1
399,6 milliards d'achats publiés, il fait 9,8 %. Rapporté à tous les achats, estimations comprises, il fait 3,7 %,
contre 5,6 % sur tous les montants. Les paires de Nvidia et de Microsoft avec OpenAI disparaissent, car les achats
d'OpenAI chez elles sont tous estimés. Les tirages de Monte-Carlo, plus bas, tirent chaque fourchette entre ses
bornes, puis multiplient chacune des 2 104 estimations par un facteur log-normal. La part y va de 4,0 % à 5,6 % sous
`H1_zero`, avec une médiane de 4,8 %.

## L'indice de recyclage de Finn

**Question.** Quelle part de tout l'argent qui traverse le réseau y tourne en boucle ?

**Formule** (Finn 1976 ; Ulanowicz 1986). F[j, k] est l'argent que j paie à k. Le débit de l'entreprise j vaut
T_j = max(entrées_j, sorties_j). Le monde extérieur comble l'écart entre les deux côtés. Les clients finaux, les
marchés et les prêteurs apportent de l'argent, les profits et les salaires en retirent.

```text
Q[j, k] = F[j, k] / T_j              part du débit de j transmise à k
N       = (I - Q)^-1                 tous les chemins, de toutes les longueurs
r_j     = (N[j, j] - 1) / N[j, j]    part d'un dollar sorti de j qui revient un jour à j
FCI     = somme_j T_j r_j / somme_j T_j
```

L'indice se calcule sur tout l'argent (achats et investissements, `fci_all_money`) puis sur les seuls achats
(`fci_purchases_only`). Une entreprise sans débit sort avant l'inversion. Une boucle fermée, deux entreprises qui se
paient la même somme sans rien d'autre en entrée ni en sortie, compte à sa limite de 1.

**Exemple.** Sur tout l'argent, les débits valent 31,4 pour CoreWeave, 240,5 pour Nvidia, 247,75 pour OpenAI. Les
parts de retour r_j valent 2,6 %, 13,7 % et 12,2 %. Pondérées par le débit, elles donnent un indice de 12,3 %. Sur
les seuls achats, la boucle tombe à 0,8 %, car les achats qui redescendent la chaîne sont petits : 0,118 de Nvidia à
OpenAI (C016) et 6,3 de Nvidia à CoreWeave (C012).

## La lecture de Leontief

**Question.** Sur chaque dollar qu'un vendeur encaisse, quelle part a été payée, par n'importe quel chemin, avec de
l'argent qu'il avait lui-même investi ?

**Formule** (Leontief 1936). La production de l'entreprise i est son débit d'achats, T_i = max(ventes_i,
achats_i). Le coefficient technique A[j, i] = P[i, j] / T_i mesure ce que i achète à j par dollar de son débit.
L'argent qui entre chez i hors des achats du réseau vaut e_i = T_i − ventes_i (clients finaux, investisseurs,
prêteurs, sa propre trésorerie).

```text
L        = (I - A)^-1                       (L - I)[j, i] : ventes de j, par tous les chemins, par dollar entré chez i
phi[k,i] = I[k, i] / max(e_i, somme_k I[k, i]) part de l'argent entré chez i qui vient des fonds propres de k
retour_k = somme_i phi[k, i] * e_i * (L - I)[k, i]
part d'aller-retour de Leontief = somme_k retour_k / somme de tous les achats
multiplicateur                  = somme de tous les achats / somme_i e_i
```

Le N de Finn sur les achats est la transposée de L.
Finn en lit la diagonale, la lecture de Leontief les colonnes. `results/tables/leontief_sellers_H1.csv` donne une ligne par vendeur qui vend, en lecture médiane sous H1 : `sales_bn` (ses ventes dans le réseau), `own_money_back_bn` (retour_k) et `share` (retour_k sur les ventes).

**Hypothèse.** L'argent est fongible. Les fonds propres que Nvidia met chez OpenAI se dépensent comme chaque autre
dollar d'OpenAI, si bien qu'une partie seulement revient à Nvidia.

**Exemple.** OpenAI ne vend presque rien entre les trois entreprises (0,118). Sur ses 247,4 de débit, 247,28 entrent
donc de l'extérieur. Les 30 de Nvidia en font 30 / 247,28 = 12,1 %. Chaque dollar entré chez OpenAI devient 0,973
de ventes pour Nvidia par tous les chemins, 0,909 directement (225 / 247,4), le reste par CoreWeave. L'argent qui
revient à Nvidia vaut donc 30 × 0,973 = 29,2. Dans l'exemple, rien n'entre chez CoreWeave de l'extérieur (e = 0) :
les 2,35 de Nvidia chez CoreWeave ne lui rapportent rien. La part d'aller-retour de Leontief vaut
29,2 / 269,32 = 10,8 %, contre 12,0 % pour la borne par paire. Le multiplicateur vaut 269,32 / 247,28 = 1,09.

## Les tirages de Monte-Carlo

**Question.** De combien bougent les mesures quand chaque montant prend une autre valeur plausible ?

**Méthode** (`Sampler` dans [`src/csai/measures.py`](src/csai/measures.py)). Chaque tirage donne une valeur à
chaque flux en cours, en trois étapes, puis recalcule les mesures.

1. Un plafond, une fourchette, un montant mixte ou partiel dont la lecture haute dépasse la basse se tire au hasard, de
   façon uniforme, entre sa lecture basse et sa lecture haute. Tout autre montant garde sa valeur médiane : un montant
   publié exact ne bouge pas, ni un minimum écrit « au moins ».
2. Un montant estimé est multiplié par un facteur log-normal de médiane 1, de σ = ln 2 / 1,645. Neuf tirages sur
   dix tombent entre la moitié et le double de l'estimation.
3. Un montant non communiqué vaut zéro dans le réglage `zero`. Dans le réglage `impute`, il prend la valeur tirée
   d'un flux publié choisi au hasard parmi les flux de même nature entre les deux mêmes couches (au moins trois,
   sinon tous les flux publiés de même nature). Une valeur imputée dans un tirage ne nourrit jamais un autre flux du
   même tirage.

Quatre réglages croisent les deux horizons avec les deux traitements : `H1_zero`, `H1_impute`, `H5_zero`,
`H5_impute`. Chacun compte 2 000 tirages à graine fixe, si bien que deux exécutions écrivent les mêmes fichiers.
Les tirages sont dans `results/tables/montecarlo_H{1,5}_{impute,zero}.csv`, un tirage par ligne. `measures.json`
garde le 5e centile, la médiane puis le 95e centile de chaque mesure sous `montecarlo`.

**Exemple.** C017 (Nvidia → OpenAI, 30, publié) reste à 30 dans chaque tirage. C175 (OpenAI → Nvidia, ≈ 200–250) se
tire d'abord uniformément entre 200 et 250, puis reçoit le facteur log-normal : il tombe entre 110 et 450 dans neuf
tirages sur dix. C185 (OpenAI → CoreWeave, jusqu'à ≈ 22,4) se tire d'abord uniformément
entre 0 et 22,4, puis reçoit le facteur log-normal, puisqu'il est à la fois un plafond et une estimation. Hors des
trois entreprises, C1006 (Nvidia → Victory Giant, `n.d.`) compte zéro sous `zero`. Sous `impute`, il emprunte la
valeur d'un achat publié d'une entreprise de matériel à une autre.

## La dépendance dans le temps

**Question.** Si un fournisseur ou un client disparaissait, combien de temps l'entreprise mettrait-elle à s'en
remettre, face au temps pendant lequel elle tient ?

**Formule** ([`src/csai/dependence.py`](src/csai/dependence.py)). Chaque achat en cours se lit dans les deux sens,
la dépendance de l'acheteur envers son vendeur puis celle du vendeur envers son client.

```text
ratio de dépendance = T_rétablissement / T_survie      tous deux en jours, du côté du dépendant
```

T_rétablissement est le délai dont le dépendant a besoin pour retrouver le service par ses propres moyens, sans
compter sur le retour du détenteur. T_survie est le temps pendant lequel son activité se poursuit après la décision
de coupure, jamais moins d'un jour. Les durées viennent de la littérature des chaînes d'approvisionnement
(Simchi-Levi, Schmidt et Wei, 2014 ; D. et E. Simchi-Levi, 2020 ; ISO 22301:2019). Chacune est une ligne sourcée de
[`data/dependence/`](data/dependence/), fixée par l'étape du détenteur dans la chaîne (treize étapes, des matériaux
et de la lithographie jusqu'aux applications). T_rétablissement se tire 2 000 fois selon une loi triangulaire sur
ses valeurs basse, médiane et haute. T_survie se tire selon une loi log-uniforme entre ses valeurs basse et haute.
Le résultat est le ratio médian, lu par son ordre de grandeur. Sous 1, le dépendant se rétablit avant d'être à
sec. Aucun agrégat de ce module n'est exprimé ni pondéré en dollars.

Un acheteur qui achète déjà la même étape à un autre vendeur du relevé y reporte ses volumes (ligne R11, 30 à 180
jours) au lieu de bâtir une source neuve. Le T_survie d'un vendeur vient de ses comptes déposés à la SEC quand ils le
permettent (`vendor_survival.csv` : trésorerie en mois de dépenses, puis trésorerie plus le carnet de commandes que
tiennent ses autres clients). Sinon, il vient du nombre de ses autres clients (lignes V01 à V03).

**Exemple**, trois entreprises autour de TSMC.

- Alchip, envers TSMC, n'achète de tranches de pointe à aucune autre fonderie du relevé. Son T_rétablissement est le
  délai pour en obtenir d'une usine neuve (ligne R07, 1 095, 1 640 et 2 190 jours, ancrés sur l'usine de TSMC en
  Arizona). Son T_survie est le stock de puces en cours de fabrication (ligne S08 : 60 à 180 jours, environ 104 jours
  au milieu de la loi log-uniforme). Le ratio tourne autour de 1 640 / 104 ≈ 16, ordre de grandeur 1.
- AMD, envers TSMC, achète déjà à d'autres fonderies du relevé. Son T_rétablissement suit donc la ligne R11 (30, 60
  et 180 jours). Le ratio tombe vers 0,8, sous 1.
- TSMC, envers Alchip, du côté du vendeur, a beaucoup d'autres clients (ligne V03 : 365 à 1 825 jours de survie)
  et remplace la demande perdue en 90 à 365 jours. Le ratio tourne autour de 0,24.

`results/dependence/ratios_by_relation.csv` donne la médiane tirée pour chaque relation. Le test de résistance
coupe plusieurs liens à la fois dans quatre scénarios (OpenAI cesse de payer, TSMC s'arrête, licence d'ASML
refusée, cloud américain coupé pour les clients européens). Il tire ensuite de nouveau, avec les fournisseurs ou
les clients de rechange qui restent. `make dependence` le recalcule.

## La cascade de défauts

**Question.** Si un laboratoire d'IA cessait de payer les achats qu'il a promis, quels vendeurs tomberaient à leur
tour ? Combien de dette ferait défaut ?

**Scénarios.** OpenAI cesse de payer, Anthropic cesse de payer, les deux cessent, ou OpenAI ne paie que la moitié.
Chaque scénario tourne sur un horizon d'un ou de deux ans, avec trois niveaux de refinancement : le marché renouvelle
100 %, 50 % ou 0 % du principal qui arrive à échéance. Chaque combinaison compte 1 000 tirages à graine fixe.

**Tours** ([`src/csai/cascade.py`](src/csai/cascade.py)). À chaque tour, chaque vendeur perd la valeur annuelle des
promesses des entreprises qui ne paient plus. Une promesse ponctuelle s'étale sur sa durée publiée ou jusqu'à sa date
de fin publiée, à défaut sur cinq ans (tirés entre trois et sept). Chaque vendeur touché passe le test. Un vendeur
qui tombe cesse de payer ses propres fournisseurs, dont les pertes ouvrent le tour suivant. La cascade s'arrête
quand un tour n'apporte aucun défaut nouveau. Un défaut n'est imputé au choc que si le même tirage, sans le choc et
avec toutes les échéances refinancées, ne tombe pas.

**Test sur comptes déposés.** Un vendeur dont les comptes sont dans
[`data/cascade/finances.csv`](data/cascade/finances.csv) tombe quand sa couverture passe sous zéro, sur un horizon
de h années, chaque montant en milliards de dollars.

```text
couverture = liquidités + h * k * FTE                trésorerie et titres liquides, plus le flux d'exploitation récurrent
             - h * m * perte_actuelle_nette          la marge des ventes qu'il perd aujourd'hui
             - h * s * achats_fermes * (1 - annul)   les achats promis à ses fournisseurs pour servir les acheteurs défaillants
             - échu(h) * (1 - refi)                  le principal échu que le marché ne refinance pas
             - garanties                             ce qu'il paie au titre d'une garantie d'un emprunteur défaillant
             + levée * valeur * refi                 l'argent neuf qu'un marché ouvert lui prête ou lui apporte en actions
             + avances * (1 - part)                  les paiements anticipés annoncés pour le trimestre suivant, par les acheteurs qui paient encore
```

FTE est le flux de trésorerie d'exploitation des quatre derniers trimestres, dont une part k comprise entre 50 % et
100 % se répète. La marge m vaut FTE sur chiffre d'affaires, bornée entre 10 % et 90 %. Les ventes perdues
aujourd'hui viennent du carnet déposé par le vendeur et réparti client par client quand il existe
(`backlog_allocation.csv`), sinon d'une part des promesses perdues tirée entre 0 et 50 %. La part s est la fraction
des promesses reçues par le vendeur que tenaient les acheteurs défaillants. `échu(h)` lit l'échéancier que
l'entreprise a déposé, à défaut ses instruments de dette comptés, étalés entre leur première et leur dernière
échéance. Ces comptes viennent de la SEC pour la plupart des vendeurs. Al Moammar (Tadawul), Larsen & Toubro
(dépôts SEBI, groupe entier) et Datasection (EDINET) passent le même test sur les comptes qu'ils déposent chez eux
([`data/cascade/finances_filed.csv`](data/cascade/finances_filed.csv)), convertis au taux de la BCE de la fin de
période.

**Garanties.** Une garantie compte pour ce qu'elle expose à la fin de l'horizon, multiplié par le versement tiré.
Quand un dépôt donne moins que le plafond, `data/debt/guarantee_exposure.csv` donne l'exposition. Les garanties de
valeur résiduelle de Broadcom sur les baux de baies d'Anthropic montent de 1,5 au 1er novembre 2026 à un pic de 28
(D362), ou de zéro baie livrée à un pic d'environ 40 (D148). Les garanties que Nvidia donne aux baux d'OpenAI
(D086) ne prennent effet qu'à partir de février 2028, avec la première de neuf phases. Chacune de ces garanties ne
couvre que l'écart entre une part du loyer encore dû et la valeur de revente des baies. Sans ligne, le plafond
compte.

**Quand Broadcom paie ses garanties de valeur résiduelle.** Son 10-K (note 14) et son 8-K du 27 octobre 2026 (rubrique
2.03) fixent le déclencheur de D148 et de D362. La garantie joue quand le locataire fait défaut sur son bail alors que
les baies valent moins que ce qui reste dû. Broadcom doit alors 72,5 % (D148) ou 85 % (D362) du loyer encore dû, moins
ce que rapporte la relocation ou la vente des baies. Ce paiement tombe au défaut du locataire, sans attendre la fin du
bail comme une garantie de valeur résiduelle ordinaire. Le 10-K laisse pourtant à Broadcom des recours qui retardent
ou réduisent le paiement. Broadcom garde le droit de reprendre le bail le temps de trouver un autre locataire, de le
restructurer, de revendre les baies au vendeur à un prix fixé sous conditions ou d'organiser leur vente à un tiers. La
lecture centrale (`started`) ne compte que les baux commencés avant la date d'étude, soit l'exposition déposée au 1er
novembre 2026 (zéro pour D148, 1,5 pour D362). Un locataire qui cesse de payer ne reçoit plus de baies, si bien
qu'aucun bail ne commence après son défaut. La part de l'exposition payée dans l'horizon, tirée entre 0 et 100 %,
tient lieu de la valeur de revente des baies, que les dépôts lus ne chiffrent pas. Les variantes reprennent les mêmes
tirages des scénarios où Anthropic cesse de payer, marché ouvert puis fermé. La variante `to_date` calcule l'exposition
à la date d'étude d'après le calendrier déposé (zéro pour D148, 7,0 pour D362). La variante `filed`, le cas haut, compte
ce que les garanties exposent à la fin de l'horizon, comme si chaque baie prévue était livrée à un locataire qui ne
paie plus. La variante `none` n'appelle ces garanties à aucun moment de l'horizon. Sur un an, marché fermé, quand
OpenAI et Anthropic cessent tous deux de payer, Broadcom tombe dans 1,2 % des tirages en lecture centrale, 2,2 % dans
la variante `to_date`, 46 % dans la variante `filed`, 1,0 % dans la variante `none`. Quand OpenAI seul cesse de payer,
Broadcom tombe dans 1,9 % des tirages, sur des tirages à graine distincte. `results/cascade/guarantee_variants.csv` donne chaque entreprise touchée,
`guarantee_variants_scenarios.csv` la dette en défaut.

**Dette des véhicules adossés aux laboratoires.** La dette en défaut compte les entreprises que le choc fait tomber,
hors laboratoires du choc. Anthropic n'emprunte rien en son nom. Des sociétés de projet hors bilan empruntent 113
milliards de dollars, en lecture médiane, pour acheter les baies qu'il loue ou bâtir son campus.
`data/debt/vehicle_rents.csv` donne la part de chaque prêt qu'aucune autre entreprise ne rembourse à la place du
laboratoire défaillant. Google garantit le loyer qui rembourse le prêt senior du campus de Hubbard (D149, 14,2) : ce
prêt compte pour zéro. Le prêt subordonné du même campus (D150, 1,3) n'a pas de garant et compte en entier. Le prêt de
juin 2026 pour des baies (D161, 34,5) est versé en seize étapes environ. Il compte pour 5 % d'après les baux commencés
au 1er novembre 2026, pour 44 % d'après l'argent versé à la date d'étude. Le prêt d'octobre 2026 (D162, 63) achète des
baies livrées à partir de 2027. Il compte pour zéro, car un locataire qui cesse de payer ne reçoit plus de baies. Les
campus Stargate qu'Oracle loue pour OpenAI restent dehors, car Oracle en doit le loyer, qu'OpenAI paie ou non. Quand
Oracle tombe, sa dette en défaut les contient.

Sur un an, marché fermé, quand OpenAI et Anthropic cessent tous deux de payer, la dette en défaut vaut 31 milliards de
dollars en médiane et 173 au 95e centile. Ces véhicules y ajoutent 3 à 16 milliards. Le total va de 34 à 47 milliards
en médiane, de 176 à 190 au 95e centile. La borne basse est la lecture centrale (`started`), écrite dans
`scenarios.csv`. La borne haute prend les garanties et l'argent versé à la date d'étude (`to_date`), dans
`guarantee_variants_scenarios.csv`. Ces montants sont dus, avant tout recouvrement par les prêteurs.

**Règle de concentration.** Un loueur de calcul sans comptes publiés (Nscale, Fluidstack, Lambda, Crusoe,
TensorWave, Vultr, Together, Hut 8, Cerebras, Volta, Start Campus, Yotta) tombe quand ses acheteurs défaillants
tenaient au moins une part θ des promesses annuelles qu'il reçoit, θ tiré entre 40 % et 60 %. Cette règle mesure la
concentration, pas la trésorerie. Toute autre entreprise touchée (un grand groupe dont les comptes ne sont pas dans
`finances.csv`, un usager) perd des recettes sans passer de test.

**Avances de clients** (règle 67 de [REGLES.md](REGLES.md)). Un revenu payé d'avance par un client gonfle le flux
d'exploitation avant toute livraison. Chez Datasection, les revenus encaissés d'avance pour des centres de données
pas encore ouverts faisaient 15,8 des 22,5 milliards de yens de flux d'exploitation de son rapport semestriel (EDINET
S100ZI74). La part k ne corrige pas un poids aussi lourd. Ces avances sortent donc du flux, qui tombe à 1,85 milliard
de yens sur quatre trimestres au lieu de 17,6. CoreWeave garde son flux déposé, car ses avances suivent des
livraisons en cours. Ses paiements anticipés annoncés pour le trimestre suivant (environ 9 milliards de dollars,
colonne `prepay_next_bn`) entrent dans la couverture, moins la part des acheteurs défaillants. `results/cascade.json`
donne aussi le résultat sans eux (`without_prepayments`). Les limites de l'étude, dans LISEZMOI.md, signalent cet
écart de traitement.

**Exemple**, trois vendeurs de trois sortes.

- CoreWeave passe le test sur son 10-Q : chiffre d'affaires 9,886, FTE 7,197, liquidités 4,184, soit
  m = 7,197 / 9,886 = 73 %, plus 9,0 de paiements anticipés annoncés.
- Datasection passe le même test sur ses dépôts à l'EDINET, avec un FTE d'environ 0,012 au lieu d'environ 0,11 une
  fois les avances retirées.
- Nscale n'a pas de comptes publiés. Elle tombe dans un tirage quand OpenAI et les autres acheteurs défaillants
  tenaient au moins le θ tiré de ses promesses reçues.

**Hypothèses sans source.** Chacune se tire dans une fourchette, puis tourne aussi à ses bornes (`sensitivity.csv`).
La liste les donne avec leur fourchette : la durée d'une promesse dont aucune source ne donne la longueur (3 à 7
ans), la part d'une promesse perdue déjà comprise dans le chiffre d'affaires du jour (0 à 50 %), la part relouée (0
à 50 %) avec son délai (0,5 à 1,5 an), k (50 à 100 %). Suivent la part annulable des achats laissés en plan (0 à 50
%), le versement d'une garantie (0 à 100 %), l'argent neuf d'un marché ouvert (0 à 20 % de la valeur), θ (40 à 60
%), la vie utile d'un GPU pris en gage (3 à 6 ans). Le refinancement ne se tire pas, il fixe le scénario. Chaque
sortie est une part de tirages ou un quantile, sans seuil ni verdict. `make cascade` la recalcule après la
dépendance.

## Les lectures de la dette

[`src/csai/debt.py`](src/csai/debt.py) lit [`data/debt/instruments.csv`](data/debt/instruments.csv). Chaque ligne a
une couche (`layer`) qui dit ce qu'elle est. Une ligne `debt` est de l'argent dû aujourd'hui. Une ligne `undrawn`
est une ligne de crédit engagée, non tirée. Une ligne `contingent` est une garantie, due seulement si un emprunteur
fait défaut. Une ligne `lease_commitment` donne les loyers de baux pas encore commencés. Seules les lignes `debt` au
statut `active` se somment comme dette. Chaque ligne a aussi un lien à l'IA (`ai_link`). Une ligne `direct` est liée
à l'IA par sa source (prêt gagé sur des GPU, véhicule de centre de données, obligation dont l'émetteur nomme la
capacité d'IA). Une ligne `ai_era` est une obligation ou un prêt général d'un grand dépensier, émis depuis septembre
2025. Une ligne `legacy` est une dette plus ancienne des mêmes bilans.

```text
basse   = lignes direct à leur valeur basse (un plafond compte zéro)
médiane = lignes direct et ai_era à leur valeur affichée
haute   = lignes direct, ai_era et legacy à leur valeur haute, plus les lignes de crédit non tirées
```

Garanties et loyers promis se donnent à part, jamais additionnés. Un montant en devise se convertit au taux de
référence de la BCE à la date `as_of` de la ligne.

**Exemple**, trois emprunteurs.

- Meta, D108 (prêts de construction de son site Prometheus, 3 milliards de dollars, `direct`), compte 3 dans les
  trois lectures.
- Broadcom, D178 (une obligation de 4,5, `ai_era`), compte dans les lectures médiane et haute, pour zéro dans la
  basse. D179 (≈ 50,4 d'obligations plus anciennes, `legacy`) ne compte que dans la lecture haute.
- Crusoe, D075 (`undrawn`, jusqu'à 0,75 de Brookfield), ne compte que dans la lecture haute.

La ligne D086 d'OpenAI (garantie de ses baux par Nvidia, jusqu'à 105, `contingent`) se donne à part dans chaque
lecture.

## Comment les données ont été réunies

**Choisir les entreprises.** Une entreprise entre quand elle passe le seuil écrit de sa couche.

- **Modèles.** Elle entraîne ses propres modèles de fondation, en a publié un ou a levé au moins 100 millions de
  dollars.
- **Calcul.** Elle dispose d'au moins 100 MW de capacité d'IA liés à un engagement (financement, chantier commencé
  ou client signé), ou a levé au moins 500 millions de dollars pour le calcul d'IA. Un colocataire compte quand une
  source nomme un locataire d'IA.
- **Matériel.** Elle a au moins 1 milliard de dollars de revenu ou de valeur, dont les centres de données d'IA font
  au moins 20 % ou 1 milliard.
- **Usages.** C'est une application ou une plateforme d'IA valant au moins 1 milliard de dollars qui achète, sur
  source, à une entreprise déjà suivie.

Quand une entreprise ne publie pas sa part d'IA, une estimation écrite et recoupée par des sources tranche. Le siège
décide du pays : un dépôt réglementaire d'abord, le lieu de fondation sinon.

**Fouiller chaque zone.** La recherche a parcouru chaque zone d'étude tour à tour (États-Unis, Chine, Europe, Japon,
Taïwan, Corée du Sud, Inde, Golfe…) à partir des classements nationaux, des listes des bourses et de la presse
locale, dans la langue du pays. Une entreprise proche du seuil passait par une recherche de son chiffre manquant
avant tout verdict. Elle entre sur un chiffre publié, ou sur une estimation avec sa méthode, ou reste dehors avec la
trace de ce qui a été cherché.

**Trouver les flux.** Pour chaque entreprise, la recherche a examiné ses contrats, ses clients, ses investisseurs et
ses prêteurs. Les sources se classent par confiance. Viennent d'abord les documents qu'une entreprise cotée remet au
régulateur de sa bourse (la SEC aux États-Unis, cninfo et HKEXnews en Chine, EDINET au Japon, DART et KIND en Corée
du Sud, MOPS à Taïwan, Companies House au Royaume-Uni, les bourses du Golfe), car elle répond de ce qu'elle y écrit.
Le communiqué de l'entreprise vient ensuite, puis la presse reconnue quand rien d'officiel n'existe. Un chiffre lu
dans la presse est alors cherché dans le document officiel, qui remplace l'article une fois trouvé. Un client ou un
sens de paiement nommé par une seule source fragile demande une seconde source, indépendante.

**Écrire un flux.** La ligne indique qui paie, qui est payé, la nature, la date (au jour près quand la source la
donne), le statut (payé, signé, annoncé, en discussion, terminé) puis l'adresse de la source. Le montant s'écrit
comme la source l'écrit, car « jusqu'à 40 », « 4 par an » et « au moins 1 » ne pèsent pas pareil. Quand aucun
montant n'est publié, une méthode écrite l'estime si l'une s'applique (prix unitaire multiplié par un volume, part
d'un tour de table au prorata). La ligne donne alors son calcul et une fourchette, avec `proof` = estimated, sa
`confidence` disant toujours la certitude du lien lui-même (règle 69). Sinon elle garde `n.d.` : le lien existe, son montant reste inconnu.

**Lire les registres.** Les dépôts qui ne s'ouvrent que dans un navigateur (MOPS, KIND, Tadawul, MAYA à Tel-Aviv,
SGXNet) y ont été lus à un rythme humain, une requête à la fois. DART, le registre de la Corée du Sud, interdit sa
visionneuse aux robots par son robots.txt. Son interface de programmation demande une clé liée à un compte. Les
rapports sud-coréens ont donc été lus dans KIND, dans les rapports que SK Telecom et KT déposent aussi à la SEC, ou
sur les sites des entreprises. Une partie d'EDINET demande aussi une clé ; sa recherche de documents, gratuite, a
servi à la place.

**L'argent public et la dette.** Deux tables à part complètent les flux entre entreprises.
[`data/flows_states.csv`](data/flows_states.csv) relève l'argent des États et des fonds publics, lu dans les textes
officiels. [`data/debt/instruments.csv`](data/debt/instruments.csv) relève la dette liée à l'IA avec la phrase de sa
source recopiée mot pour mot.

**Relire.** Après chaque vague de recherche, chaque ligne est rouverte face à sa source première. Un relecteur qui
n'avait pas écrit les lignes a tiré des flux au hasard pour mesurer le taux d'erreur. Après la fusion du 15 décembre
2026, six des 25 flux tirés contenaient une erreur, aucune sur le sens du paiement, toutes corrigées. `make check`
vérifie enfin que chaque entreprise citée existe, que chaque montant écrit correspond aux nombres rangés à côté, que
chaque ligne a une source et une date.

**Recalculer.** Le code de `src/csai/` refait chaque mesure de cette note à partir de ces tables. Un lecteur
ajoute ou corrige un flux, relance le calcul, puis voit aussitôt ce qui bouge dans les résultats.

## Chaîne de collecte et d'assurance qualité

1. **Univers et couverture de 197 pays.** Chaque entreprise candidate issue des 82 listes d'origine (`models`, `compute`, `hardware`, `uses`, `finance`) est suivie face à `data/nodes.csv` et `data/excluded.csv`, avec dédoublonnage des filiales et des alias. Les 197 pays et territoires ont été examinés sur les quatre couches du cœur de l'IA (55 suivis dans `data/nodes.csv`, 142 examinés sans entité atteignant les seuils d'inclusion).
2. **Hiérarchie des sources et estimation.** Les dépôts réglementaires (SEC EDGAR, CNINFO, TWSE/MOPS, EDINET, DART/KIND, AMF) priment sur les communiqués et rapports annuels officiels, qui priment sur la presse recoupée. Chaque conversion de devise utilise le taux de référence de la BCE à la date du fait. Faute de montant publié, une méthode écrite et une fourchette bas/haut fixent `proof=estimated`, tandis que `confidence` mesure la certitude du lien lui-même (et non la précision de l'estimation).
3. **Vérification des citations et archivage Wayback.** `tools/evidence_tables.py` construit `data/flows_evidence.csv` à partir des vérifications par lots, en exigeant une citation mot pour mot et son objet (`quote_of` : `amount`, `link` ou `input_data`). `tools/archive_sources.py` enregistre les copies Wayback Machine dans `data/archive.csv`.
4. **Contrôles automatiques et reproductibilité.** Les conventions partagées vivent dans `src/csai/conventions.py`. `src/csai/amounts.py` impose un parsing strict (`ValueError` sur toute borne incohérente), `tools/check_data.py` (`make check`) vérifie l'intégrité référentielle croisée entre `nodes.csv`, `inclusion.csv`, `excluded.csv`, `flows_companies.csv`, `flows_states.csv`, `flows_evidence.csv` et `debt/`, et `make verify` contrôle la reproductibilité déterministe face à `tests/results.sha256` (séparé de `make everything` afin que le manifeste ne soit mis à jour que volontairement via `make manifest`).
