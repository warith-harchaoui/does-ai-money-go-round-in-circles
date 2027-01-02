# Changelog

Each version gives what changed in the data, in the measures and in the headline numbers, then a summary in French.
A version names the date its tables reflect; the census keeps being updated after it, without a freeze. The
counting rules cited by number are in [RULES.md](RULES.md), the measures in [METHODS.md](METHODS.md).

## 2.0.0, 20 December 2026, census updated on 28 December 2026

The census changes the object of the study: it followed 80 companies chosen by hand, it now follows every company
that passes a written threshold in its layer. The dataset holds <!-- n:nodes -->1,369<!-- /n --> companies in 18 study zones
and <!-- n:countries -->56<!-- /n --> countries, <!-- n:flows_companies -->2,737<!-- /n --> flows between companies
(<!-- n:flows_companies_current -->2,457<!-- /n --> current), <!-- n:flows_states -->393<!-- /n --> rows of public
money, <!-- n:debt_instruments -->413<!-- /n --> rows of debt.

### Data

- **15 December 2026, census merged.** The study grows from 80 to 553 companies in 29 countries, with logos and
  flags. A fresh reader reopened the sources of 25 new flows drawn at random: six had an error, none on who pays
  whom, all six corrected. ECB rates cover 2023 to 2026 with the rupee, the Swedish krona and the Singapore dollar,
  plus the fixed pegs of the Saudi riyal, the UAE dirham and the Qatari riyal.
- **19 December 2026, every row against its primary source.** A search wave adds 275 flows between companies, 39 rows
  of public money and 17 rows of debt. Each of the 2,003 rows then in the dataset is reopened against its primary
  source (SEC, cninfo, HKEXnews, EDINET, Companies House, the Gulf exchanges, official texts for public money, the
  issuers' filings for debt). 699 already rested on such a source, 86 are corrected, 3 removed (two contradicted by a
  filing, one duplicate), 196 move from a press article to the filing. 960 rows that no filing mentions keep their
  source. MOPS, KIND, Tadawul, MAYA and SGXNet are read in a browser at a human pace. 62 stay out of reach, mostly
  behind DART.
- **19 December 2026, same thresholds in every country.** Each study zone is searched again for missed companies:
  661 companies in 15 zones and 38 countries. Southeast Asia, Brazil, Russia, Ireland and Australia join.
- **19 December 2026, exclusions reopened** (rules 56 to 63). 357 cases reexamined: 35 enter on a source, 104 on
  an estimate with a written method, 218 stay out with their search. Turkey enters with one company. The 60 largest
  flows without a published figure receive an estimate. 724 companies in 16 zones and 40 countries.
- **20 December 2026, pending cases and South Korean filings.** Eight companies enter, Cognition and Perplexity among
  the users (rule 65). The 36 rows that DART blocked are read again without a key, in KIND, in the reports SK Telecom
  and KT file with the SEC, in EDINET's free search. Nineteen now rest on a filing, five are corrected there. An
  acquisition paid in shares counts once (rule 66). Google's $2.4 billion for Windsurf leaves Cognition (rule 68).
  Xiaomi → Zhipu returns through Xiaomi's fund Hanxing, estimated (C1397).
- **20 December 2026, consistency.** The region and layer columns copied into the flows agree again with
  `nodes.csv` on 16 flows (Groq in compute, IREN in Australia, ByteDance in uses). cninfo sources move to https.
  Nine more logos. `logos.py` moves from `data/logos/` to `tools/`, under the code's license.
- **20 December 2026, completeness.** Twelve research batches reopen the current flows still without an amount, one
  country at a time (United States, China, Taiwan, Japan, South Korea, the rest of the world), then the investments
  and the public money. Most of these flows now hold an estimate with its range and its written method (rule 58): 13%
  of the flows between companies have a published amount, 70% an estimate, 17% none. Ten companies enter (ASMPT, TTM,
  Helion, X-energy, CFS, Fervo, Firebird, Recursion, Eni, Jiechuang). A sale that is not AI hardware keeps no amount
  rather than its full total (rule 70). The proof of each flow (rule 69) now says whether its amount is estimated; an
  estimate no longer lowers the confidence of a sourced link.
- **20 December 2026, second completeness pass.** Ten more batches reopen the flows still without an amount, the
  companies still in no flow and the names left aside by the first pass. Sixteen companies enter, among them Harvey,
  Glean, Replit, Mercor, Surge AI, Nuro, Pony.ai, WeRide, VoltaGrid, Kairos Power, Panasonic, Goodman Group. 14% of
  the flows between companies now have a published amount, 71% an estimate, 15% none. An AI application enters only
  through a sourced purchase (rule 71). Rack parts a platform qualifies stay without an amount (rule 72). A cloud
  service bought with no named AI use is not written (rule 73). Money companies pay to governments leaves the public
  money.
- **21 December 2026, third pass.** Eleven batches reopen the flows still without an amount, the hardware makers
  still in no flow and the names reopened the day before. Six companies enter (Sierra, Lovable, OpenEvidence,
  Apptronik, Higgsfield AI, Browave); 52 flows between companies are added. 14% of
  the flows between companies now have a published amount, 72% an estimate, 14% none. The list of companies left out
  loses twelve rows that were batch notes rather than companies.
- **21 December 2026, fourth pass.** Seven more batches look for a second source behind the links in low
  confidence, an amount for the current flows without one, a flow for the companies in none. 111 links
  rise from low (63 to high, 48 to medium), so 265 of the 1,765 flows between companies stay in low. 19 flows gain an
  estimated amount; 7 lose theirs, being sales that are not AI hardware or cloud bought with no named AI use. 41 flows
  are added, among them TSMC's purchases from Fortune Electric, Kurita and Johnson Controls, named in its plant
  budgets. Humanoid (London) enters the models. 13% of the flows between companies now have a published amount, 74%
  an estimate, 13% none. A server bought from an assembler counts once, with its GPUs, at the
  assembler (rule 74). An old sale that is not AI hardware keeps no amount whatever its date (rule 75). The CI checks
  the tables and runs the fast tests on every push. It recomputes every result once a day.
- **21 December 2026, fifth pass.** Nineteen batches check the quotation behind each flow word for word, look again
  for the amounts still missing, the values of companies, the terms of debt rows and the public money left without an
  amount. 27 companies enter, among them Hugging Face, Canva, OpenRouter, Infosys, Wipro, HCLTech, NIO, XPeng,
  Li Auto, Hua Hong, Entergy, Xcel and Williams, each through a sourced flow with a tracked company; 49 flows are
  added. 33 flows gain an amount, 8 lose theirs, being sales made before the AI era for telecom or consumer
  equipment (rule 75). 55 links rise from low confidence. 21 companies gain a value, 21 debt rows a maturity.
- **21 December 2026, sixth pass.** Seventeen batches go on with the quotations, the values and the debt terms. Six
  companies enter (UBTech, AES, ALLETE, DTE Energy, Argentum AI, Zhongbei). Amazon's purchases of Trainium racks from
  Wiwynn are written (Amazon → Wiwynn, 2025); the rows of Meta and Microsoft to Wiwynn keep their AI servers only, so
  that the three rows stay under Wiwynn's AI revenue. Amounts are corrected where a source was misread (QIA in
  Anthropic's Series H, TSMC's 2012 stake in ASML, Oracle's AMD racks) and a supplier no source names is removed. 112
  flows gain the check of their quotation, 36 logos are added.
- **21 December 2026, seventh pass.** Sixteen batches look a second time for the amounts still missing, read the debt
  terms in the filings and give a first flow to companies that had none. Dominion, Duke Energy and Southern Company
  enter as utilities with a named contract (OpenAI → Southern, Microsoft → Duke, Amazon → Dominion). A layer
  `finance` is ready for the funds (rule 82), still empty. In the dependence test, an estimated yearly purchase now
  takes its amount over five years of the seller's backlog instead of an equal share of it (rule 83). Seven company
  values that were the size of a round, not a valuation, are removed.
- **21 December 2026, eighth pass.** The debt rows gain 204 bond tranches read in the filings (`debt/tranches.csv`)
  and their lenders where a filing names them. The project notes of CleanSpark's Sandersville site were written twice,
  under Meta and under CleanSpark; they now count once, with their issuer, so the AI-related debt at the mid reading
  falls by 2.3 bn USD. Every company left out now has its reason in English as well as in French.
- **21 December 2026, ninth pass.** An independent review reopens the amounts still missing after two searches. It
  estimates three by a method the earlier passes had not tried, then closes the others on a written reason. The
  sellers' survival test reads the latest filings. Oracle's cash leaves out the 6.5 bn USD of prepayments it must
  refund within a year after a US rule of November 2026. IREN's and Nebius's operating cash flows leave out their
  customer prepayments (decision 67). Nebius, Nscale and Galaxy's data-center segment are read by hand where XBRL
  stops. Tencent's lease at Oracle is past, since Oracle gave it up under US pressure. Argentum AI's GPUs stay out
  of the totals, as its release does not say it buys them. Yotta's bank loans take the dates of their rating letter.
- **21 December 2026, tenth pass.** The arithmetic of each estimate is reread against the pages already cited.
  The review corrects the sums, write the ECB rate used for each conversion and restore the methods that an
  older batch had overwritten. Batch edits now apply in the order the batches arrived, so the latest one wins on a
  shared cell. Six Chinese companies enter, among them Megvii, Geely and TAL. Seven data-center companies gain a
  value from their sourced MW at the price per MW of a comparable purchase. Meta's lease at Coravel counts half
  towards ACS, which owns half of the joint venture (decision 68).
- **21 December 2026, eleventh pass.** Large companies outside the AI trade enter as users when a sourced purchase
  ties them to a tracked company (decision 86): Novartis, Roche, Disney, ExxonMobil, Bank of America, Netflix,
  Shopify, Spotify and others. A missing amount is now always estimated by a written method, with its assumption
  named, unless a counting rule keeps it out (decision 87). The bounds of exact estimates widen where an
  assumption moves them. Taiwan dollar amounts take the central bank's yearly average.
- **21 December 2026, twelfth pass.** The amounts left empty after two searches and a review are estimated by a
  method the earlier passes had not tried, so do the purchases of the large buyers. SpaceX's filing shows that the
  press misread the growth of xAI's sales as their level, which shrinks xAI's API sales to Oracle and to Microsoft.
  A letter of intent, a warrant out of the money and a guarantee not called stay without an amount, since no money
  has moved (decisions 8, 66 and 68).

- **22 December 2026.** The country follow-up adds ASBIS in Cyprus. Its interim report records $2.317 billion in
  server and data-center infrastructure revenue in the first nine months of 2026. ASBIS names Supermicro among its
  suppliers. The recorded purchase uses an estimated supplier share. The debt register adds the outstanding
  maturities of the two ASML facilities for ZEISS and the representatives of an Applied Digital note placement.
  The evidence tables recover 58 archived URLs and fill the last two missing exclusion values.
- **27 December 2026.** The 310 estimates written as a single point (rule 58) are reopened one by one. 116 become
  the published amount, read in the filing or the release already cited, or a sum of published terms. 183 take a
  range whose bounds come from the method: lowest and highest exchange rate of the period, published pace,
  rounding of a published share, analysts' readings, first and last rent of a lease. 11 become a ceiling or a floor,
  among them CEC's stake in Montage, worth at most $0.16 billion since CEC left the ten largest shareholders.
  `tools/check_data.py` no longer flags any estimate without a range. The shares of a seller's backlog that its
  clients take away no longer sum above the backlog (`backlog_allocation.csv`). IREN's clients took 2.27 times its
  backlog, TeraWulf's 1.63 times.
  A review of every table then removes one duplicate: C2495 counted again Quantum Metric's use of Gemini, already
  in C1997 from the same Google Cloud page. Eighteen logos had been taken in their version for a dark background,
  white ink that drew nothing on the white page of the figures. Their ink is now near black, as `data/logos/SOURCES.csv`
  records. `tools/check_data.py` fails on any logo whose ink covers less than 1% of its box.
- **27 December 2026, figures.** The phone versions of the loop and of the public money now leave out a company that
  pays a state, as the desktop versions do. Both give $97B of current subsidies. In the cascade, the debt axis runs to
  $175B, past the largest 95th percentile ($174B). The axis used to stop at $125B and cut that range without a mark.
  Secondary text is printed in a darker gray, which clears a 4.5:1 contrast.
- **28 December 2026.** The 382 companies left out with a note to reopen are examined again, in two passes.
  Forty-two enter, among them Lattice Semiconductor, Wärtsilä, Trip.com, OPPO, vivo, Dongfeng and Rokid; the others
  stay out with the search written. Quanta Services leaves the dataset under decision 89, which takes 25% of
  data-center construction as AI in 2025: its AI work comes to about $0.93B, under the $1B threshold. Aolani stays
  out, put on the US Entity List on 18 December 2026. The 72 company values dated before 27 December 2024 are searched
  again, which gives Lancium, Inceptive and Silicon Box a newer one. The 16 pairs of flows that the checks took for possible
  duplicates prove distinct. Each row now says how it differs from its sibling.
- **1 January 2027, public pledges.** The European Union's InvestAI pledge enters for its public share, €50 billion
  (S407). The €150 billion announced by private investors at the same moment stays out. Japan's $550 billion pledge
  to the United States (S057) keeps its row. Its note now names the loans the Japanese public bank JBIC has signed
  under it, up to $1,976 million and $739 million, about $8.1 billion with the private banks. The paper's maps no longer
  add S061, a tranche of S057, to the whole pledge.

### Measures

- **2 January 2027, debt of the labs' vehicles corrected.** The version of 31 December added 192 billion dollars of
  vehicle debt to the debt in default, which gave 223 billion at the median and 294 at the 95th percentile. These
  figures were too high. They counted campuses whose rent Oracle owes, a loan whose rent Google guarantees, racks not
  yet delivered, money the lenders had not yet released. `data/debt/vehicle_rents.csv` now gives the share of each loan
  that no company but the failing lab repays. When OpenAI and Anthropic both stop paying, over one year with the market
  closed, the vehicles add 3 to 16 billion, so the total comes to 34 to 47 billion at the median, 176 to 190 at the 95th
  percentile. The debt in default without the vehicles stays at 31 and 173. A new reading of Broadcom's guarantees,
  `to_date`, takes the racks financed at the study date. It gives the high end.
- **2 January 2027, two figures easier to read.** The figure of the debt in default prints the median left of its bar,
  the value that 5% of the draws exceed at the end of the line. The median stood there before, where a reader looks for
  the high end. In the figure of public money, a country that pays less than $50 million reads `<0.1` instead of `0.0`.
- **31 December 2026, committee review.** Broadcom's residual value guarantees (D148, D362) now count, at the central
  reading, only the leases commenced at the study date (`started`), since a lessee that stops paying is delivered no
  further racks. Counting each rack scheduled within the horizon (`filed`) becomes the high case. Over one year with
  the market closed, when OpenAI and Anthropic both stop paying, Broadcom fails in 1.2% of draws instead of 46%. The
  median debt in default falls from 39 to 31 billion dollars. The shares of Oracle and CoreWeave stay as they were.
  The cascade also gives apart the debt of the off-balance vehicles repaid only by the failing labs' rents: 113
  billion for Anthropic, 79.4 for the Stargate campuses Oracle leases for OpenAI. Added to the debt in default, it
  gives 223 billion at the median and 294 at the 95th percentile in the same scenario (corrected on 2 January 2027).
- **31 December 2026, robustness readings.** Broadcom's 10-K (Note 14) calls its residual value guarantees of
  Anthropic's rack leases (D148, D362) on a lease default, not at the end of the lease: the central reading of the
  cascade stays as it was. Variants rerun the same draws with only the leases commenced at the study date, then with
  no call within the horizon (`results/cascade/guarantee_variants.csv`). Over one year with the market closed, when
  OpenAI and Anthropic both stop paying, Broadcom fails in 1.2% then 1.0% of draws instead of 46%. The round-trip
  share recomputed on the published amounts alone (`results/tables/roundtrip_published_only.csv`) comes to 9.8% of
  published purchases, then 3.7% of all purchases, against 5.6% on all amounts. No central result changes.
- **Default cascade.** Sellers that file outside the SEC take the test on their filed accounts
  (`data/cascade/finances_filed.csv`): Al Moammar, Larsen & Toubro, Datasection. Datasection's customer advances
  leave its operating cash flow (rule 67). Volta, Start Campus and Yotta, without published accounts, take the
  concentration rule. The lender of Prometheus's construction loans moves to Europe (rule 64).
- **Dependence in time.** The stages `equipment`, `power_cooling` and `materials` join the chain. The stage
  `lithography` keeps ASML alone (rules 32, 34, 48, 49).
- **Finn cycling index.** It is now defined for a closed loop, counted at its limit of 1.
- **27 December 2026, guarantees, study date and BIS reading.** A guarantee counts in the cascade at what it exposes
  at the end of the horizon, read in the filings (`data/debt/guarantee_exposure.csv`), not at its cap. When
  Anthropic stops paying without roll-over, Broadcom fails over one year in 10.9% of draws instead of 33.9%. Nvidia,
  whose guarantees of OpenAI's leases start in 2028, no longer fails in any scenario. The study date, 27 December
  2026, is written once in `csai.conventions`; the cascade, the stale values and the captions read it.
  `results/measures.json` adds the reading of BIS Bulletin 137: <!-- n:results/measures.json:deterministic.H1_mid.investments_with_trade_share|pct -->80.8<!-- /n -->% of the value of current investments is made
  between two companies that also trade (README, « Next to BIS Bulletin 137 »).
- **14 December 2026, nature and horizon of every amount.** `csai.nature` labels each amount as paid, committed or
  announced, with its periodicity and its horizon. The measures and the cascade read every published duration and
  every published end date. Twenty current purchases with a one-off amount gained a horizon. The yearly round-trip
  share went from 16.6% to 15.0%, then to 14.1% with the census of 15 December.
- **12 and 13 December 2026.** The yearly round-trip share, the share with Nvidia's guarantee (D086), the yearly
  receipts of each seller and Anthropic's nine-month revenue brought to a year are computed in the repository.
  CoreWeave's announced prepayments enter its cash in the cascade, minus the failed buyers' share. Galaxy Digital
  takes the test on its SEC accounts.

### Headline numbers

The headline numbers are recomputed from the tables above at each update, in `results/measures.json` and
`results/debt.json`. The run on the tables of 28 December 2026, with <!-- n:nodes -->1,369<!-- /n --> nodes, gives $<!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3,702<!-- /n --> billion of
current purchases, a round-trip share of <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5.6<!-- /n -->%, <!-- n:results/measures.json:deterministic.H1_mid.labs_share_of_purchases|pct -->54.5<!-- /n -->% of purchases by the two labs and $<!-- n:results/debt.json:totals.ai_debt.mid|int -->1,077<!-- /n --> billion of
AI-related debt at the mid reading. Earlier runs, from the latest back:

- $3,693 billion, 5.6% and 54.5% with 1,328 nodes on 22 December;
- $3,680 billion, 5.6% and 54.7% with 1,254 nodes on 22 December;
- $3,679 billion, 5.6% and 54.7% with 1,253 nodes on 21 December;
- $3,670 billion, 5.6% and 54.8% with 1,207 companies on 21 December;
- $3,668 billion, 5.6% and 54.8% with 1,157 companies on 21 December;
- $3,664 billion, 5.6% and 54.9% with 1,121 companies on 21 December;
- $3,667 billion, 5.6% and 54.9% with 1,122 companies on 21 December;
- $3,659 billion, 5.6% and 55.0% with 1,067 companies on 21 December;
- $3,644 billion, 5.7% and 55.2% with 998 companies on 21 December;
- $3,643 billion, 5.7% and 55.2% with 935 companies on 21 December;
- $3,633 billion, 5.7% and 55.4% with 935 companies on 21 December;
- $3,607 billion, 5.7% and 55.1% with 807 companies on 21 December;
- $3,605 billion, 5.7% and 55.1% with 801 companies on 21 December;
- $3,612 billion, 5.7% and 55.0% with 801 companies on 21 December;
- $3,603 billion, 5.7% and 55.1% with 798 companies on 21 December;
- $3,594 billion, 5.7% and 55.2% with 792 companies on 21 December;
- $3,585 billion, 5.7% and 55.4% with 765 companies on 21 December;
- $3,580 billion, 5.7% and 55.4% with 764 companies on the morning of 21 December;
- $3,576 billion, 5.7% and 55.5% with 758 companies on 20 December;
- $3,543 billion, 5.8% and 56.0% with 742 companies on 20 December;
- $3,441 billion, 5.9% and 57.6% with 732 companies;
- $3,432 billion and 57.7% with 724 companies on 19 December.

On 1 December 2026, with 80 companies, the yearly round-trip share stood at 16.6%.

### Documentation

[METHODS.md](METHODS.md) defines every measure with a worked example. [RULES.md](RULES.md) gives the counting rules,
each with a row of `data/`. The README states the study's limits, the proof mix by study zone and the date its tables
reflect.

### Résumé en français

Le recensement change l'objet de l'étude : elle suivait 80 entreprises choisies à la main, elle suit désormais chaque entreprise qui
passe le seuil écrit de sa couche. Elle en compte <!-- n:nodes|int,fr -->1 369<!-- /n --> dans <!-- n:zones -->18<!-- /n --> zones d'étude et <!-- n:countries -->56<!-- /n --> pays, avec leurs flux, l'argent public qu'elles
reçoivent et leur dette. Le 19 décembre, chaque ligne est rouverte face à sa source première. Les exclusions sont rouvertes selon des
consignes écrites (écarter en dernier recours, recouper par deux sources, estimer avec une fourchette). Le 20 décembre, Cognition et
Perplexity entrent dans les usages, les dépôts sud-coréens sont relus sans clé, un rachat payé en actions se compte une fois. La
cascade teste les vendeurs qui déposent hors de la SEC sur leurs comptes. Les avances de clients de Datasection sortent de son flux
d'exploitation. Le même jour, deux vagues de lots de recherche estiment, pays par pays, la plupart des montants qui manquaient. Seize
entreprises de plus entrent, dont Harvey, Glean, Replit, Pony.ai et Panasonic. Le 21 décembre, une troisième passe fait entrer
Sierra, Lovable, OpenEvidence, Apptronik, Higgsfield AI et Browave. Une quatrième passe le même jour fait monter 111 liens
de la confiance basse grâce à une seconde source ; elle ajoute 41 flux, dont les achats de TSMC nommés dans ses budgets d'usines,
puis Humanoid. Un serveur acheté à un assembleur se compte une fois, GPU compris (règle 74). Une cinquième passe relit mot pour mot la citation de chaque flux ; 27 entreprises de plus entrent, dont Hugging Face, Canva,
OpenRouter, Infosys et NIO. Désormais 10 % des flux entre
entreprises ont un montant publié, 85 % une estimation, 5 % aucun montant. Une neuvième passe relit les montants restés vides après deux recherches ; elle en estime trois et clôt les autres sur un motif écrit. Le test de survie des vendeurs lit leurs derniers dépôts : la trésorerie d'Oracle perd les 6,5 Md$ d'avances qu'il doit rembourser après une règle américaine de novembre 2026, le bail de Tencent chez Oracle passe au passé. Une dixième passe relit l'arithmétique des estimations sur les pages déjà citées et écrit le taux BCE de chaque conversion ; six entreprises chinoises entrent, dont Megvii, Geely et TAL. Une onzième passe fait entrer les grandes entreprises hors du secteur qui achètent de l'IA à une entreprise suivie (décision 86), de Novartis et Roche à ExxonMobil, Netflix et Spotify. Un montant manquant s'estime désormais toujours par une méthode écrite, sauf règle de comptage contraire (décision 87). Une douzième passe estime les montants restés vides après deux recherches et une relecture ; le dépôt de SpaceX ramène les ventes de l'API de xAI à leur vrai niveau. Le 27 décembre, les 310 estimations écrites en un seul point reçoivent un montant publié ou une fourchette. Dans la cascade, une garantie compte désormais pour l'exposition que donnent les dépôts. La part du carnet qu'emportent les clients d'un vendeur ne dépasse plus ce carnet. Une relecture des tables de data/ retire un doublon. Dix-huit logos pris dans leur version pour fond sombre ne dessinaient rien sur la page blanche des figures : leur encre passe au presque noir. Les figures pour téléphone appliquent désormais la règle qui exclut de l'argent public une entreprise payant un État. Le 28 décembre, les 382 entreprises écartées avec une note de réouverture sont réexaminées en deux passes ; 42 entrent, dont Lattice Semiconductor, Wärtsilä, Trip.com, OPPO, vivo, Dongfeng et Rokid. Quanta Services quitte le relevé selon la décision 89, qui compte 25 % d'IA dans la construction de centres de données en 2025. Les seize paires de flux que les contrôles prenaient pour des doublons se révèlent distinctes. La méthode ([METHODE.md](METHODE.md)) et les règles de comptage ([REGLES.md](REGLES.md)) deviennent publiques. Le 31 décembre, des lectures de contrôle s'ajoutent sans changer aucun résultat central. Le même jour, après la relecture des comités, la lecture centrale des garanties de Broadcom ne compte plus que les baux déjà commencés, si bien que Broadcom tombe dans 1,2 % des tirages au lieu de 46 % quand les deux laboratoires cessent de payer, marché fermé. La dette de véhicules hors bilan s'ajoute à la dette en défaut, pour un total de 223 Md$ en médiane que la version du 2 janvier corrige. La cascade reprend ses tirages sans appel, dans l'horizon, des garanties de valeur résiduelle que Broadcom donne aux baux d'Anthropic. La part d'aller-retour se recalcule sur les seuls montants publiés, où elle fait 9,8 % des achats publiés puis 3,7 % de tous les achats. Le 1er janvier 2027, la promesse InvestAI de l'Union européenne entre pour ses 50 milliards d'euros publics, sans les 150 milliards annoncés par des investisseurs privés. Celle du Japon garde sa ligne, complétée par les prêts que la banque publique JBIC a signés. Le 2 janvier, la dette des véhicules est corrigée. Le chiffre du 31 décembre comptait des campus dont Oracle doit le loyer, un prêt dont Google garantit le loyer, des baies pas encore livrées, de l'argent pas encore versé. Quand les deux laboratoires cessent de payer, marché fermé, ces véhicules ajoutent désormais 3 à 16 Md$. Le total va de 34 à 47 Md$ en médiane, de 176 à 190 Md$ au 95e centile.
Les nombres phares sont recalculés à chaque mise à jour des tables. Sur celles du 28 décembre 2026, les achats en cours
atteignent <!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int,fr -->3 702<!-- /n --> Md$, la part d'aller-retour <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct,fr -->5,6<!-- /n --> %, la part des deux laboratoires <!-- n:results/measures.json:deterministic.H1_mid.labs_share_of_purchases|pct,fr -->54,5<!-- /n --> % et la dette liée à
l'IA <!-- n:results/debt.json:totals.ai_debt.mid|int,fr -->1 077<!-- /n --> Md$ en lecture médiane.

## 1.1, 1 December 2026

The study follows 80 companies that make or buy AI, the governments that fund them and their AI-related debt. The
repository opens on 10 December 2026 with the data, the code and the eleven figures in French and English.

### Résumé en français

L'étude suit 80 entreprises qui fabriquent ou achètent l'IA, les États qui les financent et leur dette liée à l'IA.
Le dépôt ouvre le 10 décembre 2026 avec les données, le code et les onze figures en français et en anglais.

## 1.0.0

First version of the dataset, with 69 companies.

### Résumé en français

Première version du relevé, avec 69 entreprises.
