# tools/grand_continent

Les figures et les nombres du papier 2 pour *Le Grand Continent* (« L'argent tourne en rond »), écrits en français.
Le texte du papier vit dans un autre dépôt, `~/ai-grand-continent/02-l-argent-tourne-en-rond/`. Son `build.py`
appelle les scripts de ce dossier par le chemin `tools/grand_continent/` du dépôt, que donne la variable `CSAI_DEPOT`
ou, à défaut, `~/does-ai-money-go-round-in-circles`.

Les scripts restent ici parce qu'ils lisent `data/` et `results/` de ce dépôt et importent `csai`. Le papier cite le
dépôt figé sur un commit : un lecteur qui ouvre ce commit trouve les données, le calcul et les figures du papier
ensemble. `depot.py` lit chaque nombre du papier dans `results/`, sans en recopier aucun. Après
`make results debt cascade`, relancer `build.py` dans l'autre dépôt met les figures à jour.

Les scripts ne servent à aucune cible du `Makefile` de ce dépôt et n'écrivent rien dans `data/` ni dans `results/`.

**Générateurs figés.** Les cartes 1 et 2 appellent sprezzature-maps, qui s'appuie sur sprezzature-figures. La figure 3
encadre une planche dessinée par le générateur du livre, dans `~/ai_dangers`. Ces dépôts avancent sans le papier, si
bien qu'un dessin lu sur leur version du jour s'écarte de la figure publiée. `pins.py` note donc le commit de chacun,
le dernier avant la construction des figures du 28 décembre 2026. Au premier appel, il extrait ce commit par `git
archive` dans `~/.cache/csai-gc/`, sans rien écrire dans le dépôt d'origine. Les cartes 1 et 2 se redessinent ainsi à
l'octet près. La planche, elle, lit des tables d'`ai_dangers` qu'aucun commit ne garde dans l'état du 28 décembre :
`figee/` la conserve telle que publiée, 373 flèches. `carte_engagements.py` la recopie, sauf avec
`CSAI_GC_REDRAW=1`, qui la redessine depuis le livre vivant (un dessin neuf, à figer de nouveau dans `figee/`).
`CSAI_GC_LIVE=1` lit les dépôts vivants au lieu des commits notés, pour développer.

---

The figures and numbers of paper 2 for *Le Grand Continent* (« L'argent tourne en rond »), written in French. The text
of the paper lives in another repository, `~/ai-grand-continent/02-l-argent-tourne-en-rond/`. Its `build.py` calls the
scripts of this folder at `tools/grand_continent/`, under the path in `CSAI_DEPOT` or else
`~/does-ai-money-go-round-in-circles`.

The scripts stay here because they read `data/` and `results/` of this repository and import `csai`. The paper cites
this repository pinned to a commit, so a reader who opens that commit finds the data, the computation and the
paper's figures together. `depot.py` reads every number of the paper from `results/` and copies none. After
`make results debt cascade`, running `build.py` in the other repository again updates the figures.

No target of this repository's `Makefile` runs these scripts. They write nothing to `data/` or `results/`.

**Pinned generators.** Maps 1 and 2 call sprezzature-maps, which builds on sprezzature-figures. Figure 3 frames a plate
drawn by the book's generator, in `~/ai_dangers`. These repositories move on without the paper, so a drawing made from
today's version departs from the published figure. `pins.py` therefore records the commit of each, the last one
before the figures were built on 28 December 2026. On first use it extracts that commit with `git archive` into
`~/.cache/csai-gc/`, writing nothing to the original repository. Maps 1 and 2 then redraw byte for byte. The plate
reads tables of `ai_dangers` that no commit holds as they stood on 28 December, so `figee/` keeps it as published,
with 373 arrows. `carte_engagements.py` copies it, except under `CSAI_GC_REDRAW=1`, which redraws it from the live book
(a new drawing, to pin again in `figee/`). `CSAI_GC_LIVE=1` reads the live repositories instead of the recorded
commits, for development.
