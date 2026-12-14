"""Tests of csai.nature: the nature, periodicity and horizon of the amounts, on witness rows.

Run ``make test`` (or ``PYTHONPATH=src python -m pytest tests``).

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

import numpy as np
import pandas as pd
import pytest

from csai import nature
from csai.nature import LEGACY_YEARS


@pytest.fixture(scope="module")
def nat() -> pd.DataFrame:
    """The table of csai.nature, indexed by flow id."""
    return nature.table().set_index("flow_id")


def row(**kw) -> dict:
    """Return a synthetic flow: a current, disclosed, active purchase of 10 billion, overridden by ``kw``."""
    base = dict(flow_id="T", kind="purchase", status="active", amount_text_en="10", calculation_en="",
                stock_mid=10.0, yearly_mid=0.0, disclosed=True, date="2026-01", year=2026)
    base.update(kw)
    return base


# ---------------------------------------------------------------- the rules, on synthetic rows
@pytest.mark.parametrize("kw, expected", [
    (dict(status="talks", calculation_en="talks for about 20"), ("announced", "r1")),
    (dict(calculation_en="letter of intent for wafers"), ("announced", "r1")),
    (dict(calculation_en="a scale target, not an order"), ("announced", "r1")),
    # « talks » in the note of a running flow speaks of something else: the flow stays a promise
    (dict(calculation_en="a deal; talks on a second phase"), ("committed", "r6")),
    (dict(status="past"), ("paid", "r2")),
    (dict(kind="investment", calculation_en="round closed in March"), ("paid", "r3")),
    (dict(kind="investment", amount_text_en="up to 5"), ("committed", "r3")),
    (dict(kind="investment", calculation_en="will invest 1.5"), ("committed", "r3")),
    (dict(status="announced", calculation_en="signs a lease"), ("committed", "r4")),
    (dict(status="announced", calculation_en="a partnership, no amount"), ("announced", "r4")),
    (dict(stock_mid=0.0, yearly_mid=3.0, calculation_en="19% of the seller's revenue"), ("paid", "r5")),
    (dict(stock_mid=0.0, yearly_mid=0.5, calculation_en="245 MW leased for 15 years"), ("committed", "r5")),
    # a contract manufacturer is no contract
    (dict(stock_mid=0.0, yearly_mid=0.5, calculation_en="contract-manufacturer invoices"), ("paid", "r5")),
    (dict(calculation_en="about 10,000 H200 delivered (FT)"), ("paid", "r6")),
    (dict(calculation_en="commits to deploy 1 GW; part may be bought through clouds"), ("committed", "r6")),
])
def test_rules(kw, expected):
    """Each rule gives the expected nature on a row written for it."""
    assert nature.nature(row(**kw)) == expected


def test_periodicity():
    """The periodicity is read from the stock and yearly parts, empty for an undisclosed amount."""
    assert nature.periodicity(row()) == "one_off"
    assert nature.periodicity(row(stock_mid=0.0, yearly_mid=2.0)) == "yearly"
    assert nature.periodicity(row(yearly_mid=2.0)) == "both"
    assert nature.periodicity(row(disclosed=False, stock_mid=math.nan, yearly_mid=math.nan)) == ""


@pytest.mark.parametrize("note, years, legacy", [
    ("4.5 GW over 5 years", 5.0, True),
    ("≈ 15-year lease", 15.0, True),
    ("for about 3 years", 3.0, True),
    ("five-year agreement", 5.0, False),
    ("$510 M over five and a half years", 5.5, False),
    ("$920M/month × 33 months", 2.75, False),
    ("no duration", math.nan, False),
])
def test_published_years(note, years, legacy):
    """A published duration is read in every wording; the flag says whether csai.cascade reads it."""
    y, lg = nature.published_years(note)
    assert (math.isnan(y) and math.isnan(years)) or y == years
    assert lg == legacy


def test_end_date():
    """An end date gives the years from the start of the flow, or from the start the note states."""
    assert nature.end_date_years("April 2026 to July 2033", {"date": "", "year": 2026}) == 7.3
    assert nature.end_date_years("GPU capacity through 2031", {"date": "2025-09-01", "year": 2025}) == 6.3
    assert math.isnan(nature.end_date_years("no date", {"date": "2025", "year": 2025}))


def test_horizon_default():
    """A promised one-off purchase without a duration takes the convention of five years; a paid one, none."""
    assert nature.classify(row(calculation_en="a deal"))["horizon_source"] == "default"
    assert nature.classify(row(calculation_en="a deal"))["horizon_years"] == nature.DEFAULT_YEARS
    paid = nature.classify(row(status="past"))
    assert paid["horizon_source"] == "" and math.isnan(paid["horizon_years"])


# ---------------------------------------------------------------- witness rows of the dataset, read by hand
@pytest.mark.parametrize("fid, kind, horizon, source", [
    ("C183", "committed", 5.0, "published"),    # OpenAI -> Oracle, « over 300 », 4.5 GW over 5 years
    ("C206", "committed", 7.3, "end_date"),     # Anthropic -> Google, April 2026 to July 2033 (S-1)
    ("C204", "committed", 10.0, "end_date"),    # Anthropic -> Amazon, May 2026 to April 2036, non-cancelable
    ("C178", "committed", 5.0, "default"),      # OpenAI -> Broadcom, 10 GW, no published duration
    ("C181", "committed", 5.0, "default"),      # override: the 2030 end date belongs to the revenue share
    ("C144", "announced", 5.0, "default"),      # Google -> Nvidia, « a scale target, not an order »
    ("C212", "announced", 5.0, "default"),      # override: Anthropic's program ceiling, Fluidstack's share unknown
    ("C222", "announced", 5.0, "default"),      # override: talks reported, no signing
    ("A01", "paid", math.nan, ""),              # SoftBank -> OpenAI, cumulative investment, last tranche paid
    ("C122", "paid", math.nan, ""),             # Amazon -> OpenAI, 50 paid in during 2026 (10-Q)
    ("C153", "committed", math.nan, ""),        # Google -> Anthropic, « up to 40 », 30 contingent
    ("C084", "paid", math.nan, ""),             # Microsoft -> Nvidia, ≈ 41/yr measured on Nvidia's revenue
    ("C213", "paid", math.nan, ""),             # override: xAI's chips installed in 2024 and 2025
    ("A48", "committed", 20.0, "published"),    # OpenAI -> SB Energy, 20-year lease
    ("C224", "announced", math.nan, ""),        # Musk's bid for OpenAI, « a bid, not a stake »
    ("C210", "announced", 2.0, "published"),    # Anthropic -> Meta, very preliminary talks, ≈ 10 over 2 years
])
def test_witness_rows(nat, fid, kind, horizon, source):
    """Rows checked by hand against their amount text and their source keep their nature and horizon."""
    r = nat.loc[fid]
    assert r.amount_nature == kind
    assert (math.isnan(horizon) and pd.isna(r.horizon_years)) or r.horizon_years == horizon
    assert (r.horizon_source if isinstance(r.horizon_source, str) else "") == source


def test_every_flow_classified(nat):
    """Every flow gets one of the three natures; a periodicity exists for every disclosed amount."""
    assert set(nat.amount_nature) <= set(nature.NATURES)
    fc = pd.read_csv(nature.DATA / "flows_companies.csv").set_index("flow_id")
    per = nat.periodicity.fillna("")
    assert (per[fc.disclosed] != "").all() and (per[~fc.disclosed] == "").all()


def test_cascade_years_unchanged(nat):
    """The durations csai.cascade and csai.measures read are exactly those the historical wording gives."""
    fc = pd.read_csv(nature.DATA / "flows_companies.csv")
    m = fc.calculation_en.fillna("").map(LEGACY_YEARS.search)
    old = m.map(lambda x: float(x.group(1) or x.group(2)) if x else np.nan)
    new = nature.cascade_years(nature.table(fc)).reindex(fc.flow_id).to_numpy()
    assert np.array_equal(old.to_numpy(), new, equal_nan=True)


def test_firmness_sums_to_mid():
    """The paid, committed and open parts of each current flow sum to its mid value."""
    fc = pd.read_csv(nature.DATA / "flows_companies.csv")
    fc = fc[fc.current]
    f = nature.firmness(fc, 1.0)
    mid = (fc.stock_mid + fc.yearly_mid).fillna(0.0)
    assert np.allclose(f[["paid", "committed", "open"]].sum(axis=1), mid)
    assert (f[["paid", "committed", "open"]] >= 0).all().all()
