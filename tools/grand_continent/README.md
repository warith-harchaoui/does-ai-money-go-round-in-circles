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
