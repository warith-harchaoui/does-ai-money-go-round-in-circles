"""Parse the amount strings of the dataset into numbers with bounds and a proof status.

The dataset writes amounts the way a careful journalist would: ``13`` (published),
``≈ 41/yr`` (our estimate, yearly), ``up to 40`` (a ceiling), ``8 + up to 25``
(a firm part and a contingent part), ``≈ 5–10`` (a range), ``at least 110``
(a floor), ``≈ 14 (up to ≈ 36)`` (a headline with a separate high reading), ``n.d.``
(documented flow, amount not disclosed). Each string becomes:

- ``stock_low, stock_mid, stock_high``: one-off amounts, billions of US dollars;
- ``yearly_low, yearly_mid, yearly_high``: yearly amounts, billions of US dollars per year;
- ``proof``: ``reported`` when every number in the string is published as is,
  ``estimated`` when at least one carries « ≈ », ``undisclosed`` for « n.d. »;
- ``bound``: ``exact``, ``ceiling`` (« up to »), ``floor`` (« at least », « over »),
  ``range``, ``partial`` (a disclosed part plus an undisclosed part) or ``with_high``
  (« X (up to Y) »: X gives the low and mid values and the proof, Y only the high value).

Low and high bounds follow one rule, stated once: the low bound keeps only what is
firm (a ceiling contributes 0, a floor contributes its floor, a range its bottom);
the high bound takes every ceiling at face value (a floor contributes its floor,
since nothing documents more). The mid value is the headline the source prints:
the ceiling for a ceiling, the middle for a range.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, asdict

NAN = math.nan
_NUM = r"(\d+(?:[.,]\d+)?)"


@dataclass
class Amount:
    stock_low: float = 0.0
    stock_mid: float = 0.0
    stock_high: float = 0.0
    yearly_low: float = 0.0
    yearly_mid: float = 0.0
    yearly_high: float = 0.0
    disclosed: bool = True
    proof: str = "reported"
    bound: str = "exact"
    partial: bool = False

    def as_dict(self) -> dict:
        return asdict(self)

    def total(self, which: str = "mid", horizon: float = 1.0) -> float:
        """Stock plus ``horizon`` years of the yearly part (the dataset's convention: horizon = 1)."""
        if not self.disclosed:
            return NAN
        return getattr(self, f"stock_{which}") + horizon * getattr(self, f"yearly_{which}")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _part(p: str) -> tuple[dict, str, str, bool]:
    """One additive part -> (values, proof, bound, undisclosed)."""
    p = p.strip().replace("†", "").replace("‡", "").strip()
    if re.fullmatch(r"(n\.\s?[dp]\.?|share of \d+(?:[.,]\d+)?|part de \d+(?:[.,]\d+)?)", p, flags=re.I):
        return {}, "undisclosed", "partial", True
    m = re.fullmatch(r"(.+?)\s*\((?:up to|jusqu'à|jusqu’à)\s*(?:≈\s*)?" + _NUM + r"(\s*/\s?(?:yr|an))?\)", p, flags=re.I)
    if m:  # a headline plus a separate high reading
        vals, proof, _, nd = _part(m.group(1))
        key = "yearly" if m.group(3) else "stock"
        vals[f"{key}_high"] = _num(m.group(2))
        assert vals[f"{key}_high"] >= vals[f"{key}_mid"], p
        return vals, proof, "with_high", nd
    yearly = bool(re.search(r"/\s?(yr|an)\b", p))
    p = re.sub(r"/\s?(yr|an)\b", "", p).strip()
    est = "≈" in p or "~" in p
    p = p.replace("≈", "").replace("~", "").strip()
    bound = "exact"
    m = re.fullmatch(r"(?:up to|jusqu'à|jusqu’à)\s*(?:≈\s*)?" + _NUM, p, flags=re.I)
    if m:
        hi = _num(m.group(1))
        lo, mid, bound = 0.0, hi, "ceiling"
    else:
        m = re.fullmatch(r"(?:at least|over|more than|au moins|plus de)\s*(?:≈\s*)?" + _NUM, p, flags=re.I)
        if m:
            lo = mid = hi = _num(m.group(1))
            bound = "floor"
        else:
            m = re.fullmatch(_NUM + r"\s*[–\-]\s*" + _NUM, p)
            if m:
                lo, hi = _num(m.group(1)), _num(m.group(2))
                mid, bound = (lo + hi) / 2, "range"
            else:
                m = re.fullmatch(_NUM, p)
                if not m:
                    raise ValueError(f"unparsed amount part: {p!r}")
                lo = mid = hi = _num(m.group(1))
    key = "yearly" if yearly else "stock"
    vals = {f"{key}_low": lo, f"{key}_mid": mid, f"{key}_high": hi}
    return vals, ("estimated" if est else "reported"), bound, False


def parse(text: str) -> Amount:
    """Parse one amount string of the dataset (English or French spelling)."""
    t = (text or "").strip()
    if not t or re.fullmatch(r"n\.\s?[dp]\.?", t, flags=re.I):
        return Amount(stock_low=NAN, stock_mid=NAN, stock_high=NAN, yearly_low=NAN, yearly_mid=NAN,
                      yearly_high=NAN, disclosed=False, proof="undisclosed", bound="none")
    a = Amount()
    proofs, bounds = [], []
    # split on " + " (never inside "8 + up to 25"-style tokens: the parts are themselves parsable)
    for part in re.split(r"\s\+\s", t):
        vals, proof, bound, nd = _part(part)
        if nd:
            a.partial = True
            continue
        for k, v in vals.items():
            setattr(a, k, getattr(a, k) + v)
        proofs.append(proof)
        bounds.append(bound)
    if not proofs:  # only undisclosed parts
        return parse("n.d.")
    a.proof = "estimated" if "estimated" in proofs else "reported"
    if a.partial:
        a.bound = "partial"
    elif len(set(bounds)) == 1:
        a.bound = bounds[0]
    else:
        a.bound = "mixed"
    return a
