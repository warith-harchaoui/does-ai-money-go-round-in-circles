# Does AI money go round in circles?

[🇫🇷](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/blob/main/README.md)

[![check](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/check.yml)
[![full](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/full.yml/badge.svg)](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/actions/workflows/full.yml)

<p align="center"><a href="figures/boucle-en.svg"><img src="figures/boucle-en.png" width="100%" alt="The AI money loop is open: purchases (blue) dwarf the sellers' stakes (orange) between models, compute and hardware"></a></p>

<p align="center"><em>The AI money loop is open: purchases (blue, $<!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3,700<!-- /n --> billion) dwarf the sellers' stakes in their customers (orange). Width is proportional to the amount.</em></p>

Nvidia invests in OpenAI, which buys its chips: does AI money just go round in circles? This repository holds the
data, the code and the figures behind the study that measures it, flow by flow, among <!-- n:nodes -->1,328<!-- /n -->
companies and funds in <!-- n:countries -->55<!-- /n --> countries, along with the governments that fund AI. The tables reflect the census update
of 27 December 2026, following version 2.0.0.

- [METHODS.md](METHODS.md) defines every measure with its formula, its assumptions and a worked example.
- [RULES.md](RULES.md) gives the counting rules, each with a row of `data/` that applies it.
- [CHANGELOG.md](CHANGELOG.md) records the changes from one version to the next.

## Why this repository exists

Every number of the study comes with its source, its proof status and its method. Readers use this
repository:

- **to check**: every number leads back to a row of a table, its source and its calculation, without taking
  anyone's word for it;
- **to recompute**: `make everything` rebuilds every result and every figure from the tables; a change of
  assumption shows at once which results move;
- **to reuse**: the tables are free to use under CC BY 4.0, for a thesis, an article, a newsroom or a regulator;
- **to complete**: a missing flow, or an amount published since, goes into the tables, then the whole study is
  recomputed.

## What the data says, in one paragraph

The dataset holds <!-- n:flows_companies -->2,699<!-- /n --> money flows between companies, <!-- n:flows_companies_current -->2,419<!-- /n --> of them current on 27 December 2026. Another <!-- n:flows_states -->390<!-- /n --> flows
run between governments and these companies. Each flow has its source, its date (to the day when a source gives it), its
status and its amount, or the mention "not disclosed". The sellers' stakes in their customers cover <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5.6<!-- /n -->% of the
$<!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3,700<!-- /n --> billion of current purchases. Two AI labs, OpenAI and Anthropic, account for <!-- n:results/measures.json:deterministic.H1_mid.labs_share_of_purchases|pct -->54.6<!-- /n -->% of these purchases.
The compute renters in the middle
borrow to build, $<!-- n:results/debt.json:totals.ai_debt.mid|int -->1,077<!-- /n --> billion of AI-related debt at the mid reading. Each number is marked as published,
estimated or not disclosed.

### Next to BIS Bulletin 137

The Bank for International Settlements also measures the circularity of AI money, on another base (Frost, Kansal,
Rishabh, Shreeti and Zhang, "Circular relationships among AI firms", BIS Bulletin no 137, 1 October 2026). Its sample
holds 1,246 AI firms with their PitchBook and FactSet deals of 2021 to 2025. Measured in dollars, 46.4% of the
investments between two AI firms go to a firm that also trades with its investor, in either direction, each round
counted whole. By count, 16.1% of these deals do. Under the BIS definition, <!-- n:results/measures.json:deterministic.H1_mid.investments_with_trade_share|pct -->80.9<!-- /n -->% of the dollars of current
investments in the census join two companies that also trade. By pair, <!-- n:results/measures.json:deterministic.H1_mid.investment_pairs_with_trade_share|pct -->17.1<!-- /n -->% of the investing pairs trade too
(`investments_with_trade_share` and `investment_pairs_with_trade_share` in `results/measures.json`). The shares by
count agree. The dollar shares differ, since the census values every commitment current in December 2026 while the
BIS adds up the disclosed value of rounds closed from 2021 to 2025. The <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5.6<!-- /n -->% above is a narrower reading. Of each
stake, it keeps only the part matched by what the customer buys from its investor, over the current purchases of the
census.

## The census

The study follows <!-- n:nodes -->1,328<!-- /n --> companies and funds in <!-- n:countries -->55<!-- /n --> countries across the study's <!-- n:zones -->18<!-- /n --> zones.
The United States accounts for <!-- n:nodes_in:usa -->521<!-- /n -->, Europe <!-- n:nodes_in:europe -->198<!-- /n --> and China <!-- n:nodes_in:chine -->217<!-- /n -->, including Hong Kong. The latest additions include
companies headquartered in South Africa, New Zealand, Bangladesh and Cyprus. Each company keeps both its country and its
study zone. A study zone is a country or a group of countries that the search covered as one batch.

A company enters when it passes the written threshold of its layer:

- **models**: it trains its own foundation models and has released one or raised at least $100 million;
- **compute**: at least 100 MW of AI capacity tied to a commitment (financing, construction started or client
  signed), or at least $500 million raised for AI compute, a colocation operator counting when a source names an
  AI tenant;
- **hardware**: at least $1 billion of revenue or value, with AI data centers making at least 20% of its revenue or
  $1 billion of it;
- **uses**: an AI application or platform worth at least $1 billion that buys, on a source, compute or models from a
  company already followed (for instance Palantir, Databricks, Cognition, Perplexity).

When a company publishes no AI share, an estimate with its written method decides, cross-checked by sources. The
headquarters decide the country: a regulatory filing first, the place of founding otherwise. Every value has its
source and its date. A value more than two years old is flagged as stale. Why each company is in and who stayed
out are in [`data/inclusion.csv`](data/inclusion.csv) and [`data/excluded.csv`](data/excluded.csv).

<!-- n:nodes_without_flows -->81<!-- /n --> of the companies appear in no flow between companies yet. They pass
the threshold of their layer, but no sourced flow links them to another company of the dataset so far. Most of
them make hardware (Daikin, Eaton, Texas Instruments, GlobalFoundries); others sell software or cloud services
(Adobe, IBM, Cloudflare). Thirteen have a row in `flows_states.csv` or `debt/instruments.csv`. The census keeps all
of them so readers can see where company flows remain undocumented.

The census grew from 80 companies on 14 December 2026 to its present size wave after wave, as
[CHANGELOG.md](CHANGELOG.md) tells.

## How the data was gathered

The study records every known transfer of money between the companies it follows: a purchase, a stake, a loan, a
grant. Each transfer is a **flow**, one row of a table.

**Where the flows come from.** For each company, the search covered its contracts, clients, investors and lenders,
in the language of its country. Sources rank by trust. First come the filings a listed company makes to its market
regulator (the SEC in the United States, cninfo in China, EDINET in Japan, DART and KIND in South Korea, MOPS in
Taiwan), since the company answers for what it files. The company's own release comes next, then reputable press
when nothing official exists. A figure read in the press is looked up in the filing, which replaces the article
once found. A client or a direction of payment named by a single weak source needs a second, independent one.

**What a flow records.** Each row records who pays and who is paid, whether it is a purchase or an investment, the
date (to the day when the source gives it), the status (paid, signed, announced, in talks, ended) and the address of
the source. The amount is written as the source writes it, because "up to 40", "4 per year" or "at least 1" do not
weigh the same.

**When no amount is published.** A row whose amount no method approaches keeps "not disclosed": the link exists, its
amount stays unknown. When a reasonable method exists, it gives an estimate, for instance a unit price times a
volume or a share of a funding round prorated among the known investors. The row then writes its calculation and
gives a range rather than an exact figure, with `proof` = estimated. Its `confidence` still says how sure the link
itself is (rule 69). An estimate gives way as soon as a published figure appears.

**Never counting the same money twice.** Money moving inside one group does not count. A loan from a public bank goes
into the debt, never also into the grants. An acquisition paid in shares creates no flow, because the shareholders'
investment in the target already counts that value. A flow stays with whoever received the money, even if another
company buys the recipient later. [RULES.md](RULES.md) gives every such rule with an example row.

**Public money and debt.** Two separate tables complete the flows between companies. One records the money of
governments and public funds, read in official texts. The other records AI-related debt (bonds, loans, guarantees,
promised rents) with the sentence of the source copied word for word.

**Checking.** After each search wave, every row is reopened against its primary source. A reader who did not write
the rows draws flows at random to measure the error rate. `make check` then verifies that every company named
exists, that every amount text matches the numbers stored beside it, that every row has a source and a date. How
each flow was checked is in [`data/flows_evidence.csv`](data/flows_evidence.csv), each correction made to a row
already published in [`data/errata.csv`](data/errata.csv). [METHODS.md](METHODS.md) describes the whole method.

## Published, estimated, not disclosed: by study zone

Only <!-- n:proof_pct:reported|int -->13<!-- /n -->% of the flows between companies have a published amount. We estimate <!-- n:proof_pct:estimated|int -->82<!-- /n -->% of them; <!-- n:proof_pct:undisclosed|int -->5<!-- /n -->% have no amount at all. The table gives, for each study zone, the share of its
flows whose amount is published, estimated or not disclosed. The last column gives the share whose source is a filing
with a market regulator or a stock exchange (SEC, cninfo, HKEXnews, EDINET, KIND, MOPS, Tadawul and the like). A flow
counts in the zone of its payer and in that of its payee, read in `nodes.csv`, so a flow between two zones counts in
both. Shares are computed on the number of flows, not on dollars.

<!-- table:zones -->
| study zone | flows | published | estimated | not disclosed | source is a filing |
|---|---|---|---|---|---|
| United States | 2,004 | 12% | 83% | 5% | 15% |
| China | 479 | 18% | 76% | 6% | 37% |
| Europe | 461 | 10% | 87% | 3% | 14% |
| Japan | 189 | 25% | 67% | 7% | 23% |
| Taiwan | 204 | 19% | 65% | 17% | 29% |
| South Korea | 171 | 11% | 84% | 5% | 35% |
| India | 68 | 10% | 81% | 9% | 1% |
| Israel | 36 | 8% | 86% | 6% | 11% |
| Canada | 66 | 3% | 95% | 2% | 27% |
| Gulf | 48 | 21% | 75% | 4% | 15% |
| Singapore | 34 | 12% | 88% | 0% | 18% |
| Southeast Asia | 19 | 11% | 89% | 0% | 26% |
| Australia and New Zealand | 37 | 22% | 78% | 0% | 46% |
| Latin America | 15 | 0% | 100% | 0% | 7% |
| Russia, Turkey | 3 | 0% | 100% | 0% | 0% |
| South Asia | 1 | 0% | 100% | 0% | 0% |
| Africa | 1 | 0% | 100% | 0% | 0% |
| **all flows** | **2,699** | **13%** | **82%** | **5%** | **20%** |
<!-- /table -->

Read on 27 December 2026 from `data/flows_companies.csv` and `data/nodes.csv`. In numbers of rows, SEC filings are
the largest group of sources (<!-- n:flows_sec -->303<!-- /n --> flows). As a share, flows touching the United States rest on a filing less often
than those touching China or South Korea. Every comparison between zones inherits this bias.

## The tables

GitHub shows every CSV file listed next as a searchable table: click its name to browse it.

| table | rows | what it holds |
|---|---|---|
| [`data/flows_companies.csv`](data/flows_companies.csv) | <!-- n:flows_companies -->2,699<!-- /n --> | every flow between two companies: who pays whom, purchase or investment, amount, year, status, source, calculation |
| [`data/flows_states.csv`](data/flows_states.csv) | <!-- n:flows_states -->390<!-- /n --> | every flow between a government (or a public fund) and a company |
| [`data/nodes.csv`](data/nodes.csv) | <!-- n:nodes -->1,328<!-- /n --> | the companies: study zone, country, layer (hardware, compute, models, uses), value with its source |
| [`data/inclusion.csv`](data/inclusion.csv) | <!-- n:data/inclusion.csv -->1,328<!-- /n --> | why each company is in: the threshold rule it passes, the figure that passes it, its source, whether it is an estimate |
| [`data/excluded.csv`](data/excluded.csv) | <!-- n:data/excluded.csv -->2,643<!-- /n --> | the companies examined and left out: the threshold missed, the figure found, the sources searched, the reason, the date |
| [`data/flows_evidence.csv`](data/flows_evidence.csv) | <!-- n:data/flows_evidence.csv -->3,089<!-- /n --> | how each flow of both flow tables was checked: kind of source, quoted sentence, verdict, date |
| [`data/errata.csv`](data/errata.csv) | <!-- n:data/errata.csv -->709<!-- /n --> | each correction made to a row already published: old value, new value, reason, source, date |
| [`data/archive.csv`](data/archive.csv) | <!-- n:data/archive.csv -->2,634<!-- /n --> | archived copies of the sources (Wayback Machine), filled one request at a time |
| [`data/external_anchors.csv`](data/external_anchors.csv) | <!-- n:external_anchors -->174<!-- /n --> | numbers taken from outside the flows (filings, revenue, bond issuance), each with its source |
| [`data/debt/instruments.csv`](data/debt/instruments.csv) | <!-- n:debt_instruments -->413<!-- /n --> | AI-related debt: bonds, loans, data-center vehicles, guarantees, with the exact wording of the source |
| [`data/debt/tranches.csv`](data/debt/tranches.csv) | <!-- n:debt_tranches -->408<!-- /n --> | bond tranches copied from the pricing term sheets and issue notices |
| [`data/debt/lenders.csv`](data/debt/lenders.csv) | <!-- n:debt_lenders -->82<!-- /n --> | the lenders and their type |
| [`data/debt/maturities.csv`](data/debt/maturities.csv) | <!-- n:data/debt/maturities.csv -->24<!-- /n --> | maturity schedules from the filings |
| [`data/debt/equity_raises.csv`](data/debt/equity_raises.csv) | <!-- n:data/debt/equity_raises.csv -->7<!-- /n --> | equity raised on public markets |
| [`data/hyperscaler_cash.csv`](data/hyperscaler_cash.csv) | <!-- n:hyperscaler_cash -->55<!-- /n --> | operating cash flow and capital spending of Amazon, Alphabet, Microsoft, Meta and Oracle, quarter by quarter since 2024, from their SEC filings (rebuilt by `tools/sec_cash.py` from the XBRL facts saved in `data/sec/`) |

The column-by-column description is in [DATA_DICTIONARY.md](DATA_DICTIONARY.md). `make counts` rewrites the row
counts of this README from `data/`.

The results computed from these tables are in [`results/`](results/). Every headline number is in `measures.json`
and `debt.json`. The tables the figures read are in `results/tables/` (round-trip pairs, exposure of each seller,
flows between layers and regions, debt by borrower and by lender, the 2,000 draws of each Monte Carlo scenario).

## The figures

[Open the full figure gallery](FIGURES.md).

[`figures/`](figures/) holds the eleven figures of the study in French and in English, each as SVG, PDF and PNG. Ten
of them, all but the robustness figure, also come in a phone version 360 wide (`-mobile`). The dependence and the
cascade add two figures each, in `figures/dependence/` and `figures/cascade/`. `make figures` redraws the eleven from
the tables with this repository's code, with no outside drawing library. The SVG is written by hand
(`src/csai/svg.py`, `src/csai/figures.py`, `src/csai/figmobile/`). The logos are placed at equal visual weight,
measured on their ink (`src/csai/marks.py`).
rsvg-convert then turns each SVG into a PDF and a PNG. As in a
newspaper, a logo names the company.

| figure | what it shows, in words | file (English) |
|---|---|---|
| The AI money loop is open | Purchases and stakes among the companies, grouped in four layers (hardware, compute, models, uses), with the outside money that enters. Purchases dwarf the sellers' stakes in their customers. | [`figures/boucle-en.svg`](figures/boucle-en.svg) |
| What each round trip hands back to the seller | For each pair where a seller holds a stake in its customer, what the customer buys from it, then the share of those purchases the stake covers. | [`figures/aller-retour-en.svg`](figures/aller-retour-en.svg) |
| The loop measures barely move across the four assumptions, concentration swings widely | Median and 90% interval of 2,000 draws for each of the four assumptions (one or five years for a yearly flow, undisclosed amounts at zero or imputed). | [`figures/robustesse-en.svg`](figures/robustesse-en.svg) |
| What the two labs promise to pay each year, against what they take in | OpenAI's and Anthropic's declared compute purchase commitments brought to a year, beside their annualized revenue. | [`figures/promesses-en.svg`](figures/promesses-en.svg) |
| The sellers that received the most promises from the two labs, relative to their own value | For each seller, the purchase promises received from OpenAI and Anthropic divided by its market value or last valuation, on a logarithmic scale. | [`figures/exposition-en.svg`](figures/exposition-en.svg) |
| Public AI money enters at both ends of the chain | Current flows from a state or a public vehicle to a company, by kind of money (grant, equity, loan, contract) and by layer. | [`figures/etats-en.svg`](figures/etats-en.svg) |
| Two bubbles, two paths of the loss: where AI stands | For the dot-com bubble of 2000, the crisis of 2008 and the AI of 2026: who finances, who bears the loss, how it spreads, what remains. | [`figures/bulles-en.svg`](figures/bulles-en.svg) |
| Who borrows for AI, how much and from whom | AI-related debt by borrower on a logarithmic scale, with small amounts in millions of dollars, lender shares, the share secured on chips or data centers and the share off balance sheet. | [`figures/dette-en.svg`](figures/dette-en.svg) |
| If OpenAI stopped paying: who is waiting for its money and what each one already owes | Seller by seller, OpenAI's current purchase promises, OpenAI's share of everything promised to that seller, the promise over the seller's value, then the AI-related debt the seller owes by type of lender. | [`figures/chaine-en.svg`](figures/chaine-en.svg) |
| What the cloud giants take in and what they spend to build | Every quarter since 2024, for Amazon, Alphabet, Oracle, Meta and Microsoft, the operating cash flow (bars) against the capital spending on land, buildings and servers (line), from their SEC filings. | [`figures/tresorerie-en.svg`](figures/tresorerie-en.svg) |
| Every advanced chip goes through ASML, little of its money does | What the hardware makers receive each year, then who pays ASML, from the current flows at their mid value. | [`figures/asml-en.svg`](figures/asml-en.svg) |
| The dependence ratio, relation by relation | For each current purchase, in both directions, the time to recover divided by the time to hold out (median of the draws), on a logarithmic scale. Below 1 the dependant recovers before it runs dry. | [`figures/dependence/ratios-en.svg`](figures/dependence/ratios-en.svg) |
| The Simchi-Levi stress test, four scenarios | For OpenAI stopping payment, TSMC stopping, ASML's license refused and US cloud cut for European clients, the survival and recovery times of the dependants hit, in days. | [`figures/dependence/stress-en.svg`](figures/dependence/stress-en.svg) |
| When OpenAI stops paying | Yearly revenue lost by each company hit, with the share of draws in which it fails within the year, for each share of maturing debt the market agrees to roll over. | [`figures/cascade/openai-en.svg`](figures/cascade/openai-en.svg) |
| The debt in default, scenario by scenario | Debt of the companies the shock brings down within the year, median of the draws with the range from the 5th to the 95th percentile; the failing lab's own debt is given apart. | [`figures/cascade/debt-en.svg`](figures/cascade/debt-en.svg) |

## The dependence ratio, in time

For each current purchase relation, in both directions, [`src/csai/dependence.py`](src/csai/dependence.py) computes
the dependence ratio T_recovery / T_survival: the time the dependant needs to get the service back without the holder's help,
over the time it keeps operating once the cut is decided. Both durations are in days and come from the supply-chain
literature (Simchi-Levi, 2014 and 2020; ISO 22301). No aggregate is expressed or weighted in dollars. The chain has
thirteen stages, from materials and lithography up to applications. The sourced durations are in
[`data/dependence/`](data/dependence/), the results in `results/dependence/`, the two figures in
`figures/dependence/`. Run `make dependence`. [METHODS.md](METHODS.md#dependence-in-time) works through an example.

## The default cascade, in money

[`src/csai/cascade.py`](src/csai/cascade.py) writes Steve Eisman's scenario as a simulation in dollars. A lab stops paying its purchase promises (OpenAI, Anthropic, both, or OpenAI paying only half). Each seller loses the yearly part of those promises. It defaults when its cash, liquid securities and operating cash flow no longer cover what it owes over one or two years. That sum adds up the margin it loses, the purchases promised to serve the failed client, the debt falling due that the market does not roll over, the guarantees called. A seller in default stops paying its own suppliers in turn. The simulation stops when no new default appears. The market's roll-over (100 %, 50 %, 0 %) sets the scenarios apart. The customer prepayments CoreWeave announced for the coming quarter count as cash, minus the failed buyers' share. The sellers that file outside the SEC (Al Moammar in Riyadh, Larsen & Toubro in India, Datasection in Tokyo) take the same test on their filed accounts, in [`data/cascade/finances_filed.csv`](data/cascade/finances_filed.csv). Larsen & Toubro answers with the accounts of the whole group, since its data-center subsidiary publishes no accounts of its own. At Datasection, the revenue received in advance for data centers not yet open leaves the operating cash flow, of which it made 89%. The compute renters without published accounts, Volta, Start Campus and Yotta among them, fail when their failed buyers hold at least half of the promises they receive. `results/cascade.json` also gives the result with CoreWeave's announced advances left out (`without_prepayments`). The simulation measures concentration and debt, not dependence in time. The sellers' accounts are in [`data/cascade/finances.csv`](data/cascade/finances.csv), the results in `results/cascade/`, the two charts in `figures/cascade/`. `make cascade` recomputes it. [METHODS.md](METHODS.md#default-cascade) gives the full test.

## Limits

For each known limit of the study, the paragraph states what was searched.

- **Most amounts are estimated.** Few flows between companies have a published amount. Most carry an estimate, some
  none at all (table above, recounted by `make counts`). The measures therefore give ranges. The Monte Carlo draws count the missing
  amounts as zero in one reading; in the other, each takes the published amount of a similar flow (same kind, same
  two layers).
- **South Korea without DART.** DART, the South Korean register, forbids its viewer to robots in its robots.txt. Its API asks for a key tied to an account.
  South Korean filings were read without a key, in KIND through a browser at a human pace and in the reports that SK Telecom and KT also file with the SEC
  (EDGAR). On 20 December 2026, 19 of the 36 rows that DART blocked rest on a filing; the others keep their press or company source.
- **Japan with part of EDINET.** EDINET's programming interface asks for a key. Its free document search served
  instead. Datasection's half-year report was read through it.
- **Taiwan by hand.** MOPS opens only in a browser. Its filings were read there, one request at a time.
- **Africa.** No company passes the threshold. Cassava Technologies (Cape Town) has neither closed $500 million of
  financing nor 100 MW; Igoudar Dakhla (Morocco, 500 MW) has neither closed financing nor a signed client. Kenya,
  Egypt, Nigeria and Rwanda gave no company at the threshold. Teraco is counted under its parent, Digital Realty.
- **Central Asia.** No company passes the threshold. Kazakhtelecom has deployed about 880 GPUs; Uzbekistan counts
  two clusters of about 1 MW each. Firebird, Nvidia's partner for Kazakhstan's planned data-center valley, is
  presented as an American company and belongs to the United States batch.
- **Turkey, one company.** VNGRS passes the threshold there: it pre-trained the Kumru language model from scratch.
  Turkcell stays out (50 MW, AI share not published); the BİLGE model comes from TÜBİTAK, a public body.
- **Latin America reduced to Brazil.** Six companies pass the threshold there, all of them Brazilian. In Mexico,
  Chile, Argentina, Colombia and Uruguay the AI capacity belongs to foreign operators. The local projects lack a
  commitment (KIO's QRO3, Fermaca's campus, Stargate Argentina, still a letter of intent).
- **Companies without flows.** <!-- n:nodes_without_flows -->81<!-- /n --> companies pass the threshold without any
  sourced flow to another company of the dataset yet (see [The census](#the-census)).
- **Customer advances treated two ways.** Datasection's advances leave its operating cash flow in the cascade,
  CoreWeave's stay, because CoreWeave's follow deliveries under way ([RULES.md](RULES.md), rule 67).
- **Logos.** Seven companies have no logo within reach without bypassing a protection: Kinsus, Eugene
  Technology, Powerleader, TARS, DataVolt, Qai, Element Labs. Seventy other companies, most of them added after
  15 December 2026, have no logo file yet.
- **Secret contracts.** A contract kept secret escapes the dataset, which sees only money that left a public
  trace.

## Recompute everything

The measures, the debt layer, the dependence and the cascade are recomputed from `data/` by the code in
`src/csai/`.

```bash
conda env create -f environment.yaml      # or: pip install -r requirements.txt
conda activate does-ai-money-go-round-in-circles
make everything                           # every result and every figure, then the fast tests (20 to 60 minutes)
make all                                  # results/ and results/debt/ only
make figures                              # every figure, SVG, PDF and PNG (needs rsvg-convert and the fonts of fonts/)
make check                                # consistency checks on every table of data/
make dependence                           # the dependence ratio in time: results/dependence/ and its figures
make cascade                              # the default cascade in money: results/cascade/ and its figures
make counts                               # rewrites the numbers and tables marked in the Markdown files
make test                                 # the tests; every file of results/ against its published hash
make test-fast                            # the tests without the recomputation of results/ (a minute)
```

- `src/csai/amounts.py` reads each amount as the tables write it (`13`, `≈ 41/yr`, `up to 40`, `at least 110`,
  `≈ 5–10`, `n.d.`). It gives each amount its low, mid and high values with its proof status.
- `src/csai/nature.py` labels each amount with its kind of money and its periodicity. For a commitment, it also gives
  the horizon (see [Nature and horizon of amounts](#nature-and-horizon-of-amounts)).
- `src/csai/measures.py` computes the round-trip share, the Finn cycling index, the exposure of each seller, the
  concentration of buyers and the Monte Carlo ranges.
- `src/csai/debt.py` computes the debt layer: totals, borrowers, lenders, collateral, maturities.
- `src/csai/figures.py` and `src/csai/figmobile/` draw the figures from `results/` and `data/`; no number is typed
  in them.
- `src/csai/i18n.yaml` holds every French and English text of the figures, one key per text; `src/csai/i18n.py`
  reads it (`tr(key, lang)`). Adding a language means adding one entry under each key.
- `tools/grand_continent/` draws the figures and reads the numbers of paper 2 for *Le Grand Continent*, whose text lives in another repository ([its README](tools/grand_continent/README.md)).
- `tools/sec_cash.py` rebuilds `data/hyperscaler_cash.csv` from the SEC's XBRL facts kept in `data/sec/`.
- `tools/vendor_survival.py` rebuilds `data/dependence/vendor_survival.csv` (sellers' cash and order backlog, in months) from the same `data/sec/`, plus three filings read by hand (Nebius, Nscale, Galaxy's data-center segment). It also rebuilds `data/dependence/backlog_allocation.csv`, the share of each seller's backlog held by each client.
- `src/csai/dependence.py` and `src/csai/cascade.py` compute the dependence ratio in time and the default cascade
  in money; `src/csai/figdependence.py` and `src/csai/figcascade.py` draw their figures.
- `tools/cascade_finances.py` rebuilds `data/cascade/finances.csv` (the sellers' revenue, operating cash flow and
  liquidity) from the same `data/sec/`. For the sellers that file outside the SEC, it starts from
  `data/cascade/finances_filed.csv`.

## How to read an amount

Amounts are in billions of US dollars. A yearly amount (`/yr`) counts for one year in the headline results and for
five years in the robustness checks. "Low" keeps firm money only (a ceiling counts zero), "mid" is the headline the
source prints, "high" takes every ceiling at face value. An amount marked `≈` is an estimate whose calculation and
assumptions are in the `calculation_en` column.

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

Among the current flows, mid reading, a yearly amount counted one year, $<!-- n:results/measures.json:amount_nature.by_nature_bn.paid|int -->905<!-- /n --> billion is paid, $<!-- n:results/measures.json:amount_nature.by_nature_bn.committed|int -->3,106<!-- /n --> billion
committed and $<!-- n:results/measures.json:amount_nature.by_nature_bn.announced|int -->214<!-- /n --> billion announced. A ceiling (“up to”) holds $<!-- n:results/measures.json:amount_nature.ceiling_bn|int -->731<!-- /n --> billion of these amounts, an estimate (“≈”)
$<!-- n:results/measures.json:amount_nature.estimated_bn|int -->2,471<!-- /n --> billion and yearly flows $<!-- n:results/measures.json:amount_nature.yearly_bn|int -->675<!-- /n --> billion. `results/measures.json` keeps these sums under `amount_nature`.

The measures and the cascade read every published duration and every published end date. A promise with neither a
duration nor an end date takes each calculation's convention: five years in the cascade, three, five or eight in
the measures.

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
- Data, results and figures: [CC BY 4.0](LICENSE-DATA.md). Credit goes to Warith Harchaoui,
  *Does AI money go round in circles?*, 2026.
- Logos (`data/logos/`) remain the trademarks of their owners; each file's origin and license is in
  [`data/logos/SOURCES.csv`](data/logos/SOURCES.csv), from Wikimedia Commons or from the company's own site. Flags
  (`data/flags/`) are in the public domain ([`data/flags/SOURCES.csv`](data/flags/SOURCES.csv)).
- Fonts (`fonts/`): Latin Modern, by the GUST e-foundry, under the
  [GUST Font License](fonts/GUST-FONT-LICENSE.TXT).

## Cite

See [CITATION.cff](CITATION.cff), or:

> Warith Harchaoui (2026). *Does AI money go round in circles?* Data and code, version 2.0.0.
> https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles

In BibTeX:

```bibtex
@misc{harchaoui2026aimoney,
  author       = {Harchaoui, Warith},
  title        = {Does {AI} Money Go Round in Circles?},
  year         = {2026},
  month        = dec,
  version      = {2.0.0},
  howpublished = {\url{https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles}},
  note         = {Data and code. Data CC BY 4.0, code BSD 3-Clause}
}
```

## A missing flow?

Open an issue for a [missing flow](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=missing-flow.yml) or a [correction](https://github.com/warith-harchaoui/does-ai-money-go-round-in-circles/issues/new?template=correction.yml), with its source, or write to Warith Harchaoui at [warithmetics@deraison.ai](mailto:warithmetics@deraison.ai). [CONTRIBUTING.md](CONTRIBUTING.md) describes what makes a flow usable and what happens next.
