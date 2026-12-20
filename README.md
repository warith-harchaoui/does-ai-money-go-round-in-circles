# Does AI money go round in circles?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)

<p align="center"><a href="figures/boucle-en.svg"><img src="figures/boucle-en.png" width="100%" alt="The AI money loop is open: purchases (blue) dwarf the sellers' stakes (orange) between models, compute and hardware"></a></p>

<p align="center"><em>The AI money loop is open: purchases (blue, $3,432 billion) dwarf the sellers' stakes in their customers (orange). Width is proportional to the amount.</em></p>

Nvidia invests in OpenAI, which buys its chips: does AI money just go round in circles? This repository holds the
data, the code and the figures behind the study that measures it, flow by flow, among 732 companies that make or buy
AI in 40 countries, along with the governments that fund them.

## Why this repository exists

Every number of the study comes with its source, its proof status and its method. This repository is what it
stands on:

- **to check**: every number can be traced back to a row of a table, its source and its
  calculation, without taking anyone's word for it;
- **to recompute**: `make all` rebuilds every result from the tables; changing an assumption shows at once what
  moves and what does not;
- **to reuse**: the tables are free to use under CC BY 4.0, for a thesis, an article, a newsroom or a regulator;
- **to complete**: a flow that is missing, or an amount that has since been published, can be added and the whole
  study recomputed.

## What the data says, in one paragraph

The dataset holds 1,503 money flows between companies, 1,316 of them current on 20 December 2026. Another 371 flows
run between governments and these companies. Each flow has its source, its date (to the day when a source gives it), its
status and its amount, or the mention "not disclosed". The sellers' stakes in their customers cover 5.9% of the
$3,432 billion of current purchases: the loop exists, but it is small. Most of the money rests on promises made by
two AI labs, OpenAI and Anthropic, which account for 58% of these purchases. The compute renters in the middle
borrow to build: $1,079 billion of AI-related debt, mid reading. Every number carries its proof status: published,
estimated or not disclosed.

## The census

Until 14 December 2026 the study followed 80 companies. A census merged on 15 December raised that to 553 in 29
countries. On 19 December the same thresholds were applied to every country. Each study zone was then searched again
for the companies the first pass had missed. Every company left out was examined once more: its missing figure was
sought in filings, results calls and the local press, or estimated by a written method when nothing was published.
The dataset now holds 732 companies in 16 study zones and 40 countries. The United States counts 210, China 130
(Hong Kong included), Europe 112, Japan 69, Taiwan 69, South Korea 47, India 16, Israel 15, Canada 14, the Gulf 12,
Singapore 12, Southeast Asia 9, Australia 8, Latin America 6 (Brazil only), Russia 2, Turkey 1. No company passes
the threshold in Africa, New Zealand or Central Asia.

A company enters when it passes the written threshold of its layer:

- **models**: it trains its own foundation models and has released one or raised at least $100 million;
- **compute**: at least 100 MW of AI capacity announced, or at least $500 million raised for AI compute, a
  colocation operator counting when a source names an AI tenant;
- **hardware**: at least $1 billion of revenue or value, with AI data centers making at least 20% of its revenue or
  $1 billion of it.

The headquarters decide the country: a regulatory filing first, the place of founding otherwise. Every value has its
source and its date; a value more than two years old says so. After the merge, a fresh reader reopened the
sources of 25 new flows drawn at random. Six had an error. None changed who pays whom. All six are corrected.

On 19 December 2026 a search wave added 275 flows between companies, 39 public-money rows and 17 debt rows. Each of
the 2,003 rows then in the dataset went back to its primary source: the regulatory filing (SEC, cninfo, HKEXnews,
EDINET, Companies House, the stock exchanges of the Gulf), the official text for public money, the issuer's own
filing for debt. Of these, 699 already rested on such a source. Another 86 had to be corrected, 3 removed (two contradicted by a
filing, one a duplicate), 196 moved from a press article to the filing. The 960 rows that no filing mentions, mostly
estimates or contracts too small to report, keep their source. Filings that open only in a browser (Taiwan's MOPS,
South Korea's KIND, Tadawul, Tel Aviv's MAYA, SGXNet) were read there at a human pace. For 62 the filing stayed out
of reach, mostly behind South Korea's DART, whose robots.txt forbids its viewer, or behind registers that ask for an
account.

On 20 December the search went back to the cases it had not yet reopened: 36 companies or flows in China, South
Korea, Taiwan, Europe, Japan and the United States. Eight companies enter, Cognition and Perplexity among the users
because they buy compute and models from the companies followed. The others stay out, each with the search that left
it out. DART blocked 36 rows. They were read again without a key, in KIND through a browser, in the reports that SK
Telecom and KT also file with the SEC, in the EDINET search that asks for no key. Nineteen now rest on a filing,
five were corrected there. An acquisition paid in shares counts once, in the investment the target's shareholders
had made in it.

## How the data was gathered

The study records each known transfer of money between the companies it follows: a purchase, a stake, a loan, a
grant. Each transfer is a **flow**, one row of a table.

**Where the flows come from.** For each company, the search covered its contracts, clients, investors and lenders,
in the language of its country. Sources rank by trust. The filings a listed company makes to its market regulator
come first, because the company answers for what it files. These regulators are the SEC in the United States,
cninfo in China, EDINET in Japan, DART and KIND in South Korea, MOPS in Taiwan. The company's own release comes
next, then reputable press when nothing official exists. A figure read in the press is then sought in the filing,
which replaces the article once found. A client or a direction of payment named by a single weak source needs a
second, independent one.

**What a flow records.** Each row names who pays and who is paid. It gives the kind of flow (purchase or
investment), its status (paid, signed, announced, in talks, ended), its date (to the day when the source gives it)
and the address of the source. The amount is written as the source writes it, because "up to 40", "4 per year" or
"at least 1" do not weigh the same.

**When no amount is published.** A row whose amount no method can approach keeps "not disclosed": the link exists,
its amount stays unknown. Where a reasonable method exists, the amount becomes an estimate, such as a unit price
times a volume, or a share of a funding round prorated among the known investors. The row then writes its
calculation, gives a range rather than an exact figure, with `proof` = estimated and `confidence` = low. An estimate
gives way as soon as a published figure appears.

**Never counting the same money twice.** Money moving inside one group does not count. A loan from a public bank goes
into the debt, not also into the grants. An acquisition paid in shares creates no flow, because the shareholders'
investment in the target already holds that value. Money goes to the company that received it, not to the company that later bought the recipient.

**Public money and debt.** Two separate tables complete the flows between companies. One records the money of
governments and public funds, read in official texts. The other records AI-related debt (bonds, loans, guarantees,
promised rents) with the sentence of the source copied word for word.

**Checking.** After each search wave, the rows are reopened against their primary source. A reader who did not
write them draws flows at random to measure the error rate. `make check` then verifies that each company named
exists, that each amount text matches the numbers stored beside it, that each row has a source and a date.

**Limits.** About half the flows have no published amount, so the measures give ranges. The Monte Carlo draws count
these amounts as zero in one reading. In the other, each takes the published amount of a similar flow, of the same
kind between the same two layers. American companies disclose more, so their flows rest more often on a filing.
Some registers stay closed without an account or a key, such as DART in South Korea or part of EDINET in Japan.
Their figures come through other routes, noted row by row. The study sees only the money that left a public trace:
a contract kept secret appears nowhere.

## The tables

GitHub shows every CSV file below as a searchable table: click one to browse it.

| table | rows | what it holds |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | 1,503 | every flow between two companies: who pays whom, purchase or investment, amount, year, status, source, calculation |
| [`data/flows_states.csv`](data/flows_states.csv) | 371 | every flow between a government (or a public fund) and a company |
| [`data/nodes.csv`](data/nodes.csv) | 732 | the companies: study zone, country, layer (hardware, compute, models, uses), value with its source |
| [`data/external_anchors.csv`](data/external_anchors.csv) | 174 | numbers taken from outside the flows (filings, revenue, bond issuance), each with its source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | 403 | AI-related debt: bonds, loans, data-center vehicles, guarantees, with the exact wording of the source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | 203 | bond tranches copied from the pricing term sheets and issue notices |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | 78 | the lenders and their type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | 24 | maturity schedules from the filings |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | 7 | equity raised on public markets |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | 55 | operating cash flow and capital spending of Amazon, Alphabet, Microsoft, Meta and Oracle, quarter by quarter since 2024, from their SEC filings (rebuilt by `tools/sec_cash.py` from the XBRL facts saved in `data/sec/`) |

The column-by-column description is in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

The results computed from these tables are in [`results/`](results/): `measures.json` and `debt.json` hold every
headline number, `results/tables/` holds the tables the figures read (round-trip pairs, exposure of
each seller, flows between layers and regions, debt by borrower and by lender, the 2,000 draws of each Monte Carlo
scenario).

## The figures

[`figures/`](figures/) holds the eleven figures of the study in French and in English, each as SVG, PDF and PNG. Nine
of them also come in a phone version 360 wide (`-mobile`). `make figures` redraws them from the tables with this
repository's own code, with no outside figure library. The SVG is written by hand (`src/csai/svg.py`,
`src/csai/figures.py`, `src/csai/figmobile/`). The logos are placed at equal visual weight, measured on their ink
(`src/csai/marks.py`), then rsvg-convert turns each SVG into a PDF and a PNG. As in a newspaper, a logo names the
company.

| figure | file (English) |
|---|---|
| The AI money loop is open | [`figures/boucle-en.svg`](figures/boucle-en.svg) |
| What each round trip hands back to the seller | [`figures/aller-retour-en.svg`](figures/aller-retour-en.svg) |
| The loop measures barely move across the four assumptions, concentration swings widely | [`figures/robustesse-en.svg`](figures/robustesse-en.svg) |
| What the two labs promise to pay each year, against what they take in | [`figures/promesses-en.svg`](figures/promesses-en.svg) |
| Who carries the two labs' promises, relative to its own value | [`figures/exposition-en.svg`](figures/exposition-en.svg) |
| Public AI money enters at both ends of the chain | [`figures/etats-en.svg`](figures/etats-en.svg) |
| Two bubbles, two paths of the loss: where AI stands | [`figures/bulles-en.svg`](figures/bulles-en.svg) |
| Who borrows for AI, how much and from whom | [`figures/dette-en.svg`](figures/dette-en.svg) |
| If OpenAI stopped paying: who is waiting for its money and what each one already owes | [`figures/chaine-en.svg`](figures/chaine-en.svg) |
| What the cloud giants take in and what they spend to build | [`figures/tresorerie-en.svg`](figures/tresorerie-en.svg) |
| Every advanced chip goes through ASML, little of its money does | [`figures/asml-en.svg`](figures/asml-en.svg) |

## The dependence ratio, in time

For each current purchase relation, in both directions, [`src/csai/dependence.py`](src/csai/dependence.py) computes
the dependence ratio T_recovery / T_survival: the time the dependant needs to get the service back without the holder's help,
over the time it keeps operating once the cut is decided. Both durations are in days and come from the supply-chain
literature (Simchi-Levi, 2014 and 2020; ISO 22301). No aggregate is expressed or weighted in dollars. The chain has
thirteen stages, from materials and lithography up to applications. The sourced durations are in
[`data/dependence/`](data/dependence/), the results in `results/dependence/`, the two figures in
`figures/dependence/`. Run `make dependence`.

## The default cascade, in money

[`src/csai/cascade.py`](src/csai/cascade.py) writes Steve Eisman's scenario as a simulation in dollars. A lab stops paying its purchase promises (OpenAI, Anthropic, both, or OpenAI paying only half). Each seller loses the yearly part of those promises. It defaults when its cash, liquid securities and operating cash flow no longer cover what it owes over one or two years. That sum gathers the margin it loses, the purchases promised to serve the failed client, the debt falling due that the market does not roll over, the guarantees called. A seller in default stops paying its own suppliers in turn. The simulation stops when no new default appears. The market's roll-over (100 %, 50 %, 0 %) sets the scenarios apart. The customer prepayments CoreWeave announced for the coming quarter count as cash, minus the failed buyers' share. The sellers that file outside the SEC (Al Moammar in Riyadh, Larsen & Toubro in India, Datasection in Tokyo) take the same test on their filed accounts, in [`data/cascade/finances_filed.csv`](data/cascade/finances_filed.csv). Larsen & Toubro answers with the accounts of the whole group, since its data-center subsidiary publishes no accounts of its own. At Datasection, the revenue received in advance for data centers not yet open leaves the operating cash flow, of which it made 89%. The compute renters without published accounts, Volta, Start Campus and Yotta among them, fail when their failed buyers hold at least half of the promises they receive. `results/cascade.json` also gives the result with CoreWeave's announced advances left out (`without_prepayments`). The simulation measures concentration and debt, not dependence in time. The sellers' accounts are in [`data/cascade/finances.csv`](data/cascade/finances.csv), the results in `results/cascade/`, the two charts in `figures/cascade/`. `make cascade` recomputes it.

## Recompute everything

The measures and the debt layer are recomputed from `data/` by the code in
`src/csai/`.

```bash
conda env create -f environment.yaml      # or: pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make all                                  # results/ and results/debt/
make figures                              # every figure, SVG, PDF and PNG (needs rsvg-convert and the fonts of fonts/)
make check                                # consistency checks on every table of data/
make dependence                           # the dependence ratio in time: results/dependence/ and its figures
make cascade                              # the default cascade in money: results/cascade/ and its figures
make test                                 # tests of csai.nature; every file of results/ against its published hash
```

- `src/csai/amounts.py` reads the amounts as the tables write them (`13`, `≈ 41/yr`, `up to 40`, `at least 110`,
  `≈ 5–10`, `n.d.`). It turns each into a low, a mid and a high value, with a proof status.
- `src/csai/nature.py` says what kind of money each amount is, its periodicity and the horizon of a commitment (see
  [Nature and horizon of amounts](#nature-and-horizon-of-amounts)).
- `src/csai/measures.py` computes the round-trip share, the Finn cycling index, the exposure of each seller, the
  concentration of buyers and the Monte Carlo ranges.
- `src/csai/debt.py` computes the debt layer: totals, borrowers, lenders, collateral, maturities.
- `src/csai/figures.py` and `src/csai/figmobile/` draw the figures from `results/` and `data/`; no number is typed
  in them.
- `src/csai/i18n.yaml` holds every French and English text of the figures, one key per text; `src/csai/i18n.py`
  reads it (`tr(key, lang)`). Adding a language means adding one entry under each key.
- `tools/sec_cash.py` rebuilds `data/hyperscaler_cash.csv` from the SEC's XBRL facts kept in `data/sec/`.
- `tools/vendor_survival.py` rebuilds `data/dependence/vendor_survival.csv`, eight sellers' cash and backlog in months, from the same `data/sec/`; it also rebuilds `data/dependence/backlog_allocation.csv`, the share of each seller's backlog held by each client.
- `src/csai/dependence.py` and `src/csai/cascade.py` compute the dependence ratio in time and the default cascade
  in money; `src/csai/figdependence.py` and `src/csai/figcascade.py` draw their figures.
- `tools/cascade_finances.py` rebuilds `data/cascade/finances.csv`, the sellers' revenue, operating cash flow
  and liquidity, from the same `data/sec/` and from `data/cascade/finances_filed.csv` for the sellers that file
  elsewhere.

## How to read an amount

Amounts are in billions of US dollars. A yearly amount (`/yr`) counts for one year in the headline results and for
five years in the robustness checks. "Low" keeps firm money only (a ceiling counts zero), "mid" is the headline the
source prints, "high" takes every ceiling at face value. An amount marked `≈` is an estimate: the `calculation_en`
column says how it was obtained and which assumptions it rests on.

## Nature and horizon of amounts

A sum of dollars sometimes means money already paid, sometimes a contract still to honor, sometimes a figure thrown
out on a stage. The dataset keeps them apart. [`src/csai/nature.py`](src/csai/nature.py) reads each flow's status,
amount and calculation note. It applies rules written in its code, in a fixed order, then the manual overrides of
[`data/flows_nature_overrides.csv`](data/flows_nature_overrides.csv). Each override cites its source and the words
that decide. The result, [`results/tables/flows_nature.csv`](results/tables/flows_nature.csv), is rebuilt by
`make results`.

- `amount_nature` is `paid`, `committed` or `announced`. A payment is a closed investment, a past or delivered purchase,
  or a yearly purchase measured on a past period. A commitment is a signed contract, a promise filed with a regulator, a
  lease or a tranche still to come. An announcement has no contract behind it: talks, letter of intent, memorandum of
  understanding, scale target, export license, bid.
- `periodicity` is `one_off`, `yearly` or `both`.
- `horizon_years` is the length of a commitment. `horizon_source` says where it comes from: `published` when a source
  states the duration, `end_date` when it gives the end date, `default` for the study's five years when neither is
  known.

Among the current flows, mid reading, a yearly amount counted one year, $634 billion is paid, $2,773 billion
committed and $218 billion announced. A ceiling (“up to”) holds $545 billion of these amounts, an estimate (“≈”)
$2,061 billion and yearly flows $381 billion. `results/measures.json` keeps these sums under `amount_nature`.

Since 14 December 2026 the measures and the cascade read every published duration and every published end date. A
promise without either falls back on their convention: five years in the cascade, three, five or eight in the
measures. Before that date they read a duration only when a note wrote it as “over 5 years” or “10-year”. Twenty
current purchases with a one-off amount gained a horizon, so the yearly round-trip share went from 16.6% to 15.0%.
The census merged on 15 December 2026 then brought it to 14.1%.

The figures of amounts (loop, round trips, promises, exposure, chain, ASML) share one visual code, written in
`src/csai/svg.py` (`nature_style`, `nature_bar`, `nature_band`) and `src/csai/figures.py` (`amount_label`,
`nature_legend`). A solid fill marks money paid. A light fill edged in the hue marks a promise under contract. A white
fill edged in the hue marks an amount with no firm money behind it: an announcement or the part of a promise above its
guaranteed minimum, such as a ceiling. The labels add “≈” when estimates make up at least half of an amount, “up to”
for a ceiling, “/yr” for a yearly flow and “over 5 yr” for the horizon of a commitment. No dashed line marks these
nuances, because a dash reads as a border and fades in print. The book's figure scripts import these functions or copy
them.

## Licenses

- Code (`src/`, `tools/`, `Makefile`): [BSD 3-Clause](LICENSE).
- Data, results and figures: [CC BY 4.0](LICENSE-DATA.md). Credit: Warith Harchaoui, *Does AI money go round in
  circles?*, 2026.
- Logos (`data/logos/`) remain the trademarks of their owners; each file's origin and license is in
  [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv), from Wikimedia Commons or from the company's own site. Flags
  (`data/flags/`) are in the public domain ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Fonts (`fonts/`): Latin Modern, by the GUST e-foundry, under the
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Cite

See [CITATION.cff](CITATION.cff), or:

> Warith Harchaoui (2026). *Does AI money go round in circles?* Data and code.
> https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles

In BibTeX:

```bibtex
@misc{harchaoui2026aimoney,
  author       = {Harchaoui, Warith},
  title        = {Does {AI} Money Go Round in Circles?},
  year         = {2026},
  month        = dec,
  howpublished = {\url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}},
  note         = {Data and code. Data CC BY 4.0, code BSD 3-Clause}
}
```

## A missing flow?

The study is only too glad to grow. Open an issue for a [missing flow](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) or
a [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), with its source, or write to Warith Harchaoui at
[warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). What makes a flow usable and what happens next are in
[CONTRIBUTING.md](CONTRIBUTING.md).
