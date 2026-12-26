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

Notes
-----
French spellings are parsed too (``jusqu'à``, ``au moins``, ``plus de``, ``/an``, ``part de``). The
footnote marks ``†`` and ``‡`` are ignored. Parts joined by `` + `` are parsed one by one and summed.

See Also
--------
csai.measures : reads the numeric columns this module produces.
csai.debt : parses the amounts of the debt instruments with :func:`parse`.

Examples
--------
>>> a = parse("8 + up to 25")
>>> a.stock_low, a.stock_mid, a.stock_high, a.bound
(8.0, 33.0, 33.0, 'mixed')
>>> a = parse("≈ 5–10")
>>> a.stock_low, a.stock_mid, a.stock_high, a.proof
(5.0, 7.5, 10.0, 'estimated')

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
from dataclasses import asdict, dataclass

# Value of every field of an undisclosed amount: NaN, never 0, so that a sum over flows shows the gap until the caller
# decides to count it as 0.
NAN = math.nan
# One number as the dataset writes it, in billions of US dollars: digits with an optional decimal part written with a
# point (English) or a comma (French). The group captures the number for _num().
_NUM = r"(\d+(?:[.,]\d+)?)"


@dataclass
class Amount:
    """One parsed amount: one-off and yearly values at three readings, with its proof status and bound.

    Attributes
    ----------
    stock_low, stock_mid, stock_high : float
        One-off amount, billions of US dollars: firm part, headline, face value of every ceiling.
        NaN when the amount is undisclosed.
    yearly_low, yearly_mid, yearly_high : float
        Yearly amount, billions of US dollars per year, at the same three readings. NaN when the
        amount is undisclosed.
    disclosed : bool
        False for « n.d. » (and for a string made of undisclosed parts only).
    proof : str
        ``reported``, ``estimated`` or ``undisclosed``.
    bound : str
        ``exact``, ``ceiling``, ``floor``, ``range``, ``with_high``, ``partial`` (a disclosed part plus an
        undisclosed part), ``mixed`` (disclosed parts of different bounds) or ``none`` (undisclosed).
    partial : bool
        True when at least one additive part is undisclosed.
    """

    # Defaults describe a disclosed, reported, exact amount of zero: parse() starts from them and adds the values of
    # each part, so a missing stock or yearly part stays at 0.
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
        """Return the fields as a plain dictionary.

        Returns
        -------
        dict
            Field name to value, in declaration order.
        """
        return asdict(self)

    def total(self, which: str = "mid", horizon: float = 1.0) -> float:
        """Return the stock plus ``horizon`` years of the yearly part.

        Parameters
        ----------
        which : {"low", "mid", "high"}, default "mid"
            The reading to total.
        horizon : float, default 1.0
            Number of years the yearly part counts for (the dataset's convention: horizon = 1).

        Returns
        -------
        float
            Billions of US dollars; NaN when the amount is undisclosed.
        """
        # An undisclosed amount has no total at any reading; the caller decides whether to count it as 0.
        if not self.disclosed:
            return NAN
        # One-off part plus the yearly part counted for `horizon` years, all in billions of US dollars.
        return getattr(self, f"stock_{which}") + horizon * getattr(self, f"yearly_{which}")


def _num(s: str) -> float:
    """Convert one number written with a decimal point or a decimal comma.

    Parameters
    ----------
    s : str
        Digits with an optional ``.`` or ``,`` decimal separator, as matched by ``_NUM``.

    Returns
    -------
    float
        The number.
    """
    # A French decimal comma becomes a point; the dataset never writes thousands separators, so the comma is always
    # decimal.
    return float(s.replace(",", "."))


def _part(p: str) -> tuple[dict, str, str, bool]:
    """Parse one additive part of an amount string.

    Parameters
    ----------
    p : str
        One part of the string, as split on `` + `` by :func:`parse`.

    Returns
    -------
    values : dict
        ``{key}_low``, ``{key}_mid`` and ``{key}_high`` with ``key`` either ``stock`` or ``yearly``
        (billions of US dollars); empty for an undisclosed part.
    proof : str
        ``reported``, ``estimated`` or ``undisclosed``.
    bound : str
        ``exact``, ``ceiling``, ``floor``, ``range``, ``with_high`` or ``partial``.
    undisclosed : bool
        True when the part is « n.d. », « n.p. » or « share of X ».

    Raises
    ------
    ValueError
        When the part matches none of the accepted forms, or when the high reading of
        « X (up to Y) » is below its headline X.

    Notes
    -----
    « X (up to Y) » is parsed by recursion on X, then Y replaces the high value only. In
    « ≈ X (up to Y) » the « ≈ » belongs to X, so it sets the proof of the whole part.
    """
    # Footnote marks point to remarks in the dataset; they carry no number.
    p = p.strip().replace("†", "").replace("‡", "").strip()
    # Undisclosed part: « n.d. » (not disclosed), « n.p. » (its French spelling) or « share of X » / « part de X »
    # (a share of a total whose dollar value is not given). The part adds no value and makes the whole amount partial.
    if re.fullmatch(r"(n\.\s?[dp]\.?|share of \d+(?:[.,]\d+)?|part de \d+(?:[.,]\d+)?)", p, flags=re.IGNORECASE):
        return {}, "undisclosed", "partial", True
    # Form « X (up to Y) »: a headline X plus a separate high reading Y; a « /yr » or « /an » inside the parentheses
    # makes Y yearly.
    m = re.fullmatch(r"(.+?)\s*\((?:up to|jusqu'à|jusqu’à)\s*(?:≈\s*)?" + _NUM + r"(\s*/\s?(?:yr|an))?\)", p, flags=re.IGNORECASE)
    if m:  # a headline plus a separate high reading
        # Parse the headline X by recursion: it gives the low and mid readings and the proof status of the whole part.
        vals, proof, _, nd = _part(m.group(1))
        key = "yearly" if m.group(3) else "stock"
        vals[f"{key}_high"] = _num(m.group(2))
        # The high reading must not fall below the headline: such a string is a typo in the dataset.
        if vals[f"{key}_high"] < vals[f"{key}_mid"]:
            raise ValueError(f"high bound below headline in {p!r}")
        return vals, proof, "with_high", nd
    # A trailing « /yr » (English) or « /an » (French) marks a yearly amount, in billions of US dollars per year; strip
    # it before matching the number.
    yearly = bool(re.search(r"/\s?(yr|an)\b", p))
    p = re.sub(r"/\s?(yr|an)\b", "", p).strip()
    # « ≈ » or « ~ » marks an estimate (an analyst's or our own calculation from published quantities); without it the
    # number is reported as published.
    est = "≈" in p or "~" in p
    p = p.replace("≈", "").replace("~", "").strip()
    # Try the forms from the most specific to the plainest: ceiling, floor, range, then a bare number (exact).
    bound = "exact"
    m = re.fullmatch(r"(?:up to|jusqu'à|jusqu’à)\s*(?:≈\s*)?" + _NUM, p, flags=re.IGNORECASE)
    if m:
        hi = _num(m.group(1))
        # Ceiling « up to X »: nothing is firm (low = 0), the headline and the face value are both X.
        lo, mid, bound = 0.0, hi, "ceiling"
    else:
        m = re.fullmatch(r"(?:at least|over|more than|au moins|plus de)\s*(?:≈\s*)?" + _NUM, p, flags=re.IGNORECASE)
        if m:
            # Floor « at least X »: X is firm and nothing documents more, so the three readings are X.
            lo = mid = hi = _num(m.group(1))
            bound = "floor"
        else:
            m = re.fullmatch(_NUM + r"\s*[–\-]\s*" + _NUM, p)
            if m:
                lo, hi = _num(m.group(1)), _num(m.group(2))
                # Range « X–Y »: low X, high Y, headline at the middle.
                mid, bound = (lo + hi) / 2, "range"
            else:
                m = re.fullmatch(_NUM, p)
                if not m:
                    raise ValueError(f"unparsed amount part: {p!r}")
                # Bare number: exact, the three readings coincide.
                lo = mid = hi = _num(m.group(1))
    key = "yearly" if yearly else "stock"
    vals = {f"{key}_low": lo, f"{key}_mid": mid, f"{key}_high": hi}
    return vals, ("estimated" if est else "reported"), bound, False


def parse(text: str) -> Amount:
    """Parse one amount string of the dataset (English or French spelling).

    Parameters
    ----------
    text : str or None
        The amount as the dataset writes it, for example ``"8 + up to 25"`` or ``"≈ 41/yr"``.

    Returns
    -------
    Amount
        The parsed amount. An empty string, None or « n.d. » gives an undisclosed amount (NaN values,
        ``proof="undisclosed"``, ``bound="none"``), and so does a string made of undisclosed parts only.

    Raises
    ------
    ValueError
        When a part of the string matches none of the accepted forms.

    Notes
    -----
    The values of the parts are summed field by field. The proof is ``estimated`` when any part is
    estimated. The bound is ``partial`` when any part is undisclosed, the common bound when all parts
    share it, ``mixed`` otherwise.
    """
    # An empty cell (None or blank) and a whole-string « n.d. » or « n.p. » give the undisclosed amount: NaN everywhere.
    t = (text or "").strip()
    if not t or re.fullmatch(r"n\.\s?[dp]\.?", t, flags=re.IGNORECASE):
        return Amount(stock_low=NAN, stock_mid=NAN, stock_high=NAN, yearly_low=NAN, yearly_mid=NAN,
                      yearly_high=NAN, disclosed=False, proof="undisclosed", bound="none")
    # Accumulate the parts into a zero amount; proofs and bounds collect the status of each disclosed part.
    a = Amount()
    proofs, bounds = [], []
    # split on " + " (never inside "8 + up to 25"-style tokens: the parts are themselves parsable)
    for part in re.split(r"\s\+\s", t):
        vals, proof, bound, nd = _part(part)
        # An undisclosed part adds nothing but marks the amount as partial.
        if nd:
            a.partial = True
            continue
        # Sum field by field: a part fills only the stock or only the yearly fields.
        for k, v in vals.items():
            setattr(a, k, getattr(a, k) + v)
        proofs.append(proof)
        bounds.append(bound)
    if not proofs:  # only undisclosed parts
        return parse("n.d.")
    # One estimated part makes the whole amount estimated.
    a.proof = "estimated" if "estimated" in proofs else "reported"
    # Bound of the whole: partial wins, then a bound shared by every part, else mixed.
    if a.partial:
        a.bound = "partial"
    elif len(set(bounds)) == 1:
        a.bound = bounds[0]
    else:
        a.bound = "mixed"
    return a
