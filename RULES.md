# Counting rules

[🇫🇷 REGLES.md](REGLES.md) · [🇬🇧 RULES.md](RULES.md)

These rules decide what becomes a row of `data/`, under which name, with which amount. Each one changes a published
number. Each comes with a row of `data/` that applies it, so a reader checks the rule on a real case. Each rule keeps its number in the study's decision log, so that a commit message or a calculation note that cites it leads back here. When two rules collide, the later one prevails. The measures that read these rows are
defined in [METHODS.md](METHODS.md).

## Who enters the census

**Written threshold per layer** (rules 5, 6, 8, 65, 71). A company enters when it passes the threshold of its layer. A model
maker trains its own foundation models and has released one or raised at least $100 million. A compute company has at least 100 MW of AI capacity tied to a commitment (financing, construction started,
client signed). Failing that, it has raised at least $500 million for AI compute, from equity, debt or its own
cash. A colocation operator counts when a source
names an AI tenant. A hardware maker has at least $1 billion of revenue or value, of which AI data centers make at
least 20% or $1 billion. A user is an AI application worth at least $1 billion that buys, on a source, from a
company already followed. Money it receives from a followed company (Google or Nvidia investing) does not count, since
only its purchases send money back into the system. A compute rental contract counts toward no threshold, since it is a flow between two companies. *Example.* Cognition, an AI application built on other companies' models, enters the uses through its
purchases from Anthropic (C1440, `≈ 0.2–0.5/yr`) and its valuation of $78 billion.

**Funds and asset managers** (rules 81, 82). A fund or an asset manager enters the `finance` layer when it has
committed at least $1 billion to companies already followed, in equity or in debt, on source. Its money comes from its
own investors, so it belongs to none of the four layers of the AI stack. *Example.* Pimco, which lends to Nscale
(D077 in `data/debt/instruments.csv`), is examined on this rule: its loans to followed companies and its stakes in
them are added up, on source.

**An estimate decides when nothing is published** (rule 59). A company whose AI share is not published enters when the
best cross-checked estimate passes the threshold. Its value shows the mention "estimated" and gives the method. The same rule holds for a colocation operator whose AI tenant two sources name, as for an announcement whose commitment rests on concordant
sources. *Example.* Baixin enters on its estimated AI server orders, revenue not published. Its flows start at C1398.

**Revenue before orders** (rule 1). The threshold is judged on revenue. An order serves only until the year's revenue is published. The `value_measure` column then flags the value as an order. *Example.* Huakun Zhenyu publishes no revenue, so its value is the order it won in China Mobile's AI server tender, written as such: C1329 (China Mobile → Huakun Zhenyu, at least ≈ 1.75).

**A dated value keeps its date** (rule 7). An entry threshold does not expire: a sum raised stays raised, a 100 MW site
stays built. The value keeps its `value_date` and gives way to a newer one as soon as a source publishes it. A value
more than two years old is flagged as stale. *Example.* Zeiss keeps a valuation dated 2016. Its flow C722 (ASML →
Zeiss, 5.0/yr) is current.

**The headquarters decide the country** (rules 9, 28, 30, 43). A regulatory filing decides first. Without one, the place
of founding, where the research team works, decides. The commercial city goes into the notes. Moving a company
already followed to another country takes a filing or two independent sources, never one article alone. Each
company keeps both its country and its study zone. *Example.* Poolside stays in France on the French company
register (SIREN 977 666 437), against one press article that placed it in San Francisco. Its flows include C033
(Nvidia → Poolside, 6.6).

**The layer follows the current business** (rules 11, 26). A company that changes trade changes layer on the date of the
change, read in a filing. Flows dated before stay as they are. *Example.* Groq passes from chips to compute on 24
December 2025, the day it ceded its chip license to Nvidia, a payment written in C005 (Nvidia → Groq, 13 + 4).

**A subsidiary absorbed into a parent takes its name** (rule 29). Once an acquisition closes, the target's flows are
written in the buyer's name, with "via" the target in the calculation. *Example.* Ampere belongs to SoftBank since
25 November 2025. Oracle's sale of its stake is C609 (SoftBank → Oracle, 4.3, via Ampere).

## How a flow is sourced

**Primary source first.** A filing to a market regulator comes first, the company's release next, reputable press
last. A figure read in the press is sought in the filing, which replaces the article once found. *Example.* C1094
(TSMC → Lam Research) rests on Lam Research's 10-K, read on sec.gov.

**Cross-check by two sources** (rule 57). Two independent sources that agree count as a primary source to name a
counterparty, a direction of payment or a parent company, with `confidence` = medium. A broker's note, an anonymous
source or an inference of our own triggers the search for a second source. If the second source is found, the row
stays at medium. Otherwise it stays at low with the search written in its calculation. *Example.* C922 (Meta →
Wiwynn, ≈ 5.5/yr) is estimated at medium confidence, since a source names Meta for more than half of Wiwynn's
revenue.

**Estimate with a range** (rule 58). A missing amount, AI share or value is estimated by a method written in the calculation. The usual methods are a share of a segment, a unit price times a volume, a prorated share of a funding round, a valuation from the multiple of neighboring rounds. The row shows `proof` = estimated and a range (`bound` = range), instead of an exact figure. Its `confidence` stays the confidence that the flow exists (rule 69), high when a filing names the link, low only when the link itself rests on an estimate or a single source. An estimate does not replace a published figure. It gives way as soon as one appears. For *example*, C1440 (Cognition → Anthropic, `≈ 0.2–0.5/yr`) estimates Cognition's spending on Anthropic's models from its revenue: about two thirds of what it spends on outside models.

**Leave out as a last resort** (rules 56, 61). A company, a link or an amount leaves only after a recorded search: the
sources sought (filing, release, press in the country's language, analysts' notes, earnings calls, registers), the
sources found, the reason for the failure. Before dropping a link that an exhaustive filing seems to contradict, the
search looks for the group's other entities under other names (funds, subsidiaries, nominees). *Example.* Zhipu's
prospectus lists no Xiaomi among its investors, yet Xiaomi's fund Hanxing holds part of one subscriber. The link
returns as C1397 (Xiaomi → Zhipu, `≈ 0.0035–0.007`).

**An unnamed client in a filing** (rules 37, 39, 46). Some filings give the amount of their "customer A" without naming it. That amount
attaches to a company only when another source names that company as a client. When one named company is among the anonymous top
clients, the top amount becomes its ceiling, not an exact value. When a filing names k companies for k anonymous shares, each receives
the range from the smallest to the largest share. *Examples.* C927 (MediaTek → TSMC, up to ≈ 5.9/yr). C1094 to C1097 (TSMC, Samsung,
Micron, SK hynix → Lam Research, each `≈ 2.79–3.72/yr`, from 12 to 16% of $23.23 billion).

**"Multibillion" means at least 2** (rule 45). When a primary source calls a payment from one party to the other
"multibillion" without a figure, the flow receives the floor `at least 2`, the smallest plural of a billion. A
partnership paid on both sides keeps `n.d.`. *Example.* C584 (Nvidia → Coherent, at least 2).

**AI mixed with other trade** (rule 60). When the published amount of a link mixes AI with other business (phone
assembly, consumer electronics, logistics), the AI share is estimated and becomes the amount. The published total
stays in the calculation as the ceiling. *Example.* C1129 (Apple → Luxshare, `≈ 0.04–0.2/yr`), where the published
total of about $26 billion is mostly iPhone assembly.

**A sale that is not AI hardware** (rules 70, 73, 75). When the sale named between two companies is not AI hardware (cameras,
consumer storage, passive components), no basis exists for an AI share. The row keeps `n.d.` instead of the full
purchase. A generic cloud service bought with no named AI use (sensor data on Azure, for instance) is not written at
all. *Example.* C1064 (Xiaomi → Samsung Electro-Mechanics), whose sales to this buyer are passive components
and camera modules. The rule holds whatever the date: boards sold to Huawei for telecom
equipment in 2016 (C1577) stay `n.d.` like the cables of C1633.

**Buying a business is a purchase** (rule 50). Money paid to another company for an asset, an activity or a stake it
holds is a `purchase`. `investment` is money entering the capital of the company that receives it. A purchase paid in
cash at closing is a one-off payment with the status `past`. A rejected bid keeps its kind but stays `mentioned`.
*Examples.* C607 (Sanmina → AMD, ZT Systems' manufacturing), C826 (Unisplendour → HPE, 30% of H3C).

**Cloud marketplace payouts** (rule 52). A current yearly flow is computed on the latest published base. Where a split is
not published, each party receives half as the central value, with a range from half to one and a half times its
part, so that the mid values add up to the published total. *Example.* C152 (Google → Anthropic) and C1093 (Amazon →
Anthropic), `≈ 4.1–12.2/yr` each, from Anthropic's filed revenue of the first nine months of 2026.

## Never counting the same money twice

**Money inside a group** (rules 38, 62). Money between a parent and a subsidiary is not a flow. *Example.* Wistron
controls Wiwynn: both are companies of the dataset, no flow runs between them. Meta's purchases from Wiwynn are
written (C922).

**Designated assemblers** (rules 47, 62, 72). Money a platform's designated assemblers pay a supplier the platform chose is not
written as the platform's purchase, since the platform's purchases from its assemblers already count it. The link
stays `n.d.` with the published figure in the calculation. The same holds for the rack parts a platform qualifies
(cold plates, quick connectors, rails, laminates, chassis), which its assemblers pay for, whereas test equipment the
platform buys itself keeps its estimate. *Example.* C1006 (Nvidia → Victory Giant, `n.d.`), where
the forecast of more than CNY 10 billion for 2025 stays in the calculation.

**A server counted once, with its GPUs** (rule 74). The customer → assembler row (Dell, Supermicro, HPE) counts the
whole server with its GPUs, which is what the customer pays the assembler; the GPUs the assembler buys go on the
assembler → Nvidia row. When a customer → Nvidia row already carries those GPUs, the assembler's row counts the server
without them. *Example.* C328 (Fluidstack → Dell) counts whole servers, whereas C338 (Mistral → Dell) stays `n.d.`
because C334 already carries Mistral's GPUs.

**An acquisition paid in shares counts once** (rule 66). Swapping the target's shares for the buyer's moves value without
creating money: the shareholders receive nothing to spend. The value is already counted in their investment in the
target. That investment stays written. No acquisition flow is written. An acquisition paid in cash is a purchase (rule
50). *Example.* Cursor's merger into SpaceX creates no flow. The earlier investments in Cursor by Nvidia (C1422) and
Google (C1423) stay, estimated.

**Money goes to the company that received it** (rule 68). A payment counts for its recipient, even if another company buys
the recipient later. *Example.* Google's $2.4 billion of July 2025 for a Windsurf license and the hiring of its leaders
went to Windsurf's shareholders and staff, before Cognition bought the rest. No Google → Cognition flow is written.
Cognition's own flows run from C1439 to C1443.

**A tranche of a pledge counts once.** A state flow that is part of a larger pledge keeps its own row. A total by
country counts that flow only once. *Example.* Japan's 33.3 for SB Energy's gas plants (S061) belongs to its $550
billion pledge to the United States (S057).

**A public pledge counts for its public share.** A state or the European Union that announces an amount gets a row, even
with no recipient named, if nothing shows a habit of breaking its pledges. Private money announced at the same moment
stays out. *Example.* InvestAI (S407) counts the Union's €50 billion, without the €150 billion pledged by private
investors. Japan's $550 billion (S057) counts in full, although the deal covers the whole economy and prices no share
for AI.

**A duplicate leaves.** Two rows that describe the same payment keep one. *Example.* C654 left as a duplicate of
C488 (Equinix → atNorth, 0.869).
**A fund's loan stays a loan** (rule 82). A loan from a fund is written once, in `data/debt/instruments.csv`, whose
lender points to the fund's node through `dataset_node`. A flow from the fund to the borrower holds only equity.
`make check` warns when a fund's loan and its investment flow reach the same borrower. *Example.* Pimco's loan to
Nscale (D077) stays in the debt files, without any Pimco → Nscale flow.

## Public money and debt

**A state-controlled group is a public vehicle** (rules 13, 22, 35). A group controlled by a state that is not a company of
the dataset writes its money into the public flows. A state group that is a company of the dataset (China Mobile,
China Telecom) writes its flows with the companies. *Example.* Aramco's $2.6 billion for 49% of Humain is S011 in
`flows_states.csv`.

**A public loan goes into the debt only** (rule 63). A loan from a public bank or a state goes into
`debt/instruments.csv`, never also as a grant in `flows_states.csv`. *Example.* TSMC's CHIPS loan (D172) is written in the
debt, its grant alone in the public money (S136). BNDES's loan to Scala is D371.

**A syndicated loan takes the zone of its lead banks** (rule 64). When the lead banks are named, the whole loan goes to
their zone, since the banks' shares are not published. *Example.* Meta's construction loans for Prometheus (D108),
led by Natixis with Société Générale, count in Europe, although MUFG, RBC and SMBC follow.

**An undrawn line is not debt** (rule 41). A credit line without a published drawn amount goes into the layer `undrawn`,
never `debt`. *Example.* D075 (Crusoe, up to 0.75 from Brookfield).

**Debt tied to AI by its source** (rules 31, 36, 42). `ai_link` = `direct` only when a source ties the debt to AI.
`ai_era` covers the general debt issued since September 2025 by a large spender on compute or data centers. `legacy`
is older. The general debt of a diversified group or of a hardware supplier that runs no data centers is not
written, only its part tied to AI. *Example.* D178 (Broadcom, 4.5, `ai_era`) against D179 (Broadcom, ≈ 50.4,
`legacy`).

**Two concordant filings name a lender** (rule 51). When the lender's filing and the borrower's describe the same facility
(same amount, same window, same wording) without naming each other, matching the two filings beats a press
attribution. Confidence stays medium, since the match is ours. *Example.* Oracle's supplier facility of $15.7 billion
(D351) goes to Broadcom, on Broadcom's 10-K.

## What the measures read

**A fund's money comes from outside** (rule 82). The core measures (purchases, round trips, Finn's index, Leontief's
tracing, the labs' coverage) read only the flows between companies of the four layers. A fund neither buys nor sells in
the AI stack, so `make check` refuses a purchase that touches one. Its investments stay `investment` flows, read in the
layer matrices and in the `finance` block of `results/measures.json`. *Example.* MGX's stake in OpenAI, once MGX is a
node, counts in the finance row of the investment matrix, never in the round-trip share.

**Customer advances leave the operating cash flow when they make most of it** (rule 67). Revenue a client pays in advance
for a service not yet delivered swells the operating cash flow. When it makes most of the flow, it leaves the
default cascade's test. *Example.* Datasection, whose advances made 89% of its operating cash flow over four quarters
(EDINET S100ZI74): its flow falls from 17.6 to 1.85 billion yen. Its flows include C856 (Tencent → Datasection,
1.2). CoreWeave keeps its filed flow, since its advances follow deliveries under way.

**Every published duration is read.** A promise spread over its published duration, or up to its published end date,
counts per year on that duration in the yearly round-trip share and in the cascade. Without a published duration or
end date, the measures take 3, 5 or 8 years and the cascade five. *Example.* C183 (OpenAI → Oracle, over 300) runs
over the five years of its 4.5 GW contract.

**Stages of the dependence** (rules 32, 34, 48, 49). The stage `lithography` keeps ASML alone, because its durations are
those of EUV, which has no second maker. Other chip-making tools go to `equipment`, power and cooling makers to
`power_cooling`, substrates and chemicals to `materials`, each with its own sourced durations. *Example.* Lam
Research belongs to `equipment`, so TSMC's dependence through C1094 reads the durations of etch and deposition tools,
not those of EUV.
