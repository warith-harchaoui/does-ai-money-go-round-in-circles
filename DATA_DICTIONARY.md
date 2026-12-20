# Data dictionary

Every table of `data/` and `results/`, column by column. Amounts are in billions of US dollars. The tables of
`results/` are computed from `data/` by `make all`; nothing in `results/` is edited by hand.

## `nodes.csv` (724 rows, one per company)

| column | meaning |
|---|---|
| `id` | identifier used in every flow table |
| `label` | display name |
| `role_en`, `role_fr` | what the company does, as written in the dataset |
| `region`, `region_en` | study zone: usa, canada, inde, europe, golfe, chine, taiwan, coree, japon, singapour, israel, australie |
| `country`, `country_en` | country of the headquarters (the filing decides, else the founding place), same ids as `data/flags/` |
| `layer`, `layer_fr` | hardware / matériel, compute / calcul, models / modèles, uses / usages  |
| `layer_note` | why the layer was chosen |
| `value_measure` | market cap, valuation (last private round), last round (valuation not published: the amount raised, a floor), revenue, none |
| `value_bn_usd` | value in billions of US dollars, at `value_date` (closing prices of 2026-11-20 for listed firms) |
| `value_source_url` | source of the value |

## `flows_companies.csv` (one row per documented flow between two companies, 1,458)

| column | meaning |
|---|---|
| `flow_id` | stable identifier: C… and A… for company flows |
| `source`, `target` | who pays, who is paid: the buyer pays the seller, the investor pays the investee |
| `kind` | `purchase` (goods, services, compute, licenses) or `investment` (equity, convertible, committed stake) |
| `amount_text_en`, `amount_text_fr` | the amount exactly as the dataset writes it |
| `stock_low/mid/high` | one-off part of the amount, billions of US dollars |
| `yearly_low/mid/high` | yearly part, billions of US dollars per year |
| `disclosed` | False when the amount is not disclosed (« n.d. ») |
| `proof` | `reported` (published as is), `estimated` (« ≈ », an analyst's or our calculation), `undisclosed` |
| `bound` | `exact`, `ceiling` (« up to »), `floor` (« at least », « over »), `range`, `mixed`, `partial`, `with_high` (« X (up to Y) »: Y is only the high value) |
| `partial` | True when a disclosed part comes with an undisclosed part |
| `year` | year of the event the amount belongs to |
| `date` | most precise date of that event: `YYYY-MM-DD`, else `YYYY-MM`, else `YYYY` when no source gives more |
| `date_kind` | what the date marks: `announced`, `signed`, `closed`, `filed` (a filing, its period may be the year before), `reported` (first dated press report), `awarded` (public contract or grant) |
| `date_source_url` | the source that carries the date (often the row's own source) |
| `status` | active, reduced, announced, mentioned, talks, past |
| `current` | True for active, reduced and announced |
| `confidence` | high, medium, low: the dataset's confidence that the flow exists as described |
| `cross_border` | True when the two companies sit in different regions |
| `source_region`, `target_region`, `source_layer`, `target_layer` | copied from `nodes.csv` |
| `source_url` | the primary or press source |
| `calculation_en`, `calculation_fr` | how the amount was obtained |

**Low, mid, high.** Low keeps firm money only: a ceiling counts 0, a floor its floor, a range its bottom. Mid is the
headline the source prints (the ceiling for « up to », the middle of a range). High takes every ceiling at face
value. A floor stays at its floor in all three: nothing documents more.

**Yearly flows.** A yearly amount counts for H years. The dataset's convention is H = 1. Every result that depends
on H is given for H = 1 and H = 5 (the five-year span of the largest multi-year commitments).

## `flows_nature_overrides.csv` (manual overrides of the nature of an amount)

`csai.nature` derives the nature, periodicity and horizon of every company flow by rules; this table corrects the rows
the rules classify badly, one row per flow. An empty cell keeps the value of the rules.

| column | meaning |
|---|---|
| `flow_id` | the flow of `flows_companies.csv` |
| `amount_nature` | `paid`, `committed` or `announced` |
| `horizon_years`, `horizon_source` | the horizon in years and its origin (`published`, `end_date`, `default`, or `none` to remove it) |
| `source_url` | the source of the flow |
| `quote` | the words that decide, copied from the flow's `calculation_en`, which quotes or reads the source (`make check` finds them there) |
| `reason` | why the rules got it wrong |

## `results/tables/flows_nature.csv` (one row per company flow, 1,458)

Written by `make results` (`csai.nature`). The columns copied from `flows_companies.csv` keep their meaning.

| column | meaning |
|---|---|
| `amount_nature` | `paid` (money already paid: a closed investment, a past or delivered purchase, a yearly purchase measured on a past period), `committed` (a promise to pay: a signed contract, a filed commitment, a lease, an investment tranche still to come), `announced` (no contract: talks, letter of intent, memorandum, scale target, export license, bid) |
| `nature_rule` | the rule that gave the nature, `r1` to `r6` (stated in `csai.nature.nature`), or `override` |
| `bound`, `proof` | as in `flows_companies.csv`: a ceiling is `ceiling` (or `mixed` with an « up to » part), an estimate is `estimated` |
| `periodicity` | `one_off`, `yearly`, `both`, empty when the amount is not disclosed |
| `horizon_years` | length of a promise in years, empty when it does not apply (a paid amount, a yearly flow with no stated term) |
| `horizon_source` | `published` (a source states the duration), `end_date` (a source gives the end date; the horizon runs from the flow's `date`), `default` (no source gives either: the study's five years), empty. `csai.cascade` and `csai.measures` read the `published` and `end_date` horizons, never the `default` one |

`results/measures.json` sums the current flows under `amount_nature`, mid reading, a yearly amount counted one year,
in billions of US dollars. `by_nature_bn` and `by_nature_n` give the sums and counts by nature,
`by_nature_and_kind_bn` splits them by kind of flow. `ceiling_bn`, `estimated_bn` and `yearly_bn` give what rests on a
ceiling, on an estimate and on yearly flows. The three sometimes overlap. `crosstab_bn` crosses each of them with the
nature.

## `flows_states.csv` (one row per flow involving a state or a public vehicle, 369)

| column | meaning |
|---|---|
| `flow_id` | S001 to S136 (stable identifiers) |
| `country`, `country_en`, `country_fr` | the country (or the EU) |
| `vehicle`, `vehicle_en`, `vehicle_fr` | the government, ministry, public bank or sovereign fund that pays |
| `company` | the company id (or `etats_unis`, `campus` for a state-to-state or a public project) |
| `direction` | pays_vers_entreprise (state pays a company), entreprise_vers_pays, pays_vers_pays |
| `kind` | purchase or investment, as in the company table |
| `nature_en`, `nature_fr` | grant, government contract, equity stake, listed portfolio holding, national total… |
| `money_type` | our five classes: `subsidy`, `public_purchase`, `equity_or_commitment`, `portfolio`, `national_purchases` |
| amount columns | as in the company table |
| `year`, `date`, `date_kind`, `date_source_url` | as in the company table |
| `status`, `current`, `confidence`, `source_url`, `note_en`, `note_fr` | as in the company table |

`national_purchases` is not public money: it is what a country's firms buy from foreign sellers, summed from the
sellers' own geographic revenue disclosures (China, ten sellers). It is kept apart in every count of public money.

## `external_anchors.csv` (159 rows, numbers taken from outside the flows)

| column | meaning |
|---|---|
| `key` | name used by the code (for instance `openai_run_rate`, `hyperscalers_bonds_2026`) |
| `value`, `unit` | the number and its unit (bn USD, share, count…) |
| `date` | the date the number refers to |
| `proof` | `reported` or `estimated`, as in the flow tables |
| `source_title`, `source_url` | the filing, release or article |
| `quote_or_note` | the sentence of the source, or how the number was read |

## `hyperscaler_cash.csv` (55 rows, one per company and quarter since 2024)

Rebuilt by `python tools/sec_cash.py` from the XBRL company facts of the SEC saved in `data/sec/` (fetched on
3 December 2026). A 10-Q's cash-flow statement runs from the start of the fiscal year: a quarter is the three-month
amount when one is filed, else the year-to-date amount minus that of the quarter before.

| column | meaning |
|---|---|
| `company` | the node of the dataset (`google` for Alphabet) |
| `filer` | the company that files with the SEC |
| `period_end` | last day of the fiscal quarter (Oracle's quarters end in February, May, August and November) |
| `ocf_bn` | net cash provided by operating activities, bn USD |
| `capex_bn` | purchases of property and equipment as filed, gross, bn USD (finance leases left out) |
| `fcf_bn` | `ocf_bn` minus `capex_bn` |
| `capex_concept` | the XBRL concept read for `capex_bn` |
| `form`, `accession`, `source_url` | the last filing that reports the quarter, and its folder on EDGAR |

## `results/`

`results/measures.json` holds every headline number, with the conventions above.
`results/tables/*.csv` hold the tables the figures read. `results/tables/montecarlo_*.csv` hold
the 2,000 draws of each uncertainty scenario (seed 20261122). `results/tables/lab_chain_H1.csv` gives, for each of
the two labs and each seller it buys from, what the lab promises (`promised_mid`, `promised_low`, one year for yearly
contracts), the lab's share of everything the buyers in the dataset promise that seller (`share_of_seller_inflow`)
and the promise over the seller's value (`promised_over_value`).


## `debt/instruments.csv` (403 rows, one per debt instrument, facility, guarantee or lease commitment)

| column | meaning |
|---|---|
| `debt_id` | D001 to D100 |
| `final_borrower` | the company whose AI capacity the money builds and whose payments repay it: a node id of `data/nodes.csv`, or `undisclosed` when the borrower is not named |
| `borrower_vehicle`, `vehicle_label` | the legal borrower when it is a vehicle (joint venture, SPV, developer, miner), else empty |
| `instrument` | the kind of instrument, as a code: bonds (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), loans (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), supplier and customer credit (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), guarantees (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) and `lease` |
| `layer` | `debt` (owed today: the only layer ever summed as debt), `undrawn`, `contingent` (guarantee), `lease_commitment` (rents of leases not yet commenced), `repaid`, `converted`, `talks` |
| `ai_link` | `direct` (GPU loan, data-center vehicle, neocloud or lab debt, or a bond its issuer tied to AI capacity), `ai_era` (general-purpose debt of a large spender issued since Sept. 2025), `legacy` (older debt of the same balance sheet) |
| `lender_id`, `lender_type` | the lender (see `lenders.csv`) and its role on this row: bank, private_credit, bond_market, supplier, lessor, vehicle, undisclosed |
| `private_placement` | True for Rule 144A or privately placed bonds (often anchored by an asset manager) |
| `lenders_named` | the banks or investors the source names |
| `amount_text`, `currency` | the amount as the source gives it, in its currency (USD unless stated) |
| `as_of` | date of the amount; foreign currencies are converted at the ECB rate of that date; the Gulf currencies pegged to the dollar (Saudi and Qatari riyals, UAE dirham, Bahraini dinar, Omani rial), which the ECB does not publish, at their fixed peg |
| `issue_date`, `maturity`, `maturity_first`, `maturity_last` | dates as published; first and last maturity years |
| `tranche_keys` | links to `tranches.csv` (`;`-separated) when the term sheet gives every tranche |
| `coupon_or_margin` | coupon, spread or effective rate when published |
| `collateral` | none, gpu, data_center, equipment, leases, shares, cash, all_assets, undisclosed, or a short description when the security is specific (for instance the chips and the leases they serve) |
| `guarantor` | who guarantees (Meta's residual value guarantee, Google's backstops, Nvidia's guarantee) |
| `off_balance` | True when the debt is not on the final borrower's balance sheet |
| `recourse_to_final_borrower` | full, limited, none, or the form of recourse |
| `status`, `confidence` | active, repaid, talks; high, medium, low |
| `source_type` | `primary` (filing, term sheet, issuer or lender release) or `press` |
| `quote_checked` | `document_read` (the page was opened) or `search_snippet` (quote from a search result) |
| `source_title`, `source_url`, `source_date`, `quote` | the source and a short exact quotation |
| `note_en`, `note_fr` | how the amount was obtained, in English and in French |

## Other debt files

| file | content |
|---|---|
| `lenders.csv` | 78 lenders: id, label, default type, region, `dataset_node` when the lender is one of the 724 companies |
| `tranches.csv` | 203 bond tranches copied from the term sheets and issue notices: issuer, offering date, currency, maturity year, floating, principal (bn, local currency), coupon |
| `maturities.csv` | principal repayment schedules of the filings (Oracle, CoreWeave, Meta, SpaceX) |
| `equity_raises.csv` | equity sold on public markets by the same companies (not in the dataset), for the debt-equity comparison |

## `results/debt/`

`instruments.csv` adds to `data/debt/instruments.csv` `stock_low/mid/high` (local currency), `proof` (`reported`,
`reported_converted`, `estimated`), `bound`, `usd_per_unit`, `bn_low/mid/high` (US dollars), `counted` (layer debt and
status active), `due_before_2031_share` (from the tranches, else from the maturity years, else empty), `issue_year`.
`tranches.csv` adds the dollar value at issue. `lenders.csv` adds the mid amount each lender holds.

## `results/debt.json` and the debt tables

`debt.json`: totals (low, mid, high), per borrower, shares (collateral, off balance, private credit, lender type,
instrument), lenders, maturities, GPU-secured debt against a GPU life of 3 to 6 years, contingent guarantees, leases not
commenced, debt against equity and a cross-check with the BIS Bulletin 140. Tables: `debt_by_borrower.csv`,
`debt_by_lender.csv`, `debt_by_lender_type.csv`, `debt_by_collateral.csv`, `debt_by_instrument.csv`,
`debt_maturities_rows.csv`, `debt_maturities_filings.csv`, `debt_gpu_tenor.csv`, `debt_contingent_leases_undrawn.csv`,
`debt_vs_equity.csv`.

## `dependence/` (the dependence ratio, in time)

The dependence ratio of a dependant on a holder is `T_recovery / T_survival`. Both durations are in days and both are
counted on the dependant's side. `T_recovery` is the time the dependant needs to get the service back without the
holder's help (another seller, its own capacity, or giving the service up), without counting on the holder's return.
`T_survival` is the time it keeps operating once the cut is decided (stock, installed base, notice, contracts in
force), one day at least. The names come from Simchi-Levi, Schmidt and Wei (time to recover, HBR, 2014), from David
and Edith Simchi-Levi (time to survive and the stress test, HBR, 2020) and from ISO 22301:2019 (recovery time
objective, maximum tolerable period of disruption). The ratio has no threshold. It is read by its order of magnitude.
The lower, the better.

**No indicator, aggregate or ranking of this folder is expressed or weighted in dollars.** The amounts of
`flows_companies.csv` only select the current purchase relations. Aggregates count relations or summarize durations.
The seller's dependence on its client is not the concentration risk (the share of a seller's revenue held by few
clients), which `results/tables/seller_concentration.csv` measures in money and which this folder leaves untouched.

| file | one row per | columns |
|---|---|---|
| `stages.csv` | actor of `nodes.csv` | `node`, `stage` (materials, lithography, equipment, foundry, memory, chip_design, systems, power_cooling, datacenter_host, cloud, model, data_services, application), `note_en`, `note_fr` |
| `recovery_times.csv` | recovery duration | `id`, `scope` (`stage`: the default of a stage; `shift`: moving volume to a seller of the same stage already in use; `case`: an observed or declared case kept as an anchor), `stage`, `case_en`, `case_fr`, `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status` (observed, declared, estimated), `money_not_limiting` (True when more money would not shorten the duration), `basis_en`, `basis_fr`, `source_url` |
| `survival_factors.csv` | survival mechanism | `id`, `side` (buyer, seller, reference), `stage`, `mechanism_en`, `mechanism_fr`, `t_survival_low_days`, `t_survival_high_days`, `status`, `basis_en`, `basis_fr`, `source_url` |
| `seller_recovery_times.csv` | stage of the seller | time to replace a lost client's demand or to reduce capacity: `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status`, `basis_en`, `basis_fr` |
| `vendor_survival.csv` | seller filing with the SEC | a seller's survival when it loses a client, from its latest quarterly filing (written by `tools/vendor_survival.py` from `data/sec/`): `vendor`, `covered` (no: `reason_en`, `reason_fr` say why), `period_end`, `form`, `period_months`, `cash_months` (unrestricted cash ÷ monthly expenses, revenue minus operating income), `backlog_months` (remaining performance obligations or lease payments still to be received, the larger, ÷ monthly revenue), `backlog_concept`, the amounts behind both (`cash_bn`, `monthly_expenses_bn`, `monthly_revenue_bn`, `backlog_bn`, billions of USD, for checking only), `accession`, `source_url` |
| `backlog_allocation.csv` | (client, covered seller) pair | the share of the seller's filed backlog that leaves with that client (written by `tools/vendor_survival.py`): `buyer`, `seller`, `allocation_rule` (`contract`: the client's contract is known; `revenue_share`: the filing names its share of revenue, applied to the backlog; `equal`: what the first two rules leave, shared equally among the remaining clients), `contract_bn`, `revenue_share`, `lost_backlog_bn` (bounded by the backlog), `whole_amount` (`yes`: the dates do not separate the part of the contract the filed backlog holds, so the whole amount is taken), `allocation_source` |
| `holder_returns.csv` | cut decided by a holder | `holder`, `dependant`, `resource`, `cut_date`, `return_date`, `days`, `scope_en`, `scope_fr`, `source_url`; the holder's return is recorded here and never enters the ratio |
| `SOURCES_METHOD.csv` | method reference | `key`, `url` |

`python -m csai.dependence` (or `make dependence`) writes `results/dependence/`:

| file | content |
|---|---|
| `ratios_by_relation.csv` | both directions of each current purchase relation: `dependant`, `holder`, `direction` (`buyer_on_seller`, `seller_on_client`), `stage` (the seller's), regions, `alternatives` (other sellers of that stage already used by the buyer, or other clients of the seller), the rows of `data/dependence` used, medians of both durations, `ratio_p10`, `ratio_p50`, `ratio_p90`, `order_of_magnitude` (`floor(log10(ratio_p50))`), `deprivation_p50_days` (recovery minus survival, zero when survival is longer), `share_draws_recovery_exceeds_survival`, `allocation_rule` (seller's side of a covered seller: the rule that gave the lost client's backlog) |
| `relations_by_order_of_magnitude.csv` | count of relations per direction and order of magnitude |
| `ratios_by_stage.csv` | per direction and stage: count of relations, median ratio, median durations, count of exposed dependants |
| `european_dependants.csv` | European dependants, per direction and holder region: count of relations, median ratio |
| `stress_test.csv`, `stress_relations.csv` | the four scenarios (OpenAI default, TSMC halt, ASML licence refused, US cloud cut for European clients), each cut at once and redrawn with the alternatives that remain; a dependant is exposed when its recovery is longer than its survival |
| `allocation_sensitivity.csv` | per covered seller, its seller-side relations drawn under the allocation of `backlog_allocation.csv` and under the former equal share: relations above 1, median ratio, median survival, count of relations per rule |

`results/dependence.json` holds the counts and the stress test. Each duration is drawn 2,000 times (triangular law for
recovery, log-uniform law for survival, seed 20261209).

## `cascade/` (the default cascade, in money)

A measure of concentration and debt, distinct from the dependence ratio of `dependence/`.

| file | one row per | columns |
|---|---|---|
| `finances.csv` | seller with filed accounts | written by `tools/cascade_finances.py` from `data/sec/` and from `finances_filed.csv` (converted at the ECB rate of the period end): `company` (node), `filer`, `period_end`, `span` (last four quarters, or last fiscal year), `revenue_bn`, `ocf_bn` (net cash from operating activities), `cash_bn` (cash and cash equivalents), `liquidity_bn` (cash plus short-term investments or current marketable securities), `cash_date`, `form`, `accession`, `source_url`, `prepay_next_bn` (customer prepayments and deposits announced for the coming quarter, CoreWeave only), `prepay_source_url`; billions of USD |
| `finances_filed.csv` | seller filing outside the SEC (Al Moammar, Larsen & Toubro, Datasection) | entered by hand from the filed accounts: `company`, `filer`, `period_end`, `span`, `currency`, `revenue_m`, `ocf_m`, `cash_m`, `liquidity_m` (millions of the filing's currency), `cash_date`, `form`, `source_url`, `quote` |

`python -m csai.cascade` (or `make cascade`) writes `results/cascade/` and `results/cascade.json`:

| file | content |
|---|---|
| `scenarios.csv` | per scenario (`openai`, `anthropic`, `both`, `openai_half`), horizon (1, 2 years) and roll-over level (`refi`: 1, 0.5, 0): companies brought down (`n_failed_p5`, `_p50`, `_p95`), rounds, share of draws in which Nvidia, AMD or Broadcom fails, the failing lab's own debt, the debt in default (low, mid, high readings of `results/debt.json`), its part without published holders, off balance sheet, owed to European lenders, owed by European borrowers, secured by GPUs and left uncovered by GPUs valued over 3 to 6 years (median, plus the mean, steadier when a borrower fails in about half the draws), then the yearly revenue lost by layer (billions of USD) |
| `firms.csv` | per scenario, horizon, roll-over level and company hit: `share_failed` (share of draws in which the shock brings it down), `share_failed_without_shock`, `lost_revenue_mean_bn_per_year`, `tested` (`accounts`, `concentration rule`, `not tested`) |
| `central_paths.csv` | the cascade at central values, round by round: lost revenue, failure, round, reason |
| `sensitivity.csv` | OpenAI's default at central values, each assumption moved alone to each end: the companies that fail |
| `time_vs_money_openai.csv` | per seller, OpenAI's default read in time (`ratio_time_p50`, `exposed_in_time`, from `results/dependence/stress_relations.csv`) and in money (`share_failed_refi_100`, `_50`, `_0`), `diverge`, `reason` |

Each scenario runs 1,000 draws (seed 20261210).
