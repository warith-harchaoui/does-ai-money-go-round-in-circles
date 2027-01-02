# Règles de comptage

[🇫🇷 REGLES.md](REGLES.md) · [🇬🇧 RULES.md](RULES.md)

Ces règles décident de ce qui devient une ligne de `data/`, sous quel nom, avec quel montant. Chacune change un
nombre publié. Chacune vient avec une ligne de `data/` qui l'applique, pour qu'un lecteur la vérifie sur un cas réel.
Chaque règle garde son numéro dans le journal des décisions de l'étude, pour qu'un message de commit ou une note de calcul qui le cite mène ici. Quand deux règles se heurtent, la plus récente l'emporte. Les
mesures qui lisent ces lignes sont définies dans [METHODE.md](METHODE.md).

## Qui entre au recensement

**Un seuil écrit par couche** (règles 5, 6, 8, 65, 71). Une entreprise entre quand elle passe le seuil de sa couche. Un
fabricant de modèles entraîne ses propres modèles de fondation, en a publié un ou a levé au moins 100 millions de
dollars. Une entreprise de calcul dispose d'au moins 100 MW de capacité d'IA liés à un engagement (financement,
chantier commencé, client signé). À défaut, elle a levé au moins 500 millions de dollars pour le calcul d'IA, en
fonds propres, en dette ou sur sa trésorerie. Un colocataire compte quand une source nomme un locataire d'IA. Un
fabricant de matériel a au moins 1 milliard de dollars de revenu ou de valeur, dont les centres de données d'IA font
au moins 20 % ou 1 milliard. Un usager est une application d'IA valant au moins 1 milliard de dollars qui achète,
sur source, à une entreprise déjà suivie. L'argent qu'elle reçoit d'une entreprise suivie (Google ou Nvidia qui
investissent) ne compte pas, car seuls ses achats renvoient de l'argent dans le système. Un contrat de location de calcul ne compte pour aucun seuil, puisque c'est
un flux entre deux entreprises. *Exemple.* Cognition, application d'IA bâtie sur les modèles d'autrui, entre dans
les usages par ses achats à Anthropic (C1440, `≈ 0,2–0,5/an`) avec une valorisation de 78 milliards de dollars.

**Fonds et gestionnaires d'actifs** (règles 81, 82). Un fonds ou un gestionnaire d'actifs entre dans la couche
`finance` quand il a engagé au moins 1 milliard de dollars dans des entreprises déjà suivies, en fonds propres ou en
dette, sur source. Son argent vient de ses propres investisseurs : il n'appartient à aucune des quatre couches de la
chaîne de l'IA. *Exemple.* Pimco, qui prête à Nscale (D077 dans `data/debt/instruments.csv`), s'examine selon cette
règle, en additionnant sur source ses prêts aux entreprises suivies et ses participations dans leur capital.

**Une estimation tranche quand rien n'est publié** (règle 59). Une entreprise dont la part d'IA n'est pas publiée entre
quand la meilleure estimation recoupée passe le seuil. Sa valeur affiche la mention « estimée » et donne sa méthode. La même règle vaut pour un colocataire dont deux sources nomment le locataire d'IA, comme pour une annonce dont
l'engagement repose sur des sources concordantes. *Exemple.* Baixin entre sur ses commandes estimées de serveurs
d'IA, son revenu n'étant pas publié. Ses flux commencent à C1398.

**Le revenu avant la commande** (règle 1). Le seuil se juge sur le revenu. Une commande ne sert que tant que le revenu de
l'exercice n'est pas publié. La colonne `value_measure` signale alors que la valeur est une commande. *Exemple.* Huakun
Zhenyu ne publie pas de revenu. Sa valeur est donc la commande gagnée à l'appel d'offres de serveurs d'IA de China
Mobile, écrite comme telle. Cette commande est le flux C1329 (China Mobile → Huakun Zhenyu, au moins ≈ 1,75).

**Une valeur datée garde sa date** (règle 7). Un seuil d'entrée ne périme pas : un montant levé reste levé, un site de
100 MW reste construit. La valeur garde sa `value_date` et cède la place à une plus récente dès qu'une source la
publie. Une valeur de plus de deux ans est signalée comme ancienne. *Exemple.* Zeiss garde une valorisation datée de
2016. Son flux C722 (ASML → Zeiss, 5,0/an) est en cours.

**Le siège décide du pays** (règles 9, 28, 30, 43). Un dépôt réglementaire tranche d'abord. Sans dépôt, le lieu de
fondation, où travaille l'équipe de recherche, décide. La ville commerciale va dans les notes. Changer le pays d'une
entreprise déjà suivie demande un dépôt ou deux sources indépendantes, jamais un article seul. Chaque entreprise garde
à la fois son pays et sa zone d'étude. *Exemple.* Poolside reste en France sur la foi du registre français des
entreprises (SIREN 977 666 437), contre un article de presse qui la plaçait à San Francisco. Ses flux comptent C033
(Nvidia → Poolside, 6,6).

**La couche suit le métier du moment** (règles 11, 26). Une entreprise qui change de métier change de couche à la date du
changement, lue dans un dépôt. Les flux datés d'avant restent tels quels. *Exemple.* Groq passe des puces au calcul
le 24 décembre 2025, jour où elle cède sa licence de puces à Nvidia, paiement écrit en C005 (Nvidia → Groq, 13 + 4).

**Une filiale absorbée prend le nom de sa mère** (règle 29). Une fois un rachat clos, les flux de la cible s'écrivent au
nom de l'acheteur, avec « via » la cible dans le calcul. *Exemple.* Ampere appartient à SoftBank depuis le
25 novembre 2025. La vente de la participation d'Oracle est C609 (SoftBank → Oracle, 4,3, via Ampere).

## Comment un flux se source

**La source première d'abord.** Le document remis au régulateur de la bourse vient d'abord, le communiqué de
l'entreprise ensuite, la presse reconnue en dernier. Un chiffre lu dans la presse est cherché dans le dépôt, qui
remplace l'article une fois trouvé. *Exemple.* C1094 (TSMC → Lam Research) repose sur le 10-K de Lam Research, lu
sur sec.gov.

**Recouper par deux sources** (règle 57). Deux sources indépendantes qui concordent valent une source première pour nommer
une contrepartie, un sens de paiement ou une société mère, avec `confidence` = medium. Une note de courtier, une source
anonyme ou une déduction de notre part déclenche la recherche d'une seconde source. Si la seconde source est trouvée, la
ligne reste en medium. Sinon, elle reste en low avec la recherche écrite dans son calcul. *Exemple.* C922 (Meta → Wiwynn,
≈ 5,5/an) est estimé en confiance medium, puisqu'une source nomme Meta pour plus de la moitié du revenu de Wiwynn.

**Estimer avec une fourchette** (règle 58). Un montant, une part d'IA ou une valeur qui manquent s'estiment par une méthode écrite dans le calcul. Les méthodes courantes sont la part d'un segment, le prix unitaire multiplié par un volume, la part d'un tour de table au prorata, la valorisation par le multiple de tours voisins. La ligne affiche `proof` = estimated et une fourchette (`bound` = range), au lieu d'un chiffre exact. Sa `confidence` reste la confiance dans l'existence du flux (règle 69), haute quand un dépôt nomme le lien, faible seulement quand le lien lui-même repose sur une estimation ou une source unique. Une estimation ne remplace pas un chiffre publié. Elle cède sa place dès qu'il paraît. Par *exemple*, C1440 (Cognition → Anthropic, `≈ 0,2–0,5/an`) estime à partir de son revenu ce que Cognition dépense en modèles d'Anthropic : environ deux tiers de ses achats de modèles extérieurs.

**Écarter en dernier recours** (règles 56, 61). Une entreprise, un lien ou un montant ne sort qu'après une recherche
consignée : les sources cherchées (dépôt, communiqué, presse dans la langue du pays, notes d'analystes,
présentations de résultats, registres), les sources trouvées, la raison de l'échec. Avant de retirer un lien qu'un
dépôt exhaustif semble contredire, la recherche fouille les autres entités du groupe sous d'autres noms (fonds,
filiales, prête-noms). *Exemple.* Le prospectus de Zhipu ne cite pas Xiaomi parmi ses investisseurs. Pourtant le
fonds Hanxing, détenu par Xiaomi, possède une part de l'un des souscripteurs. Le lien revient en C1397 (Xiaomi →
Zhipu, `≈ 0,0035–0,007`).

**Un client anonyme dans un dépôt** (règles 37, 39, 46). Certains dépôts chiffrent leur « client A » sans le nommer. Ce
montant ne s'attache à une entreprise que si une autre source la nomme comme cliente. Quand une seule entreprise
nommée figure parmi les plus gros anonymes, le plus gros montant devient son plafond, pas une valeur exacte. Quand
un dépôt nomme k entreprises pour k parts anonymes, chacune reçoit la fourchette de la plus petite à la plus grande
part. *Exemples.* C927 (MediaTek → TSMC, jusqu'à ≈ 5,9/an). C1094 à C1097 (TSMC, Samsung, Micron, SK hynix → Lam
Research, chacun `≈ 2,79–3,72/an`, de 12 à 16 % de 23,23 milliards de dollars).

**« Multibillion » vaut au moins 2** (règle 45). Quand une source première qualifie de « multibillion » le paiement d'une
partie à l'autre sans chiffre, le flux reçoit le minimum `at least 2`, le plus petit pluriel du milliard. Un partenariat
payé des deux côtés garde `n.d.`. *Exemple.* C584 (Nvidia → Coherent, au moins 2).

**L'IA mêlée à un autre commerce** (règle 60). Quand le montant publié d'un lien mêle l'IA à autre chose (assemblage de
téléphones, électronique grand public, logistique), la part d'IA s'estime et devient le montant. Le total publié
reste dans le calcul comme plafond. *Exemple.* C1129 (Apple → Luxshare, `≈ 0,04–0,2/an`), dont le total publié
d'environ 26 milliards de dollars relève surtout de l'assemblage d'iPhone.

**Une vente qui n'est pas du matériel d'IA** (règles 70, 73, 75). Quand la vente nommée entre deux entreprises vise autre chose
que du matériel d'IA (caméras, stockage grand public, composants passifs), la part d'IA n'a aucune base d'estimation.
La ligne garde `n.d.` au lieu du total de l'achat. Un service de cloud générique acheté sans usage d'IA nommé (données
de capteurs sur Azure, par exemple) ne s'écrit pas du tout. *Exemple.* C1064 (Xiaomi → Samsung Electro-Mechanics), qui vend à
ce client des composants passifs et des modules de caméra. La règle vaut quelle que soit la date : les cartes vendues à Huawei
pour des équipements de télécommunication en 2016 (C1577) restent `n.d.` comme les câbles de C1633.

**Racheter une activité est un achat** (règle 50). L'argent payé à une autre entreprise pour un actif, une activité ou une
participation qu'elle détient est un `purchase`. `investment` désigne l'argent qui entre au capital de l'entreprise
qui le reçoit. Un rachat payé comptant à la clôture est un paiement unique, au statut `past`. Une offre rejetée garde
sa nature mais reste `mentioned`. *Exemples.* C607 (Sanmina → AMD, fabrication de ZT Systems), C826 (Unisplendour →
HPE, 30 % de H3C).

**Les reversements des places de marché des clouds** (règle 52). Un flux annuel en cours se calcule sur la base publiée la
plus récente. Quand le partage n'est pas publié, chaque partie reçoit la moitié en valeur centrale, avec une
fourchette de la moitié à une fois et demie sa part, si bien que les milieux somment au total publié. *Exemple.* C152
(Google → Anthropic) et C1093 (Amazon → Anthropic), `≈ 4,1–12,2/an` chacun, d'après le revenu déposé d'Anthropic
sur les neuf premiers mois de 2026.

## Ne jamais compter deux fois le même argent

**L'argent à l'intérieur d'un groupe** (règles 38, 62). L'argent entre une mère et sa filiale n'est pas un flux.
*Exemple.* Wistron contrôle Wiwynn : les deux sont des entreprises du relevé, aucun flux ne court entre elles. Les
achats de Meta à Wiwynn s'écrivent (C922).

**Les assembleurs désignés** (règles 47, 62, 72). L'argent que les assembleurs désignés par une plateforme paient à un
fournisseur choisi par elle ne s'écrit pas comme achat de la plateforme, puisque ses achats à ses assembleurs le
comptent déjà. Le lien reste `n.d.`, le chiffre publié va dans le calcul. Il en va de même des pièces de baie qu'une
plateforme qualifie (plaques froides, raccords rapides, glissières, stratifiés, boîtiers), que ses assembleurs paient,
alors que le matériel de test qu'elle achète elle-même garde son estimation. *Exemple.* C1006 (Nvidia → Victory Giant,
`n.d.`), dont la prévision de plus de 10 milliards de yuans pour 2025 reste dans le calcul.

**Un serveur se compte une fois, GPU compris** (règle 74). La ligne client → assembleur (Dell, Supermicro, HPE)
compte le serveur entier avec ses GPU, ce que le client paie à l'assembleur ; les GPU que l'assembleur achète vont sur
la ligne assembleur → Nvidia. Quand une ligne client → Nvidia porte déjà ces GPU, la ligne de l'assembleur compte le
serveur sans eux. *Exemple.* C328 (Fluidstack → Dell) compte des serveurs entiers, alors que C338 (Mistral → Dell)
reste `n.d.`, C334 portant déjà les GPU de Mistral.

**Un rachat payé en actions se compte une fois** (règle 66). Échanger les actions de la cible contre celles de l'acheteur
déplace de la valeur sans créer d'argent : les actionnaires ne reçoivent rien à dépenser. Cette valeur est déjà comptée
dans leur investissement dans la cible. Cet investissement reste écrit. Aucun flux de rachat ne s'écrit. Un rachat payé
comptant est un achat (règle 50). *Exemple.* La fusion de Cursor dans SpaceX ne crée aucun flux. Les investissements
antérieurs de Nvidia (C1422) et de Google (C1423) dans Cursor restent, estimés.

**L'argent va à l'entreprise qui l'a reçu** (règle 68). Un paiement compte pour l'entreprise qui l'a reçu, même
quand une autre la rachète plus tard. *Exemple.* Les 2,4 milliards de dollars que Google a payés en juillet 2025
pour une licence de Windsurf et l'embauche de ses dirigeants sont allés aux actionnaires et aux salariés de
Windsurf, avant que Cognition ne rachète le reste. Aucun flux Google → Cognition ne s'écrit. Les flux propres de
Cognition vont de C1439 à C1443.

**Une tranche d'une promesse se compte une fois.** Un flux public qui fait partie d'une promesse plus large garde sa
ligne. Un total par pays ne compte ce flux qu'une fois. *Exemple.* Les 33,3 du Japon pour les centrales à gaz de SB
Energy (S061) font partie de sa promesse de 550 milliards de dollars aux États-Unis (S057).

**Une promesse publique compte pour sa part publique.** Un État ou l'Union européenne qui annonce un montant reçoit une
ligne, même sans destinataire nommé, si rien ne montre qu'il a l'habitude de manquer à ses promesses. L'argent privé
annoncé au même moment reste dehors. *Exemple.* InvestAI (S407) compte les 50 milliards d'euros de l'Union, sans les
150 milliards promis par des investisseurs privés. Les 550 milliards du Japon (S057) comptent en entier, alors que
l'accord couvre toute l'économie et ne chiffre pas de part pour l'IA.

**Un doublon sort.** Deux lignes qui décrivent le même paiement n'en gardent qu'une. *Exemple.* C654 est sortie
comme doublon de C488 (Equinix → atNorth, 0,869).
**Le prêt d'un fonds reste un prêt** (règle 82). Un prêt consenti par un fonds s'écrit une seule fois, dans
`data/debt/instruments.csv`, dont le prêteur renvoie au nœud du fonds par `dataset_node`. Un flux du fonds vers
l'emprunteur ne contient que des fonds propres. `make check` avertit quand le prêt d'un fonds et son flux
d'investissement visent le même emprunteur. *Exemple.* Le prêt de Pimco à Nscale (D077) reste dans les fichiers de
la dette, sans flux Pimco → Nscale.

## L'argent public et la dette

**Un groupe contrôlé par un État est un véhicule public** (règles 13, 22, 35). Un groupe contrôlé par un État qui n'est pas
une entreprise du relevé écrit son argent dans les flux publics. Un groupe d'État qui est une entreprise du relevé
(China Mobile, China Telecom) écrit ses flux avec les entreprises. *Exemple.* Les 2,6 milliards de dollars d'Aramco
pour 49 % de Humain sont la ligne S011 de `flows_states.csv`.

**Un prêt public va dans la dette seulement** (règle 63). Un prêt d'une banque publique ou d'un État s'écrit dans
`debt/instruments.csv`, jamais aussi en subvention dans `flows_states.csv`. *Exemple.* Le prêt de la CHIPS à TSMC
(D172) s'écrit dans la dette, sa subvention seule dans l'argent public (S136). Le prêt de la BNDES à Scala est D371.

**Un prêt syndiqué prend la zone de ses banques meneuses** (règle 64). Quand les banques meneuses sont nommées, le prêt
entier va à leur zone, faute de parts publiées par banque. *Exemple.* Les prêts de construction de Prometheus pour
Meta (D108), menés par Natixis avec la Société Générale, comptent en Europe, même si MUFG, RBC et SMBC suivent.

**Une ligne non tirée n'est pas une dette** (règle 41). Une ligne de crédit sans montant tiré publié va dans la couche
`undrawn`, jamais `debt`. *Exemple.* D075 (Crusoe, jusqu'à 0,75 de Brookfield).

**Une dette liée à l'IA par sa source** (règles 31, 36, 42). `ai_link` vaut `direct` seulement quand une source lie la
dette à l'IA. `ai_era` couvre la dette générale émise depuis septembre 2025 par un grand dépensier en calcul ou en
centres de données. `legacy` désigne la dette plus ancienne. La dette générale d'un groupe diversifié ou d'un
fournisseur de matériel qui n'exploite pas de centres de données ne s'écrit pas, seule sa part liée à l'IA.
*Exemple.* D178 (Broadcom, 4,5, `ai_era`) face à D179 (Broadcom, ≈ 50,4, `legacy`).

**Deux dépôts concordants nomment un prêteur** (règle 51). Quand le dépôt du prêteur et celui de l'emprunteur décrivent
la même facilité (même montant, même fenêtre, même rédaction) sans se nommer l'un l'autre, leur rapprochement
l'emporte sur une attribution de presse. La confiance reste medium, puisque le rapprochement est le nôtre.
*Exemple.* La facilité fournisseur de 15,7 milliards de dollars d'Oracle (D351) va à Broadcom, sur la foi du 10-K de
Broadcom.

## Ce que lisent les mesures

**L'argent d'un fonds vient de l'extérieur** (règle 82). Les mesures du cœur (achats, allers-retours, indice de Finn,
traçage de Leontief, couverture des laboratoires) ne lisent que les flux entre entreprises des quatre couches. Un fonds
n'achète ni ne vend rien dans la chaîne de l'IA, donc `make check` refuse un achat qui en touche un. Ses
investissements restent des flux `investment`, lus dans les matrices par couche et dans le bloc `finance` de
`results/measures.json`. *Exemple.* La participation de MGX dans OpenAI, une fois MGX devenu nœud, compte dans la
ligne finance de la matrice des investissements, jamais dans la part des allers-retours.

**Les avances de clients sortent du flux d'exploitation quand elles en font l'essentiel** (règle 67). Un revenu qu'un
client paie d'avance pour un service pas encore livré gonfle le flux d'exploitation. Quand il en fait l'essentiel,
il sort du test de la cascade de défauts. *Exemple.* Datasection, dont les avances faisaient 89 % du flux
d'exploitation sur quatre trimestres (EDINET S100ZI74) : son flux tombe de 17,6 à 1,85 milliard de yens. Ses flux
comptent C856 (Tencent → Datasection, 1,2). CoreWeave garde son flux déposé, car ses avances suivent des livraisons
en cours.

**Chaque durée publiée se lit.** Une promesse étalée sur sa durée publiée, ou jusqu'à sa date de fin publiée, compte
par an sur cette durée dans la part d'aller-retour annuelle comme dans la cascade. Sans durée ni date de fin
publiée, les mesures prennent 3, 5 ou 8 ans, la cascade cinq. *Exemple.* C183 (OpenAI → Oracle, plus de 300) court
sur les cinq ans de son contrat de 4,5 GW.

**Les étapes de la dépendance** (règles 32, 34, 48, 49). L'étape `lithography` ne garde qu'ASML, car ses durées sont celles
de l'EUV, qui n'a pas de second fabricant. Les autres outils de fabrication de puces vont en `equipment`, les
fabricants d'énergie et de refroidissement en `power_cooling`, les substrats et la chimie en `materials`, chacun avec
ses durées sourcées. *Exemple.* Lam Research relève d'`equipment` : la dépendance de TSMC par C1094 lit les durées
des outils de gravure et de dépôt, pas celles de l'EUV.
