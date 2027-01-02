# Methods

[🇫🇷 METHODE.md](METHODE.md) · [🇬🇧 METHODS.md](METHODS.md)

For each measure of the study, this note gives the formula, the assumptions and a worked example on real rows of
`data/`. It then describes how the data was gathered. The definitions come from the code of `src/csai/`, which
stays the reference when the two disagree. [RULES.md](RULES.md) gives the counting rules, which decide what becomes
a row. The tables reflect the census update of 28 December 2026.

## Words used throughout

- A **flow** is one known transfer of money between two companies, one row of
  [`data/flows_companies.csv`](data/flows_companies.csv). The payer is in `source`, the payee in `target`.
- Its **kind** is `purchase` (the payer buys goods or services) or `investment` (the money enters the payee's
  capital).
- A flow is **current** when its status is `active`, `reduced` or `announced`. Every measure of this note reads
  current flows only.
- Every amount has three **readings**. The **low** reading keeps firm money only, so a ceiling ("up to 40") counts
  zero. The **mid** reading is the figure the source prints. The **high** reading takes every ceiling at face value.
- The **proof** status of an amount is `reported` (published by a company, a regulator or the press, copied as is),
  `estimated` (calculated from published quantities, written « ≈ ») or `undisclosed` (the flow exists, its amount
  is not published, written `n.d.`).
- The **horizon** H says how many years a yearly amount counts for. Under **H1** a contract of "4 per year" counts
  4; under **H5** it counts 20. A one-off amount counts in full under both.

[`src/csai/amounts.py`](src/csai/amounts.py) turns each written amount into these numbers. `13` gives 13 at all
three readings. `up to 40` gives 0, 40 and 40. `≈ 5–10` gives 5, 7.5 and 10, with the proof status `estimated`.
`at least 110` gives 110 at all three readings, since nothing documents more.

## The worked example

Three companies serve as the example for the money measures: Nvidia (chips), OpenAI (models) and CoreWeave
(compute). Eight current flows link them in `data/`, read at the mid reading.

| flow | payer | payee | kind | written amount | mid value, H1 ($bn) |
|---|---|---|---|---|---|
| C175 | OpenAI | Nvidia | purchase | ≈ 200–250 | 225 |
| C185 | OpenAI | CoreWeave | purchase | up to ≈ 22.4 | 22.4 |
| C167 | CoreWeave | Nvidia | purchase | ≈ 13–18 | 15.5 |
| C012 | Nvidia | CoreWeave | purchase | 6.3 | 6.3 |
| C016 | Nvidia | OpenAI | purchase | ≈ 0.096–0.14/yr | 0.118 |
| C017 | Nvidia | OpenAI | investment | 30 | 30 |
| C013 | Nvidia | CoreWeave | investment | ≈ 2.35 | 2.35 |
| C186 | OpenAI | CoreWeave | investment | 0.35 | 0.35 |

The purchases among the three sum to $269.32 billion under H1, the investments to $32.70 billion. The numbers
below come from the study's own functions run on these eight rows alone. On the whole network the same formulas
give the headline results of `results/measures.json`.

## Round-trip share

**Question.** How much of what a seller sells comes back from money it invested in its own customer?

**Formula.** For each ordered pair of companies (a, b), I[a, b] is what a invested in b, P[b, a] what b paid a for
purchases. The round trip of the pair is the smaller of the two sums.

```text
round_trip(a, b) = min( I[a, b], P[b, a] )
round-trip share = sum over all pairs of round_trip(a, b) / sum of all current purchases
```

The **denominator** is the sum of all current purchases of the dataset at the chosen reading, by every buyer, not
the purchases of the pairs alone (`roundtrip_share_of_purchases` in `results/measures.json`). The same numerator
over all current investments gives `roundtrip_share_of_investments`. Several flows between the same two companies
are summed before the minimum is taken. An undisclosed amount counts zero. The share is given under H1 and H5, at
the low, mid and high readings (`deterministic` in `measures.json`).

**Assumption.** Each invested dollar comes back whole when the investee buys from its investor. The pairwise
bound is therefore an upper reading of the round trip. The Leontief reading below spreads the invested dollar
like the rest of the investee's money, which gives a lower figure.

**Example.** Nvidia invested 30 in OpenAI (C017) while OpenAI buys 225 from Nvidia (C175): the round trip is
min(30, 225) = 30. Nvidia invested 2.35 in CoreWeave (C013) while CoreWeave buys 15.5 from Nvidia (C167), so the
round trip is 2.35. OpenAI invested 0.35 in CoreWeave (C186) while CoreWeave buys nothing from OpenAI, so the round
trip is 0. Over the three companies, 32.35 / 269.32 = 12.0% under H1. Under H5 the yearly flow C016 counts 0.59
instead of 0.118, the purchases rise to 269.79 and the share stays at 12.0%.

**Two variants.** A **yearly** reading spreads each purchase promise over its duration: the published duration or
the time to a published end date (read by `csai.nature`), otherwise 3, 5 or 8 years. Stakes keep their full amount
(`roundtrip_variants.yearly`). A **guarantee** reading adds Nvidia's guarantee of OpenAI's leases (debt row D086)
to Nvidia's investment in OpenAI. The pairs of the whole network are listed in
`results/tables/roundtrip_pairs.csv`.

**On the published amounts alone.** Of the 2,457 current flows, 300 have a published amount (`reported`), 2,104 an
estimated one, 53 none. A variant recomputes the share with every estimated or undisclosed amount set to zero, on
both sides of the bound (`results/tables/roundtrip_published_only.csv`). That leaves 174 purchases and 115 stakes,
those of the funds set apart. At the mid reading under H1, the published round trip comes to $137.3 billion. Amazon
in OpenAI provides 50 of it, Google and Amazon in Anthropic 40 and 33. Over the $1,399.6 billion of published
purchases it makes 9.8%. Over all purchases, estimates included, it makes 3.7%, against 5.6% on all amounts. The
pairs of Nvidia and of Microsoft with OpenAI drop out, since OpenAI's purchases from them are all estimated. The
Monte Carlo draws, below, draw each range between its bounds, then multiply each of the 2,104 estimates by a
log-normal factor. There the share runs from 4.0% to 5.6% under `H1_zero`, with a median of 4.8%.

## Finn cycling index

**Question.** What share of all the money moving through the network moves in a loop?

**Formula** (Finn 1976; Ulanowicz 1986). F[j, k] is the money j pays k. The throughflow of company j is
T_j = max(inflow_j, outflow_j). The outside world closes the gap between the two sides: end customers, markets and
lenders bring money in, profits and wages take it out.

```text
Q[j, k] = F[j, k] / T_j              share of j's throughflow passed to k
N       = (I - Q)^-1                 every path, of every length
r_j     = (N[j, j] - 1) / N[j, j]    share of a dollar leaving j that ever comes back to j
FCI     = sum_j T_j r_j / sum_j T_j
```

The index is computed on all money (purchases plus investments, `fci_all_money`) and on purchases alone
(`fci_purchases_only`). A company with no throughflow is dropped before the inversion. A closed loop, two companies
paying each other the same sum with nothing else in or out, counts at its limit of 1.

**Example.** On all money, the throughflows are 31.4 for CoreWeave, 240.5 for Nvidia and 247.75 for OpenAI. The return
shares r_j are 2.6%, 13.7% and 12.2%. Weighted by throughflow they give an index of 12.3%. On purchases alone the
loop shrinks to 0.8%, because the purchases that run back down the chain are small: Nvidia's 0.118 to OpenAI (C016)
and 6.3 to CoreWeave (C012).

## Leontief reading

**Question.** Of every dollar a seller books, how much was paid, by any path, with money the seller invested
itself?

**Formula** (Leontief 1936). The output of company i is its throughflow on purchases,
T_i = max(sales_i, purchases_i). The technical coefficient A[j, i] = P[i, j] / T_i is what i buys from j per dollar
of its throughflow. The money entering i from outside the purchases of the network is e_i = T_i − sales_i (end
customers, investors, lenders, its own cash).

```text
L        = (I - A)^-1                       (L - I)[j, i]: sales j books, by every path, per dollar entering at i
phi[k,i] = I[k, i] / max(e_i, sum_k I[k, i]) share of the money entering i that is k's equity
back_k   = sum_i phi[k, i] * e_i * (L - I)[k, i]
Leontief round-trip share = sum_k back_k / sum of all purchases
multiplier                = sum of all purchases / sum_i e_i
```

Finn's N on purchases is the transpose of L. Finn reads its diagonal, the Leontief reading its columns.
`results/tables/leontief_sellers_H1.csv` gives one row per seller with sales, at mid under H1: `sales_bn` (its
sales in the network), `own_money_back_bn` (back_k) and `share` (back_k over sales).

**Assumption.** Money is fungible. The equity Nvidia puts into OpenAI is spent like every other dollar OpenAI
holds, so only part of it comes back to Nvidia.

**Example.** OpenAI sells almost nothing inside the three companies (0.118), so 247.28 of its 247.4 of throughflow
enters from outside. Nvidia's 30 is 30 / 247.28 = 12.1% of that money. Each dollar entering OpenAI becomes 0.973 of
sales for Nvidia by every path: 0.909 directly (225 / 247.4), the rest through CoreWeave. Nvidia's money back is
therefore 30 × 0.973 = 29.2. CoreWeave receives nothing from outside in this example (e = 0), so Nvidia's 2.35 in
CoreWeave brings nothing back. The Leontief round-trip share is 29.2 / 269.32 = 10.8%, against 12.0% for the pairwise
bound. The multiplier is 269.32 / 247.28 = 1.09.

## Monte Carlo draws

**Question.** How far do the measures move when each amount takes another plausible value?

**Method** (`Sampler` in [`src/csai/measures.py`](src/csai/measures.py)). Each draw values every current flow
once, in three steps, then recomputes the measures.

1. A ceiling, a range, a mixed amount or a partial amount whose high reading exceeds its low one is drawn at
   random, uniformly, between its low reading and its high reading. Every other amount keeps its mid value: an exact
   published amount stays fixed, as does a floor written "at least".
2. An estimated amount is multiplied by a log-normal factor of median 1 with σ = ln 2 / 1.645. Nine draws out of
   ten fall between half and twice the estimate.
3. An undisclosed amount gets zero in the setting `zero`. In the setting `impute` it takes the drawn value of a
   disclosed flow picked at random among the flows of the same kind between the same two layers (at least three of
   them, otherwise all disclosed flows of the same kind). A value imputed in one draw never feeds another flow of
   the same draw.

Four settings cross the two horizons with the two treatments: `H1_zero`, `H1_impute`, `H5_zero`, `H5_impute`. Each
setting runs 2,000 draws from a fixed seed, so two runs write the same files. The draws are in
`results/tables/montecarlo_H{1,5}_{impute,zero}.csv`, one row per draw. `measures.json` keeps the 5th percentile,
the median and the 95th percentile of each measure under `montecarlo`.

**Example.** C017 (Nvidia → OpenAI, 30, published) stays at 30 in every draw. C175 (OpenAI → Nvidia, ≈ 200–250) is
first drawn uniformly between 200 and 250, then multiplied by the log-normal factor: it falls between 110 and 450
in nine draws out of ten. C185 (OpenAI → CoreWeave, up to ≈ 22.4) is first drawn uniformly
between 0 and 22.4, then multiplied by the log-normal factor, since it is both a ceiling and an estimate. Outside
the three companies, C1006 (Nvidia → Victory Giant, `n.d.`) counts zero under `zero`. Under `impute` it borrows the
value of a disclosed purchase from one hardware company to another.

## Dependence in time

**Question.** If a supplier or a client vanished, how long would the company take to recover, against how long it
holds out?

**Formula** ([`src/csai/dependence.py`](src/csai/dependence.py)). For each current purchase, read in both directions
(the buyer's dependence on its seller, the seller's dependence on its client):

```text
dependence ratio = T_recovery / T_survival      both in days, on the dependant's side
```

T_recovery is the time the dependant needs to restore the service by its own means, without counting on the holder's
return. T_survival is the time it keeps operating once the cut is decided, never below one day. The durations come
from the supply-chain literature (Simchi-Levi, Schmidt and Wei, 2014; D. and E. Simchi-Levi, 2020; ISO 22301:2019).
Each one is a sourced row of [`data/dependence/`](data/dependence/), set by the stage of the holder in the chain
(thirteen stages, from materials and lithography to applications). T_recovery is drawn 2,000 times from a
triangular law on its low, mid and high values. T_survival is drawn from a log-uniform law between its low and high
values. The result is the median ratio, read by its order of magnitude. Below 1 the dependant recovers before it
runs dry. No aggregate of this module is expressed or weighted in dollars.

A buyer that already buys the same stage from another seller of the dataset shifts its volume there (row R11, 30 to
180 days) instead of building a new source. A seller's T_survival comes from its SEC filings when they allow it
(`vendor_survival.csv`: cash in months of expenses, then cash plus the order backlog its other clients hold).
Otherwise the count of its other clients sets it (rows V01 to V03).

**Example**, three companies around TSMC.

- Alchip on TSMC buys leading-edge wafers from no other foundry of the dataset. Its T_recovery is the time to
  obtain them from a new fab (row R07, 1,095, 1,640 and 2,190 days, anchored on TSMC's Arizona plant). Its
  T_survival is the stock of chips in the pipeline (row S08: 60 to 180 days, about 104 days in the middle of the
  log-uniform law). The ratio is near 1,640 / 104 ≈ 16, order of magnitude 1.
- AMD on TSMC already buys from other foundries of the dataset, so its T_recovery is row R11 (30, 60, 180 days).
  The ratio falls near 0.8, below 1.
- TSMC on Alchip, the seller's side, has many other clients (row V03: 365 to 1,825 days of survival) and replaces
  the lost demand in 90 to 365 days. The ratio is near 0.24.

`results/dependence/ratios_by_relation.csv` gives the drawn median of each relation. The stress test cuts several
links at once in four scenarios (OpenAI stops paying, TSMC stops, ASML's license refused, US cloud cut for European
clients). It then draws again, with the spare suppliers or clients that remain. `make dependence` recomputes it.

## Default cascade

**Question.** If an AI lab stopped paying the purchases it promised, which sellers would fail in turn? How much debt
would go into default?

**Scenarios.** OpenAI stops paying, Anthropic stops paying, both stop, or OpenAI pays only half. Each scenario is
run over a horizon of one or two years, with three levels of roll-over: the market renews 100%, 50% or 0% of the
principal falling due. Each combination runs 1,000 draws from a fixed seed.

**Rounds** ([`src/csai/cascade.py`](src/csai/cascade.py)). In each round every seller loses the yearly value of the
promises of the companies that no longer pay. A one-off promise is spread over its published duration or up to its
published end date, otherwise over five years (drawn between three and seven). Each seller hit is tested. A seller
that fails stops paying its own suppliers, whose losses open the next round. The cascade stops when a round brings no
new failure. A failure counts as caused by the shock only when the same draw, without the shock and with every
maturity rolled over, does not fail.

**Test on filed accounts.** A seller whose accounts are in
[`data/cascade/finances.csv`](data/cascade/finances.csv) fails when its cover falls below zero, over a horizon of h
years, every amount in billions of US dollars:

```text
cover = liquidity + h * k * OCF                   cash and liquid securities, plus the recurring operating cash flow
        - h * m * current_lost_net                the cash margin of the sales it loses today
        - h * s * firm_purchases * (1 - cancel)   the purchases it promised its own suppliers to serve the failed buyers
        - due(h) * (1 - refi)                     the principal falling due that the market does not roll over
        - guarantees                              what it pays under a guarantee of a failed borrower
        + raise * value * refi                    new money an open market lends it or buys in new shares
        + prepay * (1 - share)                    prepayments announced for the coming quarter, by the buyers still paying
```

OCF is the operating cash flow over the last four quarters, of which a share k between 50% and 100% recurs. The
margin m is OCF over revenue, bounded between 10% and 90%. The lost sales of today come from the seller's filed
backlog split client by client when it exists (`backlog_allocation.csv`), otherwise from a share of the lost
promises drawn between 0 and 50%. The share s is the part of the seller's received promises that the failed buyers
held. `due(h)` reads the maturity schedule the company filed, otherwise its counted debt instruments, spread between
their first and last maturities. These accounts come from the SEC for most sellers. Al Moammar (Tadawul), Larsen &
Toubro (SEBI filings, whole group) and Datasection (EDINET) take the same test on the accounts they file at home
([`data/cascade/finances_filed.csv`](data/cascade/finances_filed.csv)), converted at the ECB rate of the period end.

**Guarantees.** A guarantee counts at what it exposes at the end of the horizon, times the payout drawn. Where a
filing gives less than the cap, `data/debt/guarantee_exposure.csv` holds the exposure. Broadcom's residual value
guarantees of Anthropic's rack leases rise from 1.5 at 1 November 2026 to a peak of 28 (D362), or from nothing
deployed to a peak of about 40 (D148). The guarantees Nvidia gives OpenAI's leases (D086) take effect only from
February 2028, with the first of nine phases. Each of these guarantees covers only the gap between part of the
lease still owed and the resale value of the racks. Without such a row, the cap counts.

**When Broadcom pays its residual value guarantees.** Its 10-K (Note 14) and its 8-K of 27 October 2026 (Item 2.03)
set the trigger of D148 and D362. The guarantee pays when the lessee defaults on its lease while the racks are worth
less than what remains owed. Broadcom then owes 72.5% (D148) or 85% (D362) of the lease still owed, less what
re-letting or selling the racks brings in. This payment falls due at the lessee's default, without waiting for the end
of the lease as an ordinary residual value guarantee would. The 10-K still gives Broadcom remedies that delay or
shrink the payment. Broadcom keeps the right to assume the lease while it finds another lessee, to restructure it, to
resell the racks to the seller at a fixed price under conditions or to arrange their sale to a third party. The
central reading (`started`) counts only the leases commenced before the study date, the exposure filed at 1 November
2026 (zero for D148, 1.5 for D362). A lessee that stops paying is delivered no further racks, so no new lease
commences after its default. The share of the exposure paid within the horizon, drawn between 0 and 100%, stands for
the resale value of the racks, which the filings read do not price. The variants rerun the same draws of the scenarios
where Anthropic stops paying, with the market open then closed. The `to_date` variant raises the exposure to the study
date along the filed schedule (zero for D148, 7.0 for D362). The `filed` variant, the high case, counts what the
guarantees expose at the end of the horizon, as if each rack scheduled by then were delivered to a lessee that no
longer pays. The `none` variant calls neither guarantee within the horizon. Over one year with the market closed, when
OpenAI and Anthropic both stop paying, Broadcom fails in 1.2% of draws on the central reading, 2.2% in the
`to_date` variant, 46% in the `filed` variant, 1.0% in the `none` variant. When OpenAI alone stops paying, Broadcom
fails in 1.9% of draws, under a seed of its own. `results/cascade/guarantee_variants.csv` gives every company hit,
`guarantee_variants_scenarios.csv` the debt in default.

**Debt of the vehicles backed by the labs.** The debt in default counts the companies the shock brings down, the labs
of the shock left out. Anthropic borrows nothing in its own name. Off-balance project companies borrow 113 billion
dollars, at the mid reading, to buy the racks it rents or to build its campus. `data/debt/vehicle_rents.csv` gives the
share of each loan that no company but the failing lab repays. Google guarantees the rent that repays the senior loan
of the Hubbard campus (D149, 14.2), which counts for zero. The junior loan of the same campus (D150, 1.3) has no
guarantor and counts in full. The rack loan of June 2026 (D161, 34.5) is released in about sixteen stages. It counts
for 5% on the leases commenced at 1 November 2026, for 44% on the money released by the study date. The rack loan of
October 2026 (D162, 63) buys racks delivered from 2027. It counts for zero, because a lessee that stops paying is
delivered no racks. The Stargate campuses that Oracle leases for OpenAI stay out, because Oracle owes their rent
whether OpenAI pays or not. When Oracle fails, its debt in default holds them.

Over one year with the market closed, when OpenAI and Anthropic both stop paying, the debt in default comes to 31
billion dollars at the median and 173 at the 95th percentile. These vehicles add 3 to 16 billion. The total comes to
34 to 47 billion at the median, 176 to 190 at the 95th percentile. The low end is the central reading (`started`),
written to `scenarios.csv`. The high end takes the guarantees and the released money at the study date (`to_date`),
written to `guarantee_variants_scenarios.csv`. These amounts are owed, before anything the lenders recover.

**Concentration rule.** A compute company without published accounts (Nscale, Fluidstack, Lambda, Crusoe,
TensorWave, Vultr, Together, Hut 8, Cerebras, Volta, Start Campus, Yotta) fails when its failed buyers held at least
a share θ of the yearly promises it receives, with θ drawn between 40% and 60%. This rule measures concentration, not
cash. Every other company hit (a large group whose accounts are not in `finances.csv`, a user) loses revenue
without being tested.

**Customer advances** (rule 67 of [RULES.md](RULES.md)). Revenue a client pays in advance swells the operating cash
flow before any service is delivered. At Datasection, revenue received in advance for data centers not yet open made
15.8 of the 22.5 billion yen of operating cash flow in its half-year report (EDINET S100ZI74). The share k does not
correct a weight that large, so these advances leave the flow: 1.85 billion yen over four quarters instead of 17.6.
CoreWeave keeps its filed flow, because its advances follow deliveries already under way. Its announced prepayments
for the coming quarter (about $9 billion, column `prepay_next_bn`) enter the cover minus the failed buyers' share.
`results/cascade.json` also gives the result without them (`without_prepayments`). The limits of the study, in
README.md, flag these two treatments.

**Example**, three sellers of three kinds.

- CoreWeave takes the test on its 10-Q: revenue 9.886, OCF 7.197, liquidity 4.184, so m = 7.197 / 9.886 = 73%, plus
  9.0 of announced prepayments.
- Datasection takes the same test on its EDINET filings, with an OCF of about 0.012 instead of about 0.11 once
  the advances are out.
- Nscale has no published accounts. It fails in a draw when OpenAI and the other failed buyers held at least the
  drawn θ of its received promises.

**Assumptions without a source.** Each one is drawn in a range, then also run at its ends (`sensitivity.csv`). The
list gives them with their range: the duration of a promise whose length no source gives (3 to 7 years), the share
of a lost promise already in today's revenue (0 to 50%), the share re-let (0 to 50%) with its delay (0.5 to 1.5
years), k (50 to 100%). Then come the cancellable part of stranded purchases (0 to 50%), the payout of a guarantee
(0 to 100%), the new money of an open market (0 to 20% of the value), θ (40 to 60%), the useful life of a GPU taken
as collateral (3 to 6 years). The roll-over is not drawn, since it sets the scenario. The outputs are shares of
draws or quantiles, without a threshold or a verdict. `make cascade` recomputes it after the dependence.

## Debt readings

[`src/csai/debt.py`](src/csai/debt.py) reads [`data/debt/instruments.csv`](data/debt/instruments.csv). Each row has
a `layer`, which says what it is. A `debt` row is money owed today. An `undrawn` row is a committed line not drawn.
A `contingent` row is a guarantee, owed only if a borrower fails. A `lease_commitment` row gives the rents of leases
not yet started. Only `debt` rows with the status `active` are summed as debt. Each row also has an `ai_link`. A
`direct` row is tied to AI by its source (a GPU loan, a data-center vehicle, a bond whose issuer names AI capacity).
An `ai_era` row is a general bond or loan of a large spender issued since September 2025. A `legacy` row is older
debt of the same balance sheets.

```text
low  = direct rows at their low value (a ceiling counts zero)
mid  = direct and ai_era rows at their headline value
high = direct, ai_era and legacy rows at their high value, plus undrawn commitments
```

Guarantees and lease commitments are reported apart, never added. A foreign-currency amount is converted at the ECB
reference rate of the row's `as_of` date.

**Example**, three borrowers.

- Meta, D108 (construction loans for its Prometheus site, $3 billion, `direct`), counts 3 in all three readings.
- Broadcom, D178 (a bond of 4.5, `ai_era`), counts in the mid and high readings, zero in the low one. D179 (≈ 50.4 of
  older bonds, `legacy`) counts in the high reading alone.
- Crusoe, D075 (`undrawn`, up to 0.75 from Brookfield), counts in the high reading alone.

OpenAI's D086 (Nvidia's guarantee of its leases, up to 105, `contingent`) is listed apart in each reading.

## How the data was gathered

**Choosing the companies.** A company enters when it passes the written threshold of its layer.

- **Models.** It trains its own foundation models and has released one or raised at least $100 million.
- **Compute.** It has at least 100 MW of AI capacity tied to a commitment (financing, construction started or
  client signed), or has raised at least $500 million for AI compute. A colocation operator counts when a source
  names an AI tenant.
- **Hardware.** It has at least $1 billion of revenue or value, of which AI data centers make at least 20% or
  $1 billion.
- **Uses.** It is an AI application or platform worth at least $1 billion that buys, on a source, from a company
  already followed.

When a company publishes no AI share, a written estimate cross-checked by sources decides. The headquarters decide
the country: a regulatory filing first, the place of founding otherwise.

**Searching each zone.** The search went through each study zone in turn (United States, China, Europe, Japan,
Taiwan, South Korea, India, the Gulf…) from national rankings, stock-exchange listings and the local press, in the
language of the country. A company near the threshold went through a search for its missing figure before any
verdict. It enters on a published figure, or on an estimate with its method, or stays out with the record of what
was searched.

**Finding the flows.** For each company, the search covered its contracts, clients, investors and lenders. Sources
rank by trust. First come the filings a listed company makes to its market regulator (the SEC in the United States,
cninfo and HKEXnews in China, EDINET in Japan, DART and KIND in South Korea, MOPS in Taiwan, Companies House in the
United Kingdom, the Gulf exchanges), since the company answers for what it files. The company's own release comes
next, then reputable press when nothing official exists. A figure read in the press is looked up in the filing,
which replaces the article once found. A client or a direction of payment named by a single weak source needs a
second, independent one.

**Writing a flow.** The row records who pays, who is paid, the kind, the date (to the day when the source gives it),
the status (paid, signed, announced, in talks, ended) and the address of the source. The amount is written as the
source writes it, because "up to 40", "4 per year" and "at least 1" do not weigh the same. When no amount is
published, a written method estimates it if one applies (a unit price times a volume, a prorated share of a funding
round). The row then gives its calculation and a range, with `proof` = estimated, its `confidence` still saying how
sure the link itself is (rule 69). Otherwise
the row keeps `n.d.`: the link exists, its amount stays unknown.

**Reading the registers.** Filings that open only in a browser (MOPS, KIND, Tadawul, Tel Aviv's MAYA, SGXNet) were
read there at a human pace, one request at a time. DART, South Korea's register, forbids its viewer to robots
through its robots.txt and its API asks for a key that needs an account. South Korean reports were therefore read in
KIND, in the reports that SK Telecom and KT also file with the SEC, or on the companies' own sites. Part of EDINET
also asks for a key; its free document search served instead.

**Public money and debt.** Two separate tables complete the flows between companies.
[`data/flows_states.csv`](data/flows_states.csv) records the money of governments and public funds, read in
official texts. [`data/debt/instruments.csv`](data/debt/instruments.csv) records the AI-related debt with the
sentence of its source copied word for word.

**Checking.** After each search wave every row was reopened against its primary source. A reader who had not written
the rows drew flows at random to measure the error rate. After the merge of 15 December 2026, six of 25 drawn flows
had an error, none on who pays whom, all six corrected. `make check` then verifies that every company named exists,
that every written amount matches the numbers stored beside it, that every row has a source and a date.

**Recomputing.** The code of `src/csai/` rebuilds each measure of this note from these tables. A reader adds or
corrects a flow, runs the code again, then sees at once what moves in the results.

## Data collection and quality-assurance pipeline

1. **Universe and 197-country coverage.** Every candidate company from 82 source lists (`models`, `compute`, `hardware`, `uses`, `finance`) is tracked against `data/nodes.csv` and `data/excluded.csv`, with subsidiary and alias deduplication. All 197 countries and territories have been examined across the four core AI layers (55 tracked in `data/nodes.csv`, 142 examined with no entity meeting the inclusion thresholds).
2. **Primary-source-first hierarchy and estimation.** Regulatory filings (SEC EDGAR, CNINFO, TWSE/MOPS, EDINET, DART/KIND, AMF) take precedence over official press releases and annual reports, which take precedence over corroborated press. Every currency conversion uses the ECB reference rate on the date of the fact. When no amount is published, a written calculation with a low/high range sets `proof=estimated`, while `confidence` records the certainty of the link itself (not the precision of the estimate).
3. **Citation verification and Wayback archiving.** `tools/evidence_tables.py` builds `data/flows_evidence.csv` from batch verifications, requiring a verbatim quote and what it proves (`quote_of`: `amount`, `link`, or `input_data`). `tools/archive_sources.py` records Wayback Machine snapshots in `data/archive.csv`.
4. **Automated integrity gates and reproducibility.** Shared constants live in `src/csai/conventions.py`. `src/csai/amounts.py` enforces strict parsing (`ValueError` on malformed ranges), `tools/check_data.py` (`make check`) validates cross-table referential integrity across `nodes.csv`, `inclusion.csv`, `excluded.csv`, `flows_companies.csv`, `flows_states.csv`, `flows_evidence.csv`, and `debt/`, and `make verify` checks deterministic recomputation against `tests/results.sha256` (kept separate from `make everything` so the manifest is updated only intentionally via `make manifest`).
