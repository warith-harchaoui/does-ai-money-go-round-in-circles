# Data dictionary

Every table of `data/` and `results/`, column by column. Amounts are in billions of US dollars. `make everything`
computes the tables of `results/` from `data/`; nobody edits `results/` by hand. `make counts` rewrites the row
counts of this file from the tables. `make check` lists each file or column that this dictionary or its French
twin, `DICTIONNAIRE.md`, leaves out.

## `nodes.csv` (<!-- n:nodes -->1,369<!-- /n --> rows, one per company)

| column | meaning |
|---|---|
| `id` | identifier used in every flow table |
| `label` | display name |
| `role_en`, `role_fr` | what the company does, as written in the dataset |
| `region`, `region_en` | study zone: usa, canada, amerique_latine, europe, golfe, inde, chine, taiwan, coree, japon, singapour, asie_sud_est, israel, australie, russie, turquie |
| `country`, `country_en` | country of the headquarters (the filing decides, else the founding place), same ids as `data/flags/` |
| `layer`, `layer_fr` | hardware / matériel, compute / calcul, models / modèles, uses / usages, finance / finance (funds and asset managers, whose money comes from their own investors) |
| `layer_note` | why the layer was chosen |
| `value_measure` | market cap, valuation (last private round), last round (valuation not published: the amount raised, a floor), revenue, none |
| `value_bn_usd` | value in billions of US dollars, at `value_date` (closing prices of 2026-11-20 for listed firms); a value taken from revenue carries the closing date of the last published fiscal year, so it stays before 2026 until the 2026 accounts are out; an older value is kept with its date when no 2026 measure was found, the search being written in the batch that looked |
| `value_source_url` | source of the value |

## `flows_companies.csv` (one row per documented flow between two companies, <!-- n:flows_companies -->2,737<!-- /n -->)

| column | meaning |
|---|---|
| `flow_id` | stable identifier: C… and A… for company flows |
| `source`, `target` | who pays, who is paid: the buyer pays the seller, the investor pays the investee |
| `kind` | `purchase` (goods, services, compute, licenses) or `investment` (equity, convertible, committed stake) |
| `amount_text_en`, `amount_text_fr` | the amount exactly as the dataset writes it |
| `stock_low`, `stock_mid`, `stock_high` | one-off part of the amount at its low, mid and high reading, billions of US dollars |
| `yearly_low`, `yearly_mid`, `yearly_high` | yearly part at the same three readings, billions of US dollars per year |
| `disclosed` | False when the amount is not disclosed (« n.d. ») |
| `proof` | `reported` (published as is), `estimated` (« ≈ », an analyst's or our calculation), `undisclosed` |
| `bound` | `exact`, `ceiling` (« up to »), `floor` (« at least », « over »), `range`, `mixed`, `partial`, `with_high` (« X (up to Y) »: Y is only the high value) |
| `partial` | True when a disclosed part comes with an undisclosed part |
| `year` | year of the event the amount belongs to |
| `date` | most precise date of that event: `YYYY-MM-DD`, else `YYYY-MM`, else `YYYY` when no source gives more |
| `date_kind` | what the date marks: `announced`, `signed`, `closed`, `filed` (a filing, its period may be the year before), `reported` (first dated press report), `awarded` (public contract or grant) |
| `date_source_url` | the source that carries the date (often the row's own source) |
| `status` | active, reduced, announced, mentioned, talks, past |
| `current` | True for active, reduced and announced (<!-- n:flows_companies_current -->2,457<!-- /n --> rows) |
| `confidence` | high, medium, low: the dataset's confidence that the flow exists as described |
| `cross_border` | True when the two companies are in different regions |
| `source_region`, `target_region`, `source_layer`, `target_layer` | copied from `nodes.csv` (`make check` fails when a copy differs) |
| `source_url` | the primary or press source |
| `calculation_en`, `calculation_fr` | how the amount was obtained |

**Low, mid, high.** Low keeps firm money only: a ceiling counts 0, a written minimum its minimum, a range its
bottom. Mid is the headline the source prints (the ceiling for « up to », the middle of a range). High takes every
ceiling at face value. A written minimum keeps its value in the three readings, since no source documents more.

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

## `results/tables/flows_nature.csv` (one row per company flow, <!-- n:flows_companies -->2,737<!-- /n -->)

Written by `make results` (`csai.nature`). The columns copied from `flows_companies.csv` (`flow_id`, `source`,
`target`, `kind`, `status`, `current`, `amount_text_en`, `amount_text_fr`, `stock_mid`, `yearly_mid`) keep their
meaning.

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

## `flows_states.csv` (one row per flow involving a state or a public vehicle, <!-- n:flows_states -->393<!-- /n -->)

| column | meaning |
|---|---|
| `flow_id` | S001, S002… (stable identifiers; a deleted row leaves a gap) |
| `country`, `country_en`, `country_fr` | the country (or the EU) |
| `vehicle`, `vehicle_en`, `vehicle_fr` | the government, ministry, public bank or sovereign fund that pays |
| `company` | the company id (or a recipient outside the dataset: `etats_unis` for a pledge to the United States, `campus` for the AI campus near Paris, `investai` for the projects InvestAI will choose) |
| `direction` | pays_vers_entreprise (state pays a company), entreprise_vers_pays, pays_vers_pays |
| `kind` | purchase or investment, as in the company table |
| `nature_en`, `nature_fr` | grant, government contract, equity stake, listed portfolio holding, national total… |
| `money_type` | our five classes: `subsidy`, `public_purchase`, `equity_or_commitment`, `portfolio`, `national_purchases` |
| `amount_text_en`, `amount_text_fr`, `stock_low`, `stock_mid`, `stock_high`, `yearly_low`, `yearly_mid`, `yearly_high`, `disclosed`, `proof`, `bound`, `partial` | as in the company table |
| `year`, `date`, `date_kind`, `date_source_url` | as in the company table |
| `status`, `current`, `confidence`, `source_url`, `note_en`, `note_fr` | as in the company table |

`national_purchases` is not public money: it is what a country's firms buy from foreign sellers, summed from the
sellers' own geographic revenue disclosures (China, ten sellers). It is kept apart in every count of public money.

## `external_anchors.csv` (<!-- n:external_anchors -->174<!-- /n --> rows, numbers taken from outside the flows)

| column | meaning |
|---|---|
| `key` | name used by the code (for instance `openai_run_rate`, `hyperscalers_bonds_2026`) |
| `value`, `unit` | the number and its unit (bn USD, share, count…) |
| `date` | the date the number refers to |
| `proof` | `reported` or `estimated`, as in the flow tables |
| `source_title`, `source_url` | the filing, release or article |
| `quote_or_note` | the sentence of the source, or how the number was read |

## `hyperscaler_cash.csv` (<!-- n:hyperscaler_cash -->55<!-- /n --> rows, one per company and quarter since 2024)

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
| `form`, `accession`, `source_url` | the last filing that reports the quarter, with its folder on EDGAR |

## Downloads and their sources

| file | one row or file per | content |
|---|---|---|
| `data/sec/*.json` | company filing with the SEC | the XBRL company facts of the SEC (`https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`), as downloaded; `tools/sec_cash.py`, `tools/vendor_survival.py` and `tools/cascade_finances.py` read them |
| `data/sec/SOURCES.csv` | downloaded file | written by `python tools/fetch_sec.py`, which fetches the files again one at a time with a randomized pause and a User-Agent naming the author: `local_name`, `cik` (the SEC's company number), `url`, `accessed` (UTC date), `bytes`, `sha256` |
| `data/debt/SOURCES.csv` | document read for the debt layer | `local_name` (the file kept on the author's machine), `url`, `accessed`, `bytes`, `sha256` |
| `data/debt/ecb_exr_usd_gbp_jpy_cad_per_eur.csv` | currency and day | the ECB reference rates, units of each currency per euro, downloaded on 19 December 2026 from the ECB data portal (the address is in `data/debt/SOURCES.csv`, row `ecb_fx.csv`). `csai.debt` reads `CURRENCY`, `TIME_PERIOD` and `OBS_VALUE`; the other columns are the SDMX metadata of the download, kept as is (`KEY`, `FREQ`, `CURRENCY_DENOM`, `EXR_TYPE`, `EXR_SUFFIX`, `OBS_STATUS`, `OBS_CONF`, `OBS_PRE_BREAK`, `OBS_COM`, `TIME_FORMAT`, `BREAKS`, `COLLECTION`, `COMPILING_ORG`, `DISS_ORG`, `DOM_SER_IDS`, `PUBL_ECB`, `PUBL_MU`, `PUBL_PUBLIC`, `UNIT_INDEX_BASE`, `COMPILATION`, `COVERAGE`, `DECIMALS`, `NAT_TITLE`, `SOURCE_AGENCY`, `SOURCE_PUB`, `TITLE`, `TITLE_COMPL`, `UNIT`, `UNIT_MULT`) |
| `data/flags/SOURCES.csv` | flag of `data/flags/` | `id` (the country id of `nodes.csv`), `commons_file`, `page`, `url`, `licence` |
| `data/logos/SOURCES.csv` | logo of `data/logos/` | `societe` (company), `fichier` (file), `page_source` (Commons or company page), `url_fichier` (address of the file), `licence`, `licence_en`, `statut`, `statut_en` (trademark status), `auteur_selon_commons` (author as Commons gives it), `telecharge_le` (download date) |

## `results/tables/` (written by `make results`, `csai.measures`)

Unless its row states otherwise, each measure reads the current flows (status active, reduced or announced). A value
is the mid reading with a yearly part counted H years (H1 for one year, H5 for five). An undisclosed amount counts 0
in a sum or a matrix.

| file | one row per | columns |
|---|---|---|
| `inventory_companies.csv` | kind and status of the company flows, current or not | `kind`, `status`, `n` (flows), `disclosed` (flows with an amount), `bn_mid_H1` (their sum) |
| `inventory_nodes.csv` | company of `nodes.csv` | `id`, `label`, `layer`, `region`, `country`, `value_measure`, `value_bn_usd`, `value_date` copied from `nodes.csv`; `value_stale` (True when `value_date` is more than two years before the study date, 2026-12-20; False when the value has no date); `n_flows` (company flows, any status, in which it pays or is paid; a flow to itself counts once); `n_flows_current` (the current ones). A company at 0 passed the census threshold, yet no sourced flow links it to another company: its money, if any, goes through `flows_states.csv` or the debt layer |
| `roundtrip_published_only.csv` | horizon (1 or 5 years) and reading (`low`, `mid`, `high`) of the round-trip share computed on the published amounts alone, each estimated or undisclosed amount counting zero | `horizon_years`, `reading`, `n_purchases_published`, `n_investments_published` (flows marked `reported` that the measures read), `purchases_published_bn`, `investments_published_bn`, `roundtrip_published_bn` (billions of US dollars), `share_published_network` (published round trips over published purchases), `share_published_over_all_purchases` (published round trips over every purchase, estimates included), `share_all_amounts` (the share of `deterministic` in `measures.json`) |
| `roundtrip_pairs.csv` | investor and investee whose money comes back | `investor`, `investee`, `investment_bn` (what the investor put in), `purchases_back_bn` (what the investee buys from its investor), `roundtrip_bn` (the smaller of the two, the pairwise bound of a round trip); the column sums to `roundtrip_dollars` of `measures.json` |
| `leontief_sellers_H1.csv` | seller with sales | `seller`, `sales_bn` (purchases it receives), `own_money_back_bn` (the part of those sales paid, by any path through the network, with the equity it put into the companies it invested in: each invested dollar is spent like the rest of the investee's money, traced with Leontief's inverse), `share` (`own_money_back_bn` over `sales_bn`) |
| `montecarlo_H{1,5}_{impute,zero}.csv` | random valuation of every flow (2,000 draws, seed 20261122 plus ten times H, plus one for `impute`) | `labs_share_of_purchases` (share of purchase dollars paid by OpenAI and Anthropic), `roundtrip_share_of_purchases` and `roundtrip_share_of_investments` (sum of the pairwise round trips over all purchases, over all investments), `investments_with_trade_share` (the share of the value of investments made between two companies that also trade in either direction, the reading of BIS Bulletin 137), `fci_all_money` (Finn's cycling index on purchases plus investments, the share of the money moving through the network that comes back to where it left), `leontief_roundtrip_share` (the Leontief tracing of `leontief_sellers_H1.csv` over all purchases), `leontief_multiplier` (purchases booked per dollar entering the network from outside), `effective_buyers` (one over the Herfindahl index of the buyers' shares), `openai_coverage_all`, `anthropic_coverage_all` (equity a lab receives over the purchases it promises), `openai_coverage_same_firms`, `anthropic_coverage_same_firms` (equity from its suppliers over its purchases from its investors), `effective_buyers_*` (one over the Herfindahl index of one seller's buyers: nvidia, amd, broadcom, cerebras, oracle, coreweave, nscale, nebius). Each draw takes a ceiling or a range uniformly between its low and high reading, multiplies an estimate by a log-normal factor (90 % of draws within a factor of two) and keeps a reported exact amount. `zero` leaves an undisclosed flow at 0; `impute` gives it the drawn value of a disclosed flow of the same kind between the same two layers (at least three such donors, else of the same kind) |
| `layers_{purchase,investment}_H{1,5}_mid.csv` | layer that pays (`source_layer`) | one column per layer paid (hardware, compute, models, uses, finance): the sum of the priced flows of that kind; the finance row gives the investments of the funds |
| `regions_all_H1_mid.csv` | zone that pays (`source_region`) | one column per zone paid: the sum of the priced flows of both kinds |
| `exposure_sellers_H1.csv` | seller of a current purchase, most exposed first | `target` (the seller), `inflow_all_mid`, `inflow_all_low` (what every buyer promises it), `inflow_labs_mid`, `inflow_labs_low` (what OpenAI and Anthropic promise it), `n_flows`, `n_undisclosed`, its `label`, `layer`, `region`, `value_bn_usd`, `value_measure`, then `labs_over_value_mid`, `labs_over_value_low`, `all_over_value_mid` (those promises over its value) and `labs_share_of_inflow` |
| `seller_concentration.csv` | seller with priced sales (first column, unnamed) | `buyers` (distinct buyers, priced or not), `sales_bn`, `hhi` (Herfindahl index of its buyers' shares), `effective_buyers` (one over `hhi`), `top_buyer`, `top_share` |
| `lab_chain_H1.csv` | lab and seller it buys from | `lab`, `seller`, `promised_mid`, `promised_low` (what the lab promises, one year for yearly contracts), `n_flows`, `seller_inflow_all_mid` (what every buyer promises that seller), `value_bn_usd`, `layer`, `share_of_seller_inflow` (the lab's share), `promised_over_value` |
| `buyers.csv` | buyer of a current purchase | `source` (the buyer), `bn_H1`, `bn_H5` (what it promises), `n` (purchases), `undisclosed` (purchases without an amount), `share_H1`, `share_H5` (its share of all purchases) |
| `states_by_type.csv` | `money_type` of the current state flows | `n`, `disclosed`, `bn_mid`, `bn_low` (H = 1) |
| `states_by_type_layer.csv`, `states_count_type_layer.csv` | `money_type` | one column per layer of the company paid (`public` for `etats_unis`, `campus`, `investai` or a company outside `nodes.csv`): the mid sum, then the count of flows |
| `states_by_country.csv` | country that pays (`country_en`), largest first | `n`, `bn_mid`; a tranche recorded on its own row inside a larger pledge (S061 inside S057) counts once |
| `states_to_exposed.csv` | current state flow to an exposed seller (the labs promise it at least half its value) or to CoreWeave or Nebius | the columns of `flows_states.csv`, plus `v_mid`, `v_low` (its value at H = 1) and `target_layer` |

`results/measures.json` holds every headline number, under the conventions of the result tables. Its `finance` block counts the funds of `nodes.csv` (`nodes`) and their current investments in the other companies (`investments_current`, `investments_disclosed`, `bn_mid_H1`). It counts current investments made through public funds in `flows_states.csv` under `state_fund_investments_current`, `state_fund_investments_disclosed` and `state_fund_bn_mid_H1`. `bn_mid_H1_all` adds the two amounts. The core measures cover the four company layers, with fund investments recorded as money entering the system from outside.

## `debt/instruments.csv` (<!-- n:debt_instruments -->413<!-- /n --> rows, one per debt instrument, facility, guarantee or lease commitment)

| column | meaning |
|---|---|
| `debt_id` | D001, D002… |
| `final_borrower` | the company whose AI capacity the money builds and whose payments repay it: a node id of `data/nodes.csv`, or `undisclosed` when the borrower is not named |
| `borrower_vehicle`, `vehicle_label` | the legal borrower when it is a vehicle (joint venture, SPV, developer, miner), else empty |
| `instrument` | the kind of instrument, as a code: bonds (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), loans (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), supplier and customer credit (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), guarantees (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) and `lease` |
| `layer` | `debt` (owed today: the only layer ever summed as debt), `undrawn`, `contingent` (guarantee), `lease_commitment` (rents of leases not yet commenced), `repaid`, `converted`, `talks` |
| `ai_link` | `direct` (GPU loan, data-center vehicle, neocloud or lab debt, or a bond its issuer tied to AI capacity), `ai_era` (general-purpose debt of a large spender issued since Sept. 2025), `legacy` (older debt of the same balance sheet) |
| `lender_id`, `lender_type` | the lender (see `data/debt/lenders.csv`) and its role on this row: bank, private_credit, bond_market, supplier, lessor, vehicle, undisclosed |
| `private_placement` | True for Rule 144A or privately placed bonds (often anchored by an asset manager) |
| `lenders_named` | the banks or investors the source names; empty by construction for an aggregate of several bond issues (D001, D058, D068, D179, D218, D223), which has no single underwriting syndicate |
| `amount_text`, `currency` | the amount as the source gives it, in its currency (USD unless stated) |
| `as_of` | date of the amount; foreign currencies are converted at the ECB rate of that date; the Gulf currencies pegged to the dollar (Saudi and Qatari riyals, UAE dirham, Bahraini dinar, Omani rial), which the ECB does not publish, at their fixed peg |
| `issue_date`, `maturity`, `maturity_first`, `maturity_last` | dates as published; first and last maturity years; `issue_date` stays empty by construction for a lease not yet commenced, for a loan still in talks (not yet issued), for an outstanding balance of commercial paper (rolled over continuously) and for the aggregates of older bonds (D001, D045, D058, D068, D179, D218, D223) and the balances of bank borrowings read in annual or half-year reports (D285, D286, D288 to D296, D300, D302 to D304, D308, D310, D312, D315, D339, D341), which have no single issue date |
| `tranche_keys` | links to `data/debt/tranches.csv` (`;`-separated) when the term sheet gives every tranche |
| `coupon_or_margin` | coupon, spread or effective rate when published; empty by construction for a guarantee, a backstop or a buyback commitment (no interest is paid on them) and for a lease not yet commenced |
| `collateral` | none, gpu, data_center, equipment, leases, shares, cash, all_assets, undisclosed, or a short description when the security is specific (for instance the chips and the leases they serve) |
| `guarantor` | who guarantees (Meta's residual value guarantee, Google's backstops, Nvidia's guarantee) |
| `off_balance` | True when the debt is not on the final borrower's balance sheet |
| `recourse_to_final_borrower` | full, limited, none, or the form of recourse; `none` here, like `none` in `collateral`, is a value, not a missing cell |
| `status`, `confidence` | active, repaid, talks; high, medium, low |
| `source_type` | `primary` (filing, term sheet, issuer or lender release) or `press` |
| `quote_checked` | `document_read` (the page was opened) or `search_snippet` (quote from a search result) |
| `source_title`, `source_url`, `source_date`, `quote` | the source and a short exact quotation |
| `note_en`, `note_fr` | how the amount was obtained, in English and in French |

Other cells empty by construction (22/12/2026). A row's date, maturity, rate or lenders stay empty in these cases, each cell naming its rule in the batch that closed it:

- R1: empty when the row is not yet executed (status talks or announced); no loan or commitment is signed, so there is no date, maturity, rate or syndicate.
- R2: empty for a guarantee, backstop or buyback commitment when the source does not date the start of the covered obligation (lease or delivery not yet begun) or gives only an open bound.
- R3: empty for a cap or balance that adds up several guarantees, leases or borrowings read in a periodic filing; it has no single issue date.
- R4: empty when the published schedule ends with an open bucket (thereafter, more than five years, 2031 and after); the last year is not published.
- R5: empty when the maturity runs from an event not yet dated (first draw, listing, agreement to come) or the contract marks it N/A.
- R6: empty for a commercial paper balance; each note carries its own rate and rolls over.

## Other debt files

| file | one row per | columns |
|---|---|---|
| `data/debt/lenders.csv` | lender (<!-- n:debt_lenders -->82<!-- /n -->) | `lender_id`, `label`, `lender_type` (its default role, as in `instruments.csv`), `lender_type_fr` (the same in French), `region` (a zone of `nodes.csv`, or `world`), `dataset_node` (its id in `nodes.csv` when the lender is a company of the dataset, funds of the finance layer included. A fund's loan stays in the debt files, never written again as a flow), `note_en`, `note_fr` |
| `data/debt/tranches.csv` | bond tranche (<!-- n:debt_tranches -->408<!-- /n -->), copied from the term sheets and issue notices | `offering_key` (issuer, pricing date and currency, the key `tranche_keys` points to; when two issues of one issuer share that key, the second takes a suffix such as `_cv` for a convertible), `issuer`, `offering_date`, `currency`, `maturity_year`, `floating` (True for a floating rate), `principal_ccy_bn` (principal, billions of the currency of issue), `coupon_pct` (empty for a floating rate), `source_url` |
| `data/debt/maturities.csv` | period of a filed schedule of principal repayments (Oracle, CoreWeave, Meta, SpaceX) | `borrower`, `as_of` (date of the schedule), `period` (as the filing names it), `period_end` (empty for « thereafter »), `principal_bn_usd` (principal due in the period), `total_bn_usd` (the schedule's total), `source_url`, `quote` (on the first row of each schedule) |
| `data/debt/guarantee_exposure.csv` | guarantee of `instruments.csv` and horizon of the cascade (1 or 2 years from the study date) whose filings give less than the cap: racks not yet delivered, leases not yet commenced | `debt_id`, `reading` (`started` for the exposure filed before the study date, the central reading of the cascade; `to_date` for the exposure at the study date; `filed` for the end of a horizon with every scheduled rack delivered), `horizon_years` (0 for the first two readings, 1 or 2 for `filed`), `exposure_bn_usd` (what the guarantee exposes at the end of the horizon, billions of US dollars, between 0 and the cap; the cascade reads the cap for a guarantee with no row), `method_en`, `method_fr` (how the exposure is read from the filing), `source_url` |
| `data/debt/vehicle_rents.csv` | loan of `instruments.csv` borrowed by an off-balance vehicle that leases racks or a campus to a lab | `debt_id`, `share_started`, `share_to_date`, `share_filed_1`, `share_filed_2` (share of the loan, between 0 and 1, that no company but the lab repays if it stops paying: on the racks delivered at Broadcom's last filing before the study date, on the money released by the study date, then with every scheduled rack delivered after one and two years), `method_en`, `method_fr` (how each share is read), `source_url` |
| `data/debt/equity_raises.csv` | sale of shares on public markets by a borrower (not in the dataset), for the debt-equity comparison | `raise_id` (E01, E02…), `company`, `instrument`, `amount_text`, `date`, `source_type`, `source_url`, `quote`, `note_en`, `note_fr` |

## `results/debt/`

`results/debt/instruments.csv` adds to `data/debt/instruments.csv` the parsed amount in its own currency
(`stock_low`, `stock_mid`, `stock_high`, `disclosed`, `partial`), `proof` (`reported`, `reported_converted`,
`estimated`), `bound`, `usd_per_unit` (the ECB rate of `as_of`), `bn_low`, `bn_mid`, `bn_high` (billions of US
dollars), `lender_label` (from the lenders), `counted` (layer debt and status active), `due_before_2031_share` (from
the tranches, else from the maturity years, else empty) and `issue_year`. `results/debt/tranches.csv` adds
`usd_per_unit` at the offering date and `principal_bn_usd_at_issue`. `results/debt/lenders.csv` adds `bn_mid_counted`
(the counted AI-linked mid debt each lender holds) and `n_rows` (its rows of any layer).
`results/debt/maturities.csv` is a copy of `data/debt/maturities.csv`.

## `results/debt.json` and the debt tables

`debt.json`: totals (low, mid, high), per borrower, shares (collateral, off balance, private credit, lender type,
instrument), lenders, maturities, GPU-secured debt against a GPU life of 3 to 6 years, contingent guarantees, leases not
commenced, debt against equity and a cross-check with the BIS Bulletin 140.

Low counts the direct rows at their low value. Mid counts the direct and AI-era rows at their headline. High counts
each counted row at its high value, plus the undrawn commitments.

| file | one row per | columns |
|---|---|---|
| `debt_by_borrower.csv` | final borrower, largest mid debt first | `final_borrower`, `debt_low`, `debt_mid`, `debt_high`, `balance_sheet_mid`, `off_balance_mid` (the mid split by balance sheet), `legacy_mid`, `undrawn_high`, `n_rows_counted`, `reported_share_mid`, `primary_source_share_mid` (the shares of the mid resting on a reported amount, on a primary source), `in_dataset` (True for a company of `nodes.csv`), `value_bn_usd`, `value_measure`, `labs_promises_mid`, `labs_promises_low`, `all_promises_mid` (from `exposure_sellers_H1.csv`), `debt_low_over_value`, `debt_mid_over_value`, `debt_high_over_value`, `debt_mid_over_labs_promises_mid`, `debt_mid_over_all_promises_mid` |
| `debt_by_lender_type.csv`, `debt_by_lender.csv`, `debt_by_collateral.csv`, `debt_by_instrument.csv` | lender type, lender (`lender_id`, `lender_label`, `lender_type`), `collateral` or `instrument` | `bn_mid` (counted AI-linked mid debt), `n` (rows), `share_mid` (share of the total) |
| `debt_maturities_rows.csv` | final borrower | `debt_mid`, `due_before_2031_mid` (mid debt times its share due by 2030), `unknown_maturity_mid` (mid debt whose share due by 2030 is unknown) |
| `debt_maturities_filings.csv` | borrower of `data/debt/maturities.csv` | `borrower`, `as_of`, `total`, `due_by_end_2030`, `due_by_end_fy_ending_2031` (to the end of a fiscal year ending in 2031), `share_by_end_2030` |
| `debt_gpu_tenor.csv` | counted row secured by GPUs | `debt_id`, `final_borrower`, `borrower_vehicle`, `instrument`, `lender_id`, `issue_date`, `maturity`, `bn_mid`, `bn_low`, `tenor_years` (last maturity minus issue year), `outlives_3y_gpu`, `outlives_6y_gpu` (tenor longer than a GPU life of three, of six years), `due_before_2031_share` |
| `debt_contingent_leases_undrawn.csv` | guarantee, lease not commenced or undrawn line, never added to the debt | `debt_id`, `layer`, `final_borrower`, `guarantor`, `lender_id`, `instrument`, `amount_text`, `bn_low`, `bn_mid`, `bn_high`, `as_of`, `source_type`, `source_url` |
| `debt_vs_equity.csv` | final borrower | `debt_mid`, `debt_low`, `equity_dataset_companies_mid` (current investments it receives from companies), `equity_dataset_states_mid` (from states), `equity_markets_mid` (from `data/debt/equity_raises.csv`), `debt_share_vs_dataset_equity` (debt over debt plus the equity of the dataset), `debt_share_vs_all_equity` (debt over debt plus all equity) |

## `dependence/` (the dependence ratio, in time)

The dependence ratio of a dependant on a holder is `T_recovery / T_survival`. Both durations are in days and both are
counted on the dependant's side. `T_recovery` is the time the dependant needs to get the service back without the
holder's help (another seller, its own capacity or giving the service up), without counting on the holder's return.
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
| `recovery_times.csv` | recovery duration | `id`, `scope` (`stage`: the default of a stage; `shift`: moving volume to a seller of the same stage already in use; `case`: an observed or declared case kept as an anchor), `stage`, `case_en`, `case_fr`, `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status` (observed, declared, estimated), `money_not_limiting` (True when more money would not shorten the duration), `basis_en`, `basis_fr`, `source_url` (empty for a convention of ours, R11) |
| `survival_factors.csv` | survival mechanism | `id`, `side` (buyer, seller, reference), `stage`, `mechanism_en`, `mechanism_fr`, `t_survival_low_days`, `t_survival_high_days`, `status`, `basis_en`, `basis_fr`, `source_url` (empty for a convention of ours: S15, V01 to V03) |
| `seller_recovery_times.csv` | stage of the seller | time to replace a lost client's demand or to reduce capacity: `t_recovery_low_days`, `t_recovery_mid_days`, `t_recovery_high_days`, `status`, `basis_en`, `basis_fr` |
| `vendor_survival.csv` | seller filing with the SEC | a seller's survival when it loses a client, from its latest quarterly filing (written by `tools/vendor_survival.py` from `data/sec/`, or read by hand when XBRL does not hold the period: Nebius's 6-K, Nscale's S-1/A, Galaxy's data-center segment, whose cash counts as zero): `vendor`, `covered` (no: `reason_en`, `reason_fr` say why, `source_url` gives the page read for it), `period_end`, `form`, `period_months`, `cash_months` (unrestricted cash, less the customer prepayments to refund within a year, ÷ monthly expenses, revenue minus operating income), `backlog_months` (remaining performance obligations or lease payments still to be received, the larger, ÷ monthly revenue), `backlog_concept`, the amounts behind both (`cash_bn`, `monthly_expenses_bn`, `monthly_revenue_bn`, `backlog_bn`, billions of USD, for checking only), `accession`, `source_url`; a covered seller leaves `reason_en` and `reason_fr` empty, a seller not covered leaves the period and amount columns empty |
| `backlog_allocation.csv` | (client, covered seller) pair | the share of the seller's filed backlog that leaves with that client (written by `tools/vendor_survival.py`): `buyer`, `seller`, `allocation_rule` (`contract`: the client's contract is known, or an estimated yearly purchase is taken over the study's default horizon of five years, so that a small client never inherits an equal share of a large backlog; `revenue_share`: the filing names its share of revenue, applied to the backlog; `equal`: what the first two rules leave, shared equally among the remaining clients), `contract_bn`, `revenue_share`, `lost_backlog_bn` (the shares of one seller sum to its backlog at most: the published contracts and shares of revenue take it first, the estimated yearly purchases what they leave; a tier that asks for more than is left keeps its shares scaled to what is left, written in `allocation_source`; rounded down to a million dollars), `whole_amount` (`yes`: the dates do not separate the part of the contract the filed backlog holds, so the whole amount is taken), `allocation_source`; `contract_bn` and `whole_amount` stay empty outside the `contract` rule, `revenue_share` outside the `revenue_share` rule |
| `holder_returns.csv` | cut decided by a holder | `id`, `holder`, `dependant`, `resource`, `cut_date`, `return_date`, `days`, `scope_en`, `scope_fr`, `source_url` (`cut_date` and `days` stay empty for a resource never delivered before the rule, H06); the holder's return is recorded here and never enters the ratio |
| `SOURCES_METHOD.csv` | method reference | `key`, `url` |

`python -m csai.dependence` (or `make dependence`) writes `results/dependence/`. A dependant is exposed when its median
recovery takes longer than its median survival.

| file | one row per | columns |
|---|---|---|
| `ratios_by_relation.csv` | current purchase relation and direction | `dependant`, `holder`, `direction` (`buyer_on_seller`, `seller_on_client`), `stage` (the seller's), `dependant_region`, `holder_region`, `alternatives` (other sellers of that stage already used by the buyer, or other clients of the seller), `recovery_row`, `survival_row` (the rows of `data/dependence` used), `allocation_rule` (seller's side of a covered seller: the rule that gave the lost client's backlog), `t_recovery_p50_days`, `t_survival_p50_days` (medians), `ratio_p10`, `ratio_p50`, `ratio_p90`, `order_of_magnitude` (`floor(log10(ratio_p50))`), `deprivation_p50_days` (median recovery minus median survival, zero when survival is longer), `share_draws_recovery_exceeds_survival` |
| `relations_by_order_of_magnitude.csv` | `direction` | one column per order of magnitude of the median ratio (-1 for a ratio between 0.1 and 1, 0 between 1 and 10…): the count of relations |
| `ratios_by_stage.csv` | direction and stage | `direction`, `stage`, `relations`, `ratio_p50_median`, `t_recovery_p50_median_days`, `t_survival_p50_median_days`, `exposed` (relations whose recovery exceeds survival in at least half of the draws) |
| `european_dependants.csv` | direction and region of the holder, for the dependants based in Europe | `direction`, `holder_region`, `relations`, `ratio_p50_median` |
| `stress_test.csv` | scenario | `scenario` (`openai_default`, `tsmc_halt`, `asml_refused`, `us_cloud_cut_eu`), `description`, `relations_cut`, `dependants`, `exposed_p50`, `exposed_in_90pct_draws` (recovery longer than survival in at least 90 % of the draws), `ratio_p50_median`, `ratio_p50_min`, `ratio_p50_max`, `deprivation_p50_median_days`; each scenario cuts its relations at once and draws them again with the alternatives that remain |
| `stress_relations.csv` | relation cut by a scenario | `scenario`, `dependant`, `holder`, `direction`, `stage`, `alternatives`, `t_survival_p50_days`, `t_recovery_p50_days`, `ratio_p50`, `deprivation_p50_days` |
| `allocation_sensitivity.csv` | covered seller, its seller-side relations drawn under the allocation of `backlog_allocation.csv` (suffix `_hierarchy`) and under the former equal share (suffix `_equal`) | `seller`, `relations`, `above_1_hierarchy`, `above_1_equal` (relations whose median ratio is above 1), `ratio_p50_median_hierarchy`, `ratio_p50_median_equal`, `t_survival_p50_median_days_hierarchy`, `t_survival_p50_median_days_equal`, `rule_contract`, `rule_revenue_share`, `rule_equal` (relations per allocation rule) |

`results/dependence.json` holds the counts and the stress test. Each duration is drawn 2,000 times (triangular law for
recovery, log-uniform law for survival, seed 20261209).

## `cascade/` (the default cascade, in money)

A measure of concentration and debt, distinct from the dependence ratio of `dependence/`.

| file | one row per | columns |
|---|---|---|
| `finances.csv` | seller with filed accounts | written by `tools/cascade_finances.py` from `data/sec/` and from `finances_filed.csv` (converted at the ECB rate of the period end): `company` (node), `filer`, `period_end`, `span` (last four quarters, or last fiscal year), `revenue_bn`, `ocf_bn` (net cash from operating activities; for IREN, less the four-quarter increase of its contract liabilities, customer prepayments that do not recur), `cash_bn` (cash and cash equivalents), `liquidity_bn` (cash plus short-term investments or current marketable securities), `cash_date`, `form`, `accession`, `source_url`, `prepay_next_bn` (customer prepayments and deposits announced for the coming quarter, CoreWeave only), `prepay_source_url`, both empty for a seller that announces no such amount; billions of USD |
| `finances_filed.csv` | seller filing outside the SEC (Al Moammar, Larsen & Toubro, Datasection) | entered by hand from the filed accounts: `company`, `filer`, `period_end`, `span`, `currency`, `revenue_m`, `ocf_m`, `cash_m`, `liquidity_m` (millions of the filing's currency), `cash_date`, `form`, `source_url`, `quote` |

`python -m csai.cascade` (or `make cascade`) writes `results/cascade/` and `results/cascade.json`. A scenario is
`openai`, `anthropic`, `both` or `openai_half`; `horizon_years` is 1 or 2; `refi` is the share of the principal
falling due that the market rolls over (1, 0.5, 0).

| file | one row per | columns |
|---|---|---|
| `scenarios.csv` | `scenario`, `horizon_years` and `refi` | `n_failed_p5`, `n_failed_p50`, `n_failed_p95` (companies the shock brings down, percentiles over the draws), `rounds_p50`, `share_draws_chipmaker_failed` (Nvidia, AMD or Broadcom), `debt_of_failed_labs_mid` (the failing lab's own debt, the vehicles leased to it set apart), `lab_vehicles_mid` (debt of the off-balance vehicles that no company but the failing labs repays, each loan at its `share_started` of `data/debt/vehicle_rents.csv`, the same in every draw), `debt_in_default_with_vehicles_mid_p5`, `debt_in_default_with_vehicles_mid_p50`, `debt_in_default_with_vehicles_mid_p95` (the debt in default plus that of these vehicles, draw by draw), `debt_in_default_low_p50`, `debt_in_default_mid_p5`, `debt_in_default_mid_p50`, `debt_in_default_mid_p95`, `debt_in_default_high_p50` (debt of the companies brought down, readings of `results/debt.json`), `unpublished_holders_mid_p50`, `european_lenders_mid_p50`, `european_borrowers_mid_p50`, `european_borrowers_mid_p95`, `off_balance_mid_p50` (parts of that debt), `gpu_secured_p50`, `gpu_uncovered_p50`, `gpu_secured_mean`, `gpu_uncovered_mean` (debt secured by GPUs, then the part GPUs valued over 3 to 6 years no longer cover; the mean is steadier when a borrower fails in about half the draws), `lost_hardware_bn_per_year_p50`, `lost_compute_bn_per_year_p50`, `lost_models_bn_per_year_p50`, `lost_uses_bn_per_year_p50` (yearly revenue lost by layer) |
| `firms.csv` | scenario, horizon, roll-over level and company hit | `scenario`, `horizon_years`, `refi`, `company`, `layer`, `region`, `share_failed` (share of draws in which the shock brings it down), `share_failed_without_shock`, `lost_revenue_mean_bn_per_year`, `tested` (`accounts`, `concentration rule`, `not tested`) |
| `central_paths.csv` | scenario, horizon, roll-over level and company hit, at central values | `scenario`, `horizon_years`, `refi`, `company`, `layer`, `region`, `lost_bn_per_year`, `failed`, `round` (0 for the lab of the shock), `reason`, `tested` |
| `sensitivity.csv` | run of OpenAI's default at central values, one assumption moved alone to one end | `assumption` (`central` for the run without a move), `value`, `horizon`, `refi`, `failed` (the companies brought down, joined by `;`), `n_failed` |
| `guarantee_variants.csv` | reading of Broadcom's residual value guarantees, scenario where Anthropic stops paying (`anthropic`, `both`), horizon, roll-over level (1.0 or 0.0) and company that the shock brings down in at least one draw under one reading | `rvg_reading` (`started`, the central reading of `firms.csv`, for the leases commenced at Broadcom's last filing before the study date, then `to_date` for the exposure at the study date, then `filed`, the high case, for every rack scheduled within the horizon, then `none` for no call within the horizon), `scenario`, `horizon_years`, `refi`, `company`, `tested`, `share_failed` (share of draws in which the shock brings it down, the same draws under each reading) |
| `guarantee_variants_scenarios.csv` | reading of the residual value guarantees, scenario, horizon and roll-over level of `guarantee_variants.csv` | `rvg_reading`, `scenario`, `horizon_years`, `refi`, `n_failed_p50` (median count of failures the shock causes), `debt_in_default_mid_p5`, `debt_in_default_mid_p50`, `debt_in_default_mid_p95` (debt of those failures at the mid reading, billions of US dollars), `lab_vehicles_mid` (debt of the vehicles that no company but the failing labs repays, under the share of `data/debt/vehicle_rents.csv` for that reading, `started` for `none`), `debt_in_default_with_vehicles_mid_p50`, `debt_in_default_with_vehicles_mid_p95` (the sum of both), `share_draws_chipmaker_failed` |
| `time_vs_money_openai.csv` | seller, OpenAI's default over one year | `company`, `ratio_time_p50`, `exposed_in_time` (from `results/dependence/stress_relations.csv`), `share_failed_refi_100`, `share_failed_refi_50`, `share_failed_refi_0` (share of draws failing at each roll-over level), `tested_in_money`, `diverge` (the two readings disagree), `reason` |

Each scenario runs 1,000 draws (seed 20261210).

## `archive.csv` (one row per cited address)

Written by `python tools/archive_sources.py`, which asks the Wayback Machine for the closest existing copy of each
source cited by the flows and the debt instruments, one request at a time. For an address with no copy,
`--save` asks Save Page Now for a new capture (one at a time, 8 to 15 s apart, logged in a resumable journal outside
`data/`), then `--recheck` checks those addresses again so the new copies enter this table.

| column | meaning |
|---|---|
| `url` | the cited address (`source_url` or `date_source_url` of a flow or a debt instrument) |
| `archive_url` | the closest copy in the Wayback Machine, empty when there is none |
| `archive_timestamp` | its capture time, `YYYYMMDDhhmmss` |
| `status` | `archived`, `none` (no copy) or `error` (no answer after the retries) |
| `checked_on` | the day of the check |

## The evidence of the census and of the checks

Written by `python tools/evidence_tables.py` from the working files of the census (private, see the script's
docstring).

| file | one row per | columns |
|---|---|---|
| `inclusion.csv` | company of `nodes.csv` (<!-- n:nodes -->1,369<!-- /n -->) | `id`; `inclusion_rule`, the threshold it passes (`legacy_80` for the 80 companies chosen before the thresholds were written, `models_release`, `models_raise`, `compute_mw`, `compute_funding`, `compute_tenant`, `compute_telecom` for a telecom operator whose AI compute is published in EFLOPS or kept by the study's ruling on telecom operators, `hardware_share` for an AI share of revenue of 20 % or more, `hardware_value` for AI revenue of $1 billion or more, `hardware_exposure` for a value above $1 billion with an AI data-center exposure no figure measures, `uses_buyer` for an AI application that buys from a tracked company, `uses_seller` for a seller of training data that a tracked lab buys from, `uses_own_model`, `finance_commitment` for a fund that has committed at least $1 billion to tracked companies, in equity or debt, on source, `unknown`); `inclusion_evidence_en`, `inclusion_evidence_fr`, the figure and its source; `estimated`, True when the figure is our estimate; `source_url` |
| `excluded.csv` | company examined and left out (<!-- n:data/excluded.csv -->2,601<!-- /n -->) | `id`, `name`, `country`, `layer`; `threshold_missed` (`hardware_share`, `hardware_value`, `hardware_exposure` for a utility with no contract named with a tracked company (decision 80), `uses_buyer` for a software maker or carmaker with no sourced purchase (decisions 71, 77, 79), `compute_mw_or_funding`, `compute_tenant`, `models_release_or_raise`, `models_own_model`, `subsidiary` for a company counted at its parent, `public_body` for a public lab or vehicle kept in `flows_states.csv`, `out_of_layers`, `headquarters_elsewhere`, `no_value_found`); `value_found`, the figure found or estimated; `sources_searched`; `reason_en`, `reason_fr`; `examined_on`, the day of the last examination; `status`, `out` or `to_reopen` when the last search asks for another look |
| `flows_evidence.csv` | flow of `flows_companies.csv` then of `flows_states.csv` (<!-- n:data/flows_evidence.csv -->3,130<!-- /n -->) | `flow_id`; `source_type` (`filing`, `official_text`, `company_release`, `press`, `estimate` when `proof` is estimated, `other` for an encyclopedia or a deal database), read from the domain of `source_url`; `quote`, the sentence of the source when a check quotes it; `quote_of`, what that sentence proves (`amount`, `link` between the two parties, `input` of an estimate such as a price, a volume or a share of revenue; empty when the check does not say or the sentence comes from the calculation); `verification`, the last verdict of the check against the primary source (`confirmed_filing`, `source_upgraded`, `corrected`, `not_in_filings`, `filing_unreachable`, `still_undisclosed`, `confirmed_second_reader`, `not_checked`); `checked_on` |
| `errata.csv` | substantive cell changed on a published row | `table`, `row_id`, `column` (`row` for a row removed), `old_value`, `new_value`, `reason_en`, `reason_fr`, `source_url`, `date` of the commit that published the change |
