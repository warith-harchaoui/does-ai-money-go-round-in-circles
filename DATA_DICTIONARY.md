# Data dictionary

Every table of `data/` and `results/`, column by column. Amounts are in billions of US dollars. The tables of
`results/` are computed from `data/` by `make all`; nothing in `results/` is edited by hand.

## `nodes.csv` (80 rows, one per company)

| column | meaning |
|---|---|
| `id` | identifier used in every flow table |
| `label` | display name |
| `role_en`, `role_fr` | what the company does, as written in the dataset |
| `region`, `region_en` | one of usa, canada, inde, europe, golfe, chine, taiwan, coree |
| `layer`, `layer_fr` | hardware / matériel, compute / calcul, models / modèles, uses / usages  |
| `layer_note` | why the layer was chosen |
| `value_measure` | market cap, valuation (last private round), assets, none |
| `value_bn_usd` | value in billions of US dollars, at `value_date` (closing prices of 2026-11-20 for listed firms) |
| `value_source_url` | source of the value |

## `flows_companies.csv` (one row per documented flow between two companies, 552)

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

## `flows_states.csv` (one row per flow involving a state or a public vehicle, 142)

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

`results/measures.json` holds every number quoted in the report, with the conventions above.
`results/tables/*.csv` hold the tables the figures and the report read. `results/tables/montecarlo_*.csv` hold
the 2,000 draws of each uncertainty scenario (seed 20261122). `results/tables/lab_chain_H1.csv` gives, for each of
the two labs and each seller it buys from, what the lab promises (`promised_mid`, `promised_low`, one year for yearly
contracts), the lab's share of everything the buyers in the dataset promise that seller (`share_of_seller_inflow`)
and the promise over the seller's value (`promised_over_value`).


## `debt/instruments.csv` (206 rows, one per debt instrument, facility, guarantee or lease commitment)

| column | meaning |
|---|---|
| `debt_id` | D001 to D100 |
| `final_borrower` | the company whose AI capacity the money builds and whose payments repay it: a node id of `data/nodes.csv`, or `firmus`, `sharonai` (not among the 80 companies), or `undisclosed` when the borrower is not named |
| `borrower_vehicle`, `vehicle_label` | the legal borrower when it is a vehicle (joint venture, SPV, developer, miner), else empty |
| `instrument` | the kind of instrument, as a code: bonds (`bond`, `convertible_bond`, `exchangeable_bond`, `project_bond`, `abs`), loans (`term_loan`, `project_loan`, `construction_loan`, `bridge_loan`, `mezzanine_loan`, `gpu_backed_loan`, `margin_loan`, `nav_loan`, `concessional_loan`, `government_loan`, `revolving_credit`, `credit_facility`, `commercial_paper`), supplier and customer credit (`vendor_financing`, `vendor_convertible_note(_facility)`, `equipment_financing`, `equipment_lease_financing`, `customer_deposit_loan`, `sale_leaseback`), guarantees (`lease_guarantee`, `lease_backstop`, `backstop_commitment`, `capacity_buyback_commitment`, `credit_support_guarantee`, `loan_guarantee`, `financial_guarantee`, `repurchase_guarantee`, `residual_value_guarantee`) and `lease` |
| `layer` | `debt` (owed today: the only layer ever summed as debt), `undrawn`, `contingent` (guarantee), `lease_commitment` (rents of leases not yet commenced), `repaid`, `converted`, `talks` |
| `ai_link` | `direct` (GPU loan, data-center vehicle, neocloud or lab debt, or a bond its issuer tied to AI capacity), `ai_era` (general-purpose debt of a large spender issued since Sept. 2025), `legacy` (older debt of the same balance sheet) |
| `lender_id`, `lender_type` | the lender (see `lenders.csv`) and its role on this row: bank, private_credit, bond_market, supplier, lessor, vehicle, undisclosed |
| `private_placement` | True for Rule 144A or privately placed bonds (often anchored by an asset manager) |
| `lenders_named` | the banks or investors the source names |
| `amount_text`, `currency` | the amount as the source gives it, in its currency (USD unless stated) |
| `as_of` | date of the amount; foreign currencies are converted at the ECB rate of that date |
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
| `lenders.csv` | 38 lenders: id, label, default type, region, `dataset_node` when the lender is one of the 80 companies |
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
