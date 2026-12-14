"""Nature, periodicity and horizon of every amount of the company flows, derived by explicit rules.

An amount of the dataset says how much; this module says what kind of money it is. The columns below are derived from
the columns already in ``data/flows_companies.csv``, from the calculation note (``calculation_en``) and from a short
table of manual overrides (``data/flows_nature_overrides.csv``):

- ``amount_nature``: ``paid`` (money already paid: a closed investment, a past or delivered purchase, a yearly
  purchase measured on a past period), ``committed`` (a promise to pay: a signed contract, a filed commitment, a lease,
  an investment tranche still to come) or ``announced`` (an announcement without a contract: talks, letter of intent,
  memorandum of understanding, scale target, export authorization, bid);
- ``periodicity``: ``one_off``, ``yearly`` or ``both``, read from the stock and yearly columns, empty when the amount
  is not disclosed;
- ``horizon_years`` and ``horizon_source``: the length of a multi-year promise, in years. ``published`` when the
  note states the duration (« over 5 years », « 10-year », « five-year », « 33 months »), ``end_date`` when the
  note gives an end date (« through 2033 », « to April 2036 ») and the horizon runs from the flow's date to it,
  ``default`` when no source gives either and the study's convention of five years applies (a commitment or an
  announcement with a one-off part), empty otherwise.

The rules are applied in a fixed order, stated in :func:`classify`; an override replaces the result of the rules for
one row, with its source and its quotation.

Notes
-----
Only the ``published`` horizons whose wording the code has always read (``LEGACY_YEARS``) feed ``csai.cascade`` and
``csai.measures``, so that the results stay those of the published study; the other published or dated horizons are
listed in the table and in ``measures.json`` (``amount_nature.horizon_not_used``) with the effect they would have.

Run ``python -m csai.nature`` (part of ``make results``). Writes ``results/tables/flows_nature.csv``.

See Also
--------
csai.amounts : the parser of the amount strings, which gives ``bound`` and ``proof``.
csai.svg : the visual code of the nature of an amount, shared by the figures.

Examples
--------
>>> row = dict(flow_id="X", kind="purchase", status="talks", amount_text_en="≈ 20", calculation_en="talks",
...            stock_mid=20.0, yearly_mid=0.0, disclosed=True, date="2025-09", year=2025)
>>> classify(row)["amount_nature"]
'announced'

Author
------
Warith Harchaoui <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith Harchaoui"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
TAB = ROOT / "results" / "tables"
OVERRIDES = DATA / "flows_nature_overrides.csv"

# The three natures, in the order of every table and legend: what has been paid, what is promised, what is only said.
NATURES = ("paid", "committed", "announced")
# The study's convention for a promise whose duration no source gives, in years (the central value of csai.cascade).
DEFAULT_YEARS = 5.0

# The wording of a published duration the code has always read. Only this wording feeds csai.cascade and
# csai.measures: "over 5 years", "for about 3 years", "for ≈ 4 years" or "10-year".
LEGACY_YEARS = re.compile(r"(?:over|for)\s+(?:about\s+|≈\s*)?(\d+(?:\.\d+)?)\s*years?|(\d+)-year", re.I)
# Numbers written as words in a duration ("five-year agreement", "over seven years").
_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
          "twelve": 12, "fifteen": 15, "twenty": 20}
_WORD_YEARS = re.compile(r"\b(" + "|".join(_WORDS) + r")(?:[- ]and[- ]a[- ]half)?[- ](?:contract[- ])?years?\b", re.I)
# A duration in months: "$920M/month × 33 months".
_MONTHS = re.compile(r"(\d+)\s+months\b", re.I)
_MONTH_NAMES = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                            "september", "october", "november", "december"), start=1)}
_MON = r"(?:(" + "|".join(_MONTH_NAMES) + r")\s+)?"
# An end date: "through 2031", "through October 2030", "through end-2033", "to April 2036", "until 2030".
_END = re.compile(r"\b(?:through|until|to)\s+(?:end-)?" + _MON + r"(20[2-4]\d)\b", re.I)
# An explicit start in "April 2026 to July 2033" or "May 2026 to April 2036".
_SPAN = re.compile(_MON + r"(20[2-4]\d)\s+to\s+" + _MON + r"(20[2-4]\d)\b", re.I)

# Rule 1, an announcement without a contract, whatever the status: the note says so in these words.
ANNOUNCED_CUES = re.compile(
    r"letter of intent|memorandum of understanding|not an order|scale target|unconfirmed plan|"
    r"preliminary deal|a bid, not|takeover bid|planned participation|not cash (?:paid|in)|no cash paid|"
    r"announced then (?:abandoned|dropped)|export authori[sz]|no order confirmed|framework|customer demand|"
    r"under appraisal|“could”", re.I)
# Rule 1 also reads « talks », but only for a flow that is not running: the note of a running flow often mentions
# talks about something else (a later round, another supply deal).
TALKS = re.compile(r"\btalks\b", re.I)
# Rule 4 and 5, a promise to pay: the note names a contract, a lease, an order or a commitment.
CONTRACT_CUES = re.compile(
    r"\bcontract(?:s|ed)?\b(?!-)|agreement|\blease|leased|leases|commitment|\bcommit(?:s|ted)?\b|obligations|must spend|"
    r"\bordered\b|order of|\border\b|statements? of work|\bsigns?\b|signed|non-cancelable|notes priced|will invest|"
    + LEGACY_YEARS.pattern, re.I)
# Rule 5, a yearly purchase is a promise only when the note names a contract or a lease running for years: an order
# named in passing does not turn spending measured on a past period into a promise.
YEARLY_CONTRACT_CUES = re.compile(
    r"\bcontract(?:s|ed)?\b(?!-)|agreement|\blease|leased|leases|commitment|obligations|must spend|"
    + LEGACY_YEARS.pattern, re.I)
# Rule 5, a one-off purchase already paid: delivered, bought or booked in the accounts of a past period.
PAID_CUES = re.compile(
    r"\d\s+\w+\s+delivered\b|purchase completed|capital purchases|cost of (?:revenue|sales)|\bbought\b|"
    r"\bshipped\b|stockpiled|\bsupplies\b|\bsold\b|license of the|added in 20", re.I)
# Rule 3, an investment already paid in.
PAID_IN = re.compile(r"paid in|cumulative investment|converted|closed", re.I)


def _decimal_year(year: int, month: int | None, end: bool) -> float:
    """Return a date as a decimal year.

    Parameters
    ----------
    year : int
        The year.
    month : int or None
        The month (1 to 12), or None when only the year is known.
    end : bool
        True reads the date as the end of its month (or of its year), False as its start.

    Returns
    -------
    float
        The decimal year, 2026.0 being 1 January 2026.
    """
    if month is None:
        return year + (1.0 if end else 0.0)
    return year + (month if end else month - 1) / 12


def _start(row: dict) -> float:
    """Return the start of a flow as a decimal year, from its ``date`` column (``YYYY-MM-DD``, ``YYYY-MM`` or ``YYYY``).

    Parameters
    ----------
    row : dict
        One row of ``flows_companies.csv``.

    Returns
    -------
    float
        The decimal year; the ``year`` column when ``date`` is empty.
    """
    d = str(row.get("date") or "")
    m = re.match(r"(\d{4})(?:-(\d{2}))?", d)
    if not m:
        return float(row["year"])
    return _decimal_year(int(m.group(1)), int(m.group(2)) if m.group(2) else None, end=False)


def published_years(note: str) -> tuple[float, bool]:
    """Read a published duration in a calculation note.

    Parameters
    ----------
    note : str
        The ``calculation_en`` text.

    Returns
    -------
    years : float
        The duration in years, NaN when the note states none.
    legacy : bool
        True when the duration is written in the wording of ``LEGACY_YEARS``, the one ``csai.cascade`` reads.

    Examples
    --------
    >>> published_years("4.5 GW over 5 years")
    (5.0, True)
    >>> published_years("five-year agreement")
    (5.0, False)
    """
    m = LEGACY_YEARS.search(note)
    if m:
        return float(m.group(1) or m.group(2)), True
    m = _WORD_YEARS.search(note)
    if m:
        # "five and a half years" adds the half
        half = 0.5 if "half" in m.group(0).lower() else 0.0
        return _WORDS[m.group(1).lower()] + half, False
    m = _MONTHS.search(note)
    if m and int(m.group(1)) >= 12:
        return round(int(m.group(1)) / 12, 2), False
    return math.nan, False


def end_date_years(note: str, row: dict) -> float:
    """Read an end date in a calculation note and return the years from the start of the flow to it.

    Parameters
    ----------
    note : str
        The ``calculation_en`` text.
    row : dict
        The row, for its ``date`` (the start when the note gives none).

    Returns
    -------
    float
        Years, rounded to one decimal; NaN when the note gives no end date or when it falls before the start.

    Examples
    --------
    >>> end_date_years("April 2026 to July 2033", {"date": "2026-04", "year": 2026})
    7.3
    """
    sp = _SPAN.search(note)
    if sp:
        m1, y1, m2, y2 = sp.groups()
        start = _decimal_year(int(y1), _MONTH_NAMES.get((m1 or "").lower()), end=False)
        end = _decimal_year(int(y2), _MONTH_NAMES.get((m2 or "").lower()), end=True)
    else:
        m = _END.search(note)
        if not m:
            return math.nan
        start = _start(row)
        end = _decimal_year(int(m.group(2)), _MONTH_NAMES.get((m.group(1) or "").lower()), end=True)
    return round(end - start, 1) if end > start else math.nan


def periodicity(row: dict) -> str:
    """Return the periodicity of an amount, read from its stock and yearly columns.

    Parameters
    ----------
    row : dict
        One row of ``flows_companies.csv``.

    Returns
    -------
    str
        ``one_off``, ``yearly``, ``both``, or an empty string when the amount is not disclosed.
    """
    if not row["disclosed"]:
        return ""
    st = row["stock_mid"] or 0.0
    yr = row["yearly_mid"] or 0.0
    st, yr = (0.0 if isinstance(v, float) and math.isnan(v) else v for v in (st, yr))
    if st > 0 and yr > 0:
        return "both"
    return "yearly" if yr > 0 else "one_off"


def nature(row: dict) -> tuple[str, str]:
    """Return the nature of a flow and the rule that gave it.

    The rules, in order, the first that applies wins:

    1. the note announces without a contract (``ANNOUNCED_CUES``), or mentions talks about a flow that is not running
       (status other than ``active`` and ``reduced``), or the status is ``talks``: ``announced``;
    2. the status is ``past``: ``paid``;
    3. an investment: ``paid`` when the note says it was paid in or closed; ``committed`` when the amount is a
       ceiling (« up to ») or the note promises it, or when the status is ``announced``; ``paid`` otherwise;
    4. a purchase whose status is ``announced`` or ``mentioned``: ``committed`` when the note names a contract
       (``CONTRACT_CUES``), ``announced`` otherwise;
    5. a purchase with only a yearly part: ``committed`` when the note names a contract, ``paid`` otherwise (spending
       measured on a past period);
    6. a purchase with a one-off part: ``paid`` when the note says it was delivered, bought or booked
       (``PAID_CUES``) and names no contract, ``committed`` otherwise.

    Parameters
    ----------
    row : dict
        One row of ``flows_companies.csv``.

    Returns
    -------
    nature : str
        ``paid``, ``committed`` or ``announced``.
    rule : str
        The rule that applied, ``r1`` to ``r6``.
    """
    note = str(row.get("calculation_en") or "")
    text = str(row.get("amount_text_en") or "")
    running = row["status"] in ("active", "reduced")
    if row["status"] == "talks" or ANNOUNCED_CUES.search(note) or (not running and TALKS.search(note)):
        return "announced", "r1"
    if row["status"] == "past":
        return "paid", "r2"
    if row["kind"] == "investment":
        if PAID_IN.search(note) and "up to" not in text:
            return "paid", "r3"
        if "up to" in text or re.search(r"will invest|committed to|commitment", note, re.I) \
                or row["status"] == "announced":
            return "committed", "r3"
        return "paid", "r3"
    contract = bool(CONTRACT_CUES.search(note))
    if row["status"] in ("announced", "mentioned"):
        return ("committed" if contract else "announced"), "r4"
    if periodicity(row) == "yearly":
        return ("committed" if YEARLY_CONTRACT_CUES.search(note) else "paid"), "r5"
    if PAID_CUES.search(note) and not contract:
        return "paid", "r6"
    return "committed", "r6"


def horizon(row: dict, nat: str) -> tuple[float, str, bool]:
    """Return the horizon of a flow in years, its origin and whether csai.cascade reads it.

    Parameters
    ----------
    row : dict
        One row of ``flows_companies.csv``.
    nat : str
        The nature of the flow, as :func:`nature` returns it.

    Returns
    -------
    years : float
        The horizon in years, NaN when it does not apply.
    source : str
        ``published``, ``end_date``, ``default`` or an empty string.
    legacy : bool
        True when the duration is written in the wording ``csai.cascade`` and ``csai.measures`` read.
    """
    note = str(row.get("calculation_en") or "")
    yrs, legacy = published_years(note)
    if not math.isnan(yrs):
        return yrs, "published", legacy
    # the end date matters only for a promise still running
    if nat != "paid":
        yrs = end_date_years(note, row)
        if not math.isnan(yrs):
            return yrs, "end_date", False
    # the convention applies to a promised one-off purchase (a yearly amount already says how much per year)
    if row["kind"] == "purchase" and nat != "paid" and periodicity(row) in ("one_off", "both", ""):
        return DEFAULT_YEARS, "default", False
    return math.nan, "", False


def classify(row: dict) -> dict:
    """Classify one row: nature, the rule that gave it, periodicity and horizon.

    Parameters
    ----------
    row : dict
        One row of ``flows_companies.csv``.

    Returns
    -------
    dict
        ``amount_nature``, ``nature_rule``, ``periodicity``, ``horizon_years``, ``horizon_source`` and
        ``horizon_legacy`` (True when csai.cascade reads the horizon).
    """
    nat, rule = nature(row)
    yrs, src, legacy = horizon(row, nat)
    return dict(amount_nature=nat, nature_rule=rule, periodicity=periodicity(row), horizon_years=yrs,
                horizon_source=src, horizon_legacy=legacy)


def load_overrides() -> pd.DataFrame:
    """Read the manual overrides, one row per flow the rules classify badly.

    Returns
    -------
    pandas.DataFrame
        ``data/flows_nature_overrides.csv`` indexed by ``flow_id``: ``amount_nature``, ``horizon_years`` and
        ``horizon_source`` (empty to keep the rules' value), ``source_url``, ``quote`` and ``reason``.
    """
    return pd.read_csv(OVERRIDES, dtype={"amount_nature": str, "horizon_source": str}).set_index("flow_id")


def table(fc: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return every company flow with its nature, bound, proof, periodicity and horizon.

    Parameters
    ----------
    fc : pandas.DataFrame, optional
        The flows; ``data/flows_companies.csv`` when omitted.

    Returns
    -------
    pandas.DataFrame
        One row per flow, in the order of ``flows_companies.csv``: ``flow_id``, ``source``, ``target``, ``kind``,
        ``status``, ``current``, ``amount_text_en``, ``amount_text_fr``, ``amount_nature``, ``nature_rule``
        (``r1`` to ``r6``, or ``override``), ``bound``, ``proof``, ``periodicity``, ``horizon_years``,
        ``horizon_source``, ``horizon_legacy``, ``stock_mid``, ``yearly_mid``.

    Raises
    ------
    ValueError
        When an override names a flow that does not exist or a value outside the accepted ones.
    """
    if fc is None:
        fc = pd.read_csv(DATA / "flows_companies.csv")
    rows = [classify(r) for r in fc.to_dict("records")]
    out = pd.concat([fc[["flow_id", "source", "target", "kind", "status", "current", "amount_text_en",
                         "amount_text_fr"]].reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out = out.set_index("flow_id")
    ov = load_overrides()
    unknown = set(ov.index) - set(out.index)
    if unknown:
        raise ValueError(f"overrides of unknown flows: {sorted(unknown)}")
    for fid, o in ov.iterrows():
        if isinstance(o.amount_nature, str) and o.amount_nature:
            if o.amount_nature not in NATURES:
                raise ValueError(f"{fid}: unknown nature {o.amount_nature!r}")
            out.loc[fid, "amount_nature"] = o.amount_nature
            out.loc[fid, "nature_rule"] = "override"
        if isinstance(o.horizon_source, str) and o.horizon_source:
            if o.horizon_source not in ("published", "end_date", "default", "none"):
                raise ValueError(f"{fid}: unknown horizon source {o.horizon_source!r}")
            none = o.horizon_source == "none"
            out.loc[fid, "horizon_years"] = math.nan if none else float(o.horizon_years)
            out.loc[fid, "horizon_source"] = "" if none else o.horizon_source
            out.loc[fid, "horizon_legacy"] = False
    # a paid amount carries no horizon unless a source publishes it
    paid_default = (out.amount_nature == "paid") & out.horizon_source.isin(["default", "end_date"])
    out.loc[paid_default, ["horizon_years", "horizon_source"]] = [math.nan, ""]
    num = fc.set_index("flow_id")[["bound", "proof", "stock_mid", "yearly_mid"]]
    out = out.join(num)
    cols = ["source", "target", "kind", "status", "current", "amount_text_en", "amount_text_fr", "amount_nature",
            "nature_rule", "bound", "proof", "periodicity", "horizon_years", "horizon_source", "horizon_legacy",
            "stock_mid", "yearly_mid"]
    return out[cols].reset_index()


def cascade_years(nat: pd.DataFrame) -> pd.Series:
    """Return the published duration that csai.cascade and csai.measures read for each flow.

    Parameters
    ----------
    nat : pandas.DataFrame
        The table of :func:`table`.

    Returns
    -------
    pandas.Series
        Years indexed by ``flow_id``, NaN when no duration is read (the caller then applies its own default).
    """
    keep = nat.horizon_legacy.astype(bool)
    return nat.set_index("flow_id").horizon_years.where(keep.to_numpy())


def summary(nat: pd.DataFrame, value: pd.Series) -> dict:
    """Sum the current flows by nature, bound, proof and periodicity, in billions of US dollars.

    Parameters
    ----------
    nat : pandas.DataFrame
        The table of :func:`table`, restricted to the flows to sum (usually the current ones).
    value : pandas.Series
        The value of each of these flows, billions of US dollars, aligned on ``nat``'s index (mid reading, a yearly
        amount counted one year).

    Returns
    -------
    dict
        ``by_nature_bn`` and ``by_nature_n`` (paid, committed, announced, disclosed amounts only for the sums);
        ``ceiling_bn`` (amounts whose bound is a ceiling or that carry an « up to » part), ``estimated_bn``,
        ``yearly_bn`` (the yearly part, one year), ``total_bn``; ``by_nature_and_kind_bn``; ``crosstab_bn``, nature by
        reading (ceiling, estimated, yearly), every amount in billions of US dollars.
    """
    v = value.fillna(0.0)
    ceiling = nat.bound.isin(["ceiling", "with_high", "mixed"]) & nat.amount_text_en.str.contains("up to", na=False)
    ceiling |= nat.bound.eq("ceiling")
    est = nat.proof.eq("estimated")
    yearly = nat.yearly_mid.fillna(0.0)
    out = {
        "total_bn": float(v.sum()),
        "by_nature_bn": {k: float(v[nat.amount_nature == k].sum()) for k in NATURES},
        "by_nature_n": {k: int((nat.amount_nature == k).sum()) for k in NATURES},
        "by_nature_and_kind_bn": {kind: {k: float(v[(nat.amount_nature == k) & (nat.kind == kind)].sum())
                                         for k in NATURES} for kind in ("purchase", "investment")},
        "ceiling_bn": float(v[ceiling].sum()),
        "estimated_bn": float(v[est].sum()),
        "yearly_bn": float(yearly.sum()),
        "undisclosed_n": int(nat.proof.eq("undisclosed").sum()),
        "crosstab_bn": {k: {"ceiling": float(v[ceiling & (nat.amount_nature == k)].sum()),
                            "estimated": float(v[est & (nat.amount_nature == k)].sum()),
                            "yearly": float(yearly[nat.amount_nature == k].sum())} for k in NATURES},
    }
    return out


# The three ways a figure draws a part of an amount (csai.svg.nature_style): solid for what is paid, pale for what is
# promised and firm, hollow for what is not firm (an announcement, or the part of a promise above its firm floor, such
# as a ceiling « up to »).
PARTS = ("paid", "committed", "open")


def firmness(flows: pd.DataFrame, H: float = 1.0) -> pd.DataFrame:
    """Split the mid value of each flow into its paid, committed and open parts.

    The open part is the whole amount of an announcement, plus the part of a promise above its low reading when the
    bound is a ceiling (« up to ») or mixes one in: the study's low reading keeps only firm money. The rest is paid or
    committed, according to ``amount_nature``.

    Parameters
    ----------
    flows : pandas.DataFrame
        Flows with ``flow_id``, the low and mid stock and yearly columns, ``bound`` and ``proof`` (rows of
        ``flows_companies.csv``); ``amount_nature`` is joined from :func:`table` when absent.
    H : float, default 1.0
        Number of years a yearly amount counts for, as in ``csai.measures.value``.

    Returns
    -------
    pandas.DataFrame
        Aligned on ``flows``: ``paid``, ``committed``, ``open`` (billions of US dollars, summing to the mid value, 0
        for an undisclosed amount), ``estimated`` (the mid value when the amount is an estimate, else 0) and
        ``yearly`` (the yearly part counted ``H`` years).
    """
    if "amount_nature" not in flows:
        nat = table().set_index("flow_id").amount_nature
        flows = flows.assign(amount_nature=flows.flow_id.map(nat).to_numpy())
    mid = (flows.stock_mid + H * flows.yearly_mid).fillna(0.0)
    low = (flows.stock_low + H * flows.yearly_low).fillna(0.0)
    capped = flows.bound.isin(["ceiling", "mixed"])
    announced = flows.amount_nature.eq("announced")
    open_ = mid.where(announced, (mid - low).clip(lower=0.0).where(capped, 0.0))
    firm = mid - open_
    out = pd.DataFrame({
        "paid": firm.where(flows.amount_nature.eq("paid"), 0.0),
        "committed": firm.where(flows.amount_nature.eq("committed"), 0.0),
        "open": open_,
        "estimated": mid.where(flows.proof.eq("estimated"), 0.0),
        "yearly": (H * flows.yearly_mid).fillna(0.0),
    }, index=flows.index)
    return out


def main() -> pd.DataFrame:
    """Write ``results/tables/flows_nature.csv`` and print the counts by nature.

    Returns
    -------
    pandas.DataFrame
        The table written.
    """
    nat = table()
    TAB.mkdir(parents=True, exist_ok=True)
    nat.to_csv(TAB / "flows_nature.csv", index=False)
    print(nat.groupby(["amount_nature", "nature_rule"]).size().to_string())
    return nat


if __name__ == "__main__":
    main()
