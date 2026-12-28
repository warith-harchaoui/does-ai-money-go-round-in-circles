# Contributing

[🇬🇧 English](#english) · [🇫🇷 Français](#français)

## English

The dataset grows with what readers find. Two kinds of help count most:

- **a missing flow**: a purchase, a stake, a guarantee, a loan or public money between companies the study follows, or
  with a company it should follow;
- **a correction**: an amount, a date or a status that a newer source contradicts.

**How.** Open an issue with the matching form: [missing flow](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) or
[correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml). One flow per issue. If you would rather not post in public, write
to [warithmetics@deraison.ai](mailto:warithmetics@deraison.ai).

**What makes a flow usable.**

- A public source, ideally a filing or the company's own release, else reputable press. The sentence that carries
  the amount, quoted.
- The amount as the source writes it: "up to", "at least" and "per year" change how it counts.
- The date, as precise as the source allows.
- No amount is fine: "not disclosed" is a value the dataset keeps.

**What happens next.** Each source is read before anything enters the dataset. The flow is then added, then every measure
and figure recomputed. The issue is closed with the commit that brings the flow in.

**Pull requests.** The tables of `data/` are exported from the study's working files, so a pull request on them is
read as a proposal and copied in by hand. Fixes to the code, the docs or the figures' text are welcome as pull
requests. Please run `make ci` first. It lints the code with ruff 0.16.10, checks the tables and runs the fast tests on a
clean checkout of your commit. The CI runs on the contributor's machine: the study uses no hosted CI.

### Updating the dataset over time

To add new entries or update existing rows in a future cycle (for example, monthly):

1. Place an incremental batch in a folder (e.g. `updates/2027-01/`) with any of `nodes_new.csv`, `stages_new.csv`,
   `flows_companies.csv`, `flows_states.csv`, `edits.csv`, `inclusion.csv`, `excluded.csv`, `flows_evidence.csv`, or
   `logos/`.
2. Preview and apply safely (assigning permanent `C`/`S` IDs and recomputing parsed amount columns and flags):
   ```bash
   python3 tools/update_dataset.py updates/2027-01          # dry-run
   python3 tools/update_dataset.py updates/2027-01 --apply  # writes data/ and runs check_data.py
   ```
3. Archive any new source URLs and recompute with the new study date:
   ```bash
   python3 tools/archive_sources.py --checked-on YYYY-MM-DD
   CSAI_STUDY_DATE=YYYY-MM-DD make refresh
   ```
   (To redraw only all figures—study charts, phone variants, maps, and `sprezzature-figures` extras—run `CSAI_STUDY_DATE=YYYY-MM-DD make all-figures`.)
4. Review `git diff results/`, then update the reproducibility manifest with `make manifest && make verify`.

### Logos in figures

When a figure contains two or more logos, give logos with the same role comparable visual weight, including across
rows and panels. Use the shared sizing in [`src/csai/marks.py`](src/csai/marks.py), which measures the area and
density of the visible ink and preserves each logo’s proportions. Check the balance in the rendered figure at its
display size, including the phone version when available.

## Français

Les données s'enrichissent de ce que trouvent les lecteurs. Deux aides comptent le plus :

- **un flux manquant** : un achat, une participation, une garantie, un prêt ou de l'argent public entre entreprises
  suivies par l'étude, ou avec une entreprise qu'elle devrait suivre ;
- **une correction** : un montant, une date ou un statut qu'une source plus récente contredit.

**Comment.** Ouvrez un ticket avec le formulaire adapté : [flux manquant](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) ou [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml). Chaque ticket traite un seul flux. Si vous préférez ne pas publier, écrivez à [warithmetics@deraison.ai](mailto:warithmetics@deraison.ai).

**Ce qui rend un flux utilisable.**

- Une source publique : de préférence un document officiel ou le communiqué de l'entreprise, sinon la presse
  reconnue. Citez la phrase qui donne le montant.
- Le montant tel que la source l'écrit : « jusqu'à », « au moins » et « par an » changent la façon de le compter.
- La date, aussi précise que la source le permet.
- Pas de montant, ce n'est pas grave : « non communiqué » est une valeur que les données gardent.

**La suite.** Chaque source est lue avant que quoi que ce soit n'entre dans les données. Le flux est alors ajouté,
puis les mesures et les figures sont recalculées. Le ticket est fermé par le commit qui apporte le flux.

**Pull requests.** Les tables de `data/` sont exportées des fichiers de travail de l'étude : une pull request qui
les modifie est lue comme une proposition et reportée à la main. Les corrections du code, de la documentation ou des
textes des figures sont bienvenues en pull request. Lancez d'abord `make ci`. La commande passe le code à ruff 0.16.10, contrôle
les tables et lance les tests rapides sur une copie propre de votre commit. La CI tourne sur la machine du
contributeur : l'étude n'utilise aucune CI hébergée.

### Mettre à jour les données dans le temps

Pour ajouter de nouvelles entrées ou actualiser des lignes existantes lors d'un cycle ultérieur (par exemple chaque mois) :

1. Préparer un dossier incrémental (ex. `updates/2027-01/`) contenant tout ou partie de `nodes_new.csv`, `stages_new.csv`,
   `flows_companies.csv`, `flows_states.csv`, `edits.csv`, `inclusion.csv`, `excluded.csv`, `flows_evidence.csv` ou
   `logos/`.
2. Prévisualiser puis appliquer proprement (attribution des IDs permanents `C`/`S`, recalcul automatique des montants parsés et des indicateurs) :
   ```bash
   python3 tools/update_dataset.py updates/2027-01          # essai à blanc
   python3 tools/update_dataset.py updates/2027-01 --apply  # écrit dans data/ et lance check_data.py
   ```
3. Archiver les nouvelles URLs et tout recalculer à la nouvelle date d'étude :
   ```bash
   python3 tools/archive_sources.py --checked-on AAAA-MM-JJ
   CSAI_STUDY_DATE=AAAA-MM-JJ make refresh
   ```
   (Pour ne redessiner que l'ensemble des figures — graphiques de l'étude, variantes mobiles, cartes et graphiques `sprezzature-figures` — lancer `CSAI_STUDY_DATE=AAAA-MM-JJ make all-figures`.)
4. Relire `git diff results/`, puis figer le manifeste avec `make manifest && make verify`.

### Logos dans les figures

Dès qu’une figure comporte au moins deux logos, donnez un poids visuel comparable à ceux qui jouent le même rôle,
y compris d’une rangée ou d’un panneau à l’autre. Utilisez le dimensionnement commun de
[`src/csai/marks.py`](src/csai/marks.py), qui tient compte de la surface et de la densité de l’encre visible et
préserve les proportions de chaque logo. Vérifiez l’équilibre sur la figure à sa taille d’affichage, y compris en
version mobile lorsqu’elle existe.
