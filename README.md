# Does AI money go round in circles?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)

<p align="center"><a href="figures/boucle-en.svg"><img src="figures/boucle-en.png" width="100%" alt="The AI money loop is open: purchases (blue) dwarf the sellers' stakes (orange) between models, compute and hardware"></a></p>

<p align="center"><em>The AI money loop is open: purchases (blue, $3,136 billion) dwarf the sellers' stakes in their customers (orange). Width is proportional to the amount. Flow by flow on the <a href="https://deraison.ai/en/blog/does-ai-money-go-round-in-circles/who-pays-whom">interactive map</a>.</em></p>

Nvidia invests in OpenAI, which buys its chips: does AI money just go round in circles? This repository holds the
data, the code and the figures behind the study that measures it, flow by flow, among 80 companies that make or buy
AI and the governments that fund them.

- Blog post: [Does AI money go round in circles?](https://deraison.ai/en/blog/does-ai-money-go-round-in-circles)
- Interactive map: [Who pays whom in AI, worldwide](https://deraison.ai/en/blog/does-ai-money-go-round-in-circles/who-pays-whom)
- Technical report (PDF): [`report/does-ai-money-go-round-in-circles.pdf`](report/does-ai-money-go-round-in-circles.pdf)

## Why this repository exists

The blog post [Does AI money go round in circles?](https://deraison.ai/en/blog/does-ai-money-go-round-in-circles)
gives the answer in plain words; the technical report
([PDF on deraison.ai](https://deraison.ai/assets/pdf/does-ai-money-go-round-in-circles.pdf),
[same PDF here](report/does-ai-money-go-round-in-circles.pdf)) gives every number with its source, its proof status
and its method. This repository is what both of them stand on:

- **to check**: every number of the post and of the report can be traced back to a row of a table, its source and its
  calculation, without taking anyone's word for it;
- **to recompute**: `make all` rebuilds every result from the tables, and changing an assumption shows at once what
  moves and what does not;
- **to reuse**: the tables are free to use under CC BY 4.0, for a thesis, an article, a newsroom or a regulator;
- **to complete**: a flow that is missing, or an amount that has since been published, can be added and the whole
  study recomputed.

## What the data says, in one paragraph

The dataset holds 552 money flows between companies, 471 of them current on 1 December 2026, and 142 flows between
governments and these companies. Each flow has its source, its date (to the day when a source gives it), its status and its amount, or the mention "not
disclosed". The sellers' stakes in their customers cover 6.4% of the $3,136 billion of current purchases: the loop
exists, but it is small. Most of the money rests on promises made by two AI labs, OpenAI and Anthropic, and the
compute renters in the middle borrow to build. The report gives every number with its proof status: reported,
estimated or measured.

## The tables

GitHub shows every CSV file below as a searchable table: click one to browse it.

| table | rows | what it holds |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | 552 | every flow between two companies: who pays whom, purchase or investment, amount, year, status, source, calculation |
| [`data/flows_states.csv`](data/flows_states.csv) | 142 | every flow between a government (or a public fund) and a company |
| [`data/nodes.csv`](data/nodes.csv) | 80 | the companies: region, layer (hardware, compute, models, uses), market value with its source |
| [`data/external_anchors.csv`](data/external_anchors.csv) | 159 | numbers taken from outside the flows (filings, revenue, bond issuance), each with its source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | 206 | AI-related debt: bonds, loans, data-center vehicles, guarantees, with the exact wording of the source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | 203 | bond tranches copied from the pricing term sheets and issue notices |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | 38 | the lenders and their type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | 24 | maturity schedules from the filings |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | 7 | equity raised on public markets |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | 55 | operating cash flow and capital spending of Amazon, Alphabet, Microsoft, Meta and Oracle, quarter by quarter since 2024, from their SEC filings (rebuilt by `tools/sec_cash.py` from the XBRL facts saved in `data/sec/`) |

The column-by-column description is in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

The results computed from these tables are in [`results/`](results/): `measures.json` and `debt.json` hold every
headline number, `results/tables/` holds the tables the figures and the report read (round-trip pairs, exposure of
each seller, flows between layers and regions, debt by borrower and by lender, the 2,000 draws of each Monte Carlo
scenario).

## The figures

[`figures/`](figures/) holds the ten figures of the study in French and in English, each as SVG, PDF and PNG, and a
phone version (360 wide, `-mobile`) of the nine figures of the blog post. `make figures` redraws all of them from
the tables, with the code of this repository and no outside figure library: the SVG is written by hand
(`src/csai/svg.py`, `src/csai/figures.py`, `src/csai/figmobile/`), the logos are placed at equal visual weight,
measured on their ink (`src/csai/marks.py`), and rsvg-convert turns each SVG into PDF and PNG. The logos name the
companies, as a newspaper does.

| figure | file (English) |
|---|---|
| The AI money loop is open | [`figures/boucle-en.svg`](figures/boucle-en.svg) |
| What each round trip hands back to the seller | [`figures/aller-retour-en.svg`](figures/aller-retour-en.svg) |
| The loop measures barely move across the four assumptions, concentration swings widely | [`figures/robustesse-en.svg`](figures/robustesse-en.svg) |
| What the two labs promise to pay each year, against what they take in | [`figures/promesses-en.svg`](figures/promesses-en.svg) |
| Who carries the two labs' promises, relative to its own value | [`figures/exposition-en.svg`](figures/exposition-en.svg) |
| Public AI money enters at both ends of the chain | [`figures/etats-en.svg`](figures/etats-en.svg) |
| Two bubbles, two paths of the loss: where AI stands | [`figures/bulles-en.svg`](figures/bulles-en.svg) |
| Who borrows for AI, how much, and from whom | [`figures/dette-en.svg`](figures/dette-en.svg) |
| If OpenAI stopped paying: who is waiting for its money and what each one already owes | [`figures/chaine-en.svg`](figures/chaine-en.svg) |
| What the cloud giants take in and what they spend to build | [`figures/tresorerie-en.svg`](figures/tresorerie-en.svg) |

## Recompute everything

The measures, the debt layer and every number quoted in the report are recomputed from `data/` by the code in
`src/csai/`.

```bash
conda env create -f environment.yaml      # or: pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make all                                  # results/, results/debt/ and report/gen/*/nombres.tex
make figures                              # every figure, SVG, PDF and PNG (needs rsvg-convert and the fonts of fonts/)
make report                               # both PDF reports (needs TeX Live with LuaLaTeX and biber)
make check                                # consistency checks on every table of data/
```

- `src/csai/amounts.py` reads the amounts as written in the tables (`13`, `≈ 41/yr`, `up to 40`, `at least 110`,
  `≈ 5–10`, `n.d.`) into low, mid and high values with a proof status.
- `src/csai/measures.py` computes the round-trip share, the Finn cycling index, the exposure of each seller, the
  concentration of buyers and the Monte Carlo ranges.
- `src/csai/debt.py` computes the debt layer: totals, borrowers, lenders, collateral, maturities.
- `src/csai/figures.py` and `src/csai/figmobile/` draw the figures from `results/` and `data/`; no number is typed
  in them.
- `tools/sec_cash.py` rebuilds `data/hyperscaler_cash.csv` from the SEC's XBRL facts kept in `data/sec/`.
- `report/tools/gen_numbers.py` writes every number of the report as a LaTeX macro: the chapters never type a number
  that comes from the data.

## How to read an amount

Amounts are in billions of US dollars. A yearly amount (`/yr`) counts for one year in the headline results and for
five years in the robustness checks. "Low" keeps firm money only (a ceiling counts zero), "mid" is the headline the
source prints, "high" takes every ceiling at face value. An amount marked `≈` is an estimate: the `calculation_en`
column says how it was obtained and which assumptions it rests on.

## Licenses

- Code (`src/`, `tools/`, `report/tools/`, `report/build.sh`, `Makefile`): [BSD 3-Clause](LICENSE).
- Data, results, figures and report: [CC BY 4.0](LICENSE-DATA.md). Credit: Warith Harchaoui, *Does AI money go round
  in circles?*, deraison.ai, 2026.
- Logos (`data/logos/`) remain the trademarks of their owners; each file's origin and license is in
  [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv). Flags (`data/flags/`) are in the public domain
  ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Fonts (`fonts/`): Latin Modern, by the GUST e-foundry, under the
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Cite

See [CITATION.cff](CITATION.cff), or:

> Warith Harchaoui (2026). *Does AI money go round in circles?* deraison.ai.
> https://deraison.ai/en/blog/does-ai-money-go-round-in-circles

In BibTeX:

```bibtex
@misc{harchaoui2026aimoney,
  author       = {Harchaoui, Warith},
  title        = {Does {AI} Money Go Round in Circles?},
  year         = {2026},
  month        = dec,
  publisher    = {deraison.ai},
  howpublished = {\url{https://deraison.ai/en/blog/does-ai-money-go-round-in-circles}},
  note         = {Technical report, data and code: \url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}. Data CC BY 4.0, code BSD 3-Clause}
}
```

## A missing flow?

This study is only too glad to grow. Open an issue for a [missing flow](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) or
a [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), with its source, or write to Warith Harchaoui at
[warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). What makes a flow usable, and what happens next, is in
[CONTRIBUTING.md](CONTRIBUTING.md).
