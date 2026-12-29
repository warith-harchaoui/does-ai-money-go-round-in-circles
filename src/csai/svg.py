"""A small hand-written SVG toolkit for the figures, in the visual family of the author's flow figures (LaTeX fonts by role, print palette).

Fonts by role (Latin Modern, the report's own LaTeX fonts since 2026-11-26, embedded by rsvg-convert in the PDF;
the OpenType files of TeX Live copied into ~/Library/Fonts so that fontconfig finds them):
- serif: legends' sentences and notes (Latin Modern Roman);
- sans: names, labels, axis words, legend entries (Latin Modern Sans);
- mono: amounts and numbers (Latin Modern Mono, its bold from Latin Modern Mono Light).

Colours: the eleven print colours of deraison.ai/colors and their light versions, nothing else. Every label is
written in INK; colour stays on shapes; a light fill carries text, the pure hue goes to its outline.
Text widths are measured with the real font files (Pillow), never guessed.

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
import os
import shlex
from functools import cache, lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

import os_helper as osh
from PIL import ImageFont

from . import marks as M

ROOT = Path(__file__).resolve().parents[2]       # the repository: src/csai/svg.py, two folders up
FLAG_DIR = ROOT / "data" / "flags"


@lru_cache(maxsize=1)
def _logos():
    """Load the logo module ``tools/logos.py`` from its file, once.

    The module sanitizes, crops and embeds the logos. It is a tool of the repository (BSD 3-Clause) rather than a
    module of the package, so it is loaded from its path.

    Returns
    -------
    types.ModuleType
        The loaded module.
    """
    import importlib.util
    # import by path: tools is not a package, and the module is registered under the name csai_logos
    spec = importlib.util.spec_from_file_location("csai_logos", ROOT / "tools" / "logos.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def has_logo(nid: str) -> bool:
    """Tell whether an actor has a logo file.

    Parameters
    ----------
    nid : str
        Identifier of the actor, as in ``data/nodes.csv`` (such as ``"openai"``). For ``"musk"``, every logo of the
        Musk group has to exist.

    Returns
    -------
    bool
        True when the actor has an SVG logo (or, as a last resort, a PNG one) and is not on the list of actors
        drawn without a logo.
    """
    return _logos().existe(nid)


# ---------------------------------------------------------------------------------------------------------------
# Logos and flags at equal visual weight (csai.marks): each logo is measured on its ink (ink box and density on the
# white page), then every logo that must look equal shares one ``size``: its ink box has width size x aspect^0.5 x g
# and height size x aspect^-0.5 x g, g bounded to [0.85, 1.15]. The slot is a hard bound; the ink, not the file's
# margins, is aligned to the slot (``anchor``). Flags keep their official proportions at one height, a hairline when
# their edge fades.
# ---------------------------------------------------------------------------------------------------------------
CAP = 0.694             # cap height of Latin Modern Sans, in em
EMBLEM = 2.3            # beside text, a square emblem is 2.3 cap heights tall (the size shared by a column of logos)
FLOOR = 0.7             # ... and a long wordmark never lower than 0.7 cap height (higher, its capitals outweigh all)


FILL = 0.65             # in a column of logos facing bars, a logo of median aspect and weight fills 65 % of the slot
# with g = 1, a logo of aspect a is a^-0.5 tall at size 1 (see marks.Ink.unit)
MEDIAN_UNIT_H = 4.5 ** -0.5   # ink height at size 1 of a logo of median aspect (4.5:1) and median density


def _glyph_paths(text: str, x0: float, baseline: float) -> tuple[str, float]:
    """Write a text in Latin Modern Sans as SVG paths instead of a ``<text>`` element.

    Coordinates are in font units, 1000 per em. A character with no outline, such as a space, only moves the pen.

    Parameters
    ----------
    text : str
        The text to draw.
    x0 : float
        Horizontal position where the text starts, in font units.
    baseline : float
        Vertical position of the baseline, in font units.

    Returns
    -------
    tuple[str, float]
        A ``<g>`` element filled in INK holding one ``<path>`` per glyph, and the x where the text ends, in font
        units.

    Raises
    ------
    KeyError
        When a character of ``text`` is missing from the font.
    """
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTFont
    font = TTFont(str(FONT_DIR / FONT_FILES[("sans", False)]))
    # cmap maps a character code to a glyph name, the glyph set maps a name to its outline and advance width
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    out, x = [], x0
    for ch in text:
        g = glyphs[cmap[ord(ch)]]
        pen = SVGPathPen(glyphs)        # records the outline as SVG path commands
        g.draw(pen)
        if pen.getCommands():
            # font outlines have y pointing up, SVG has y pointing down: scale(1,-1) flips the glyph on its baseline
            out.append(f'<path transform="translate({x:.1f},{baseline:.1f}) scale(1,-1)" d="{pen.getCommands()}"/>')
        x += g.width                    # advance the pen by the glyph's width, in font units
    return f'<g fill="{INK}">{"".join(out)}</g>', x


@cache
def logo_source(nid: str, named: str | None = None) -> M.Ink:
    """Return an actor's logo, measured on its ink (cached).

    For ``"musk"``, the logo is the Musk group assembled by logos.py. An emblem that does not say its name gets
    it written in front of it (Latin Modern Sans, in ink) when ``named`` is given: the emblem is 1.6 cap heights
    tall, centered on the capitals of the name, 0.3 em after it. The pair is then measured and sized as one logo,
    so it weighs as much as a wordmark of the same column.

    Parameters
    ----------
    nid : str
        Identifier of the actor, as in ``data/nodes.csv``.
    named : str, optional
        Name to write in front of the emblem. Default None draws the logo alone.

    Returns
    -------
    marks.Ink
        The logo document with its ink box, aspect and density.
    """
    vb, ratio, inner = _logos().logo(nid)      # viewBox, width over height, inner markup
    if named:
        # the whole document is laid out in font units (1000 per em), so the name and the emblem share one scale
        e = 1.6 * CAP * 1000                     # the emblem 1.6 cap heights tall, centred on the capitals
        top = CAP * 1000 / 2 + e / 2             # baseline, so that the emblem's top is at 0
        text, tw = _glyph_paths(named, 0, top)
        ex = tw + 0.3 * 1000                     # the emblem starts 0.3 em after the end of the name
        # the outer viewBox spans the name plus the emblem, e x ratio wide; the emblem keeps its own viewBox inside
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ex + e * ratio:.1f} {e:.1f}">'
               f'{text}<svg x="{ex:.1f}" y="0" width="{e * ratio:.1f}" height="{e:.1f}" viewBox="{vb}" '
               f'preserveAspectRatio="xMidYMid meet">{inner}</svg></svg>')
    else:
        # the logo alone, wrapped back into a standalone document so that marks can draw and measure it
        doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return M.measure(doc)


def logo_ratio(nid: str) -> float:
    """Return the aspect (width over height) of the ink box of an actor's logo.

    Parameters
    ----------
    nid : str
        Identifier of the actor, as in ``data/nodes.csv``.

    Returns
    -------
    float
        Width over height of the logo's ink box.
    """
    return logo_source(nid).aspect


def text_size(font_size: float, emblem: float = EMBLEM) -> tuple[float, float]:
    """Return the shared size and the smallest ink height of logos standing beside text.

    Both are counted in cap heights of Latin Modern Sans (CAP = 0.694 em): the shared size is ``emblem`` cap
    heights, and a long wordmark is never lower than FLOOR = 0.7 cap height.

    Parameters
    ----------
    font_size : float
        Size of the text beside the logos, in user units of the figure (pixels of the SVG).
    emblem : float, optional
        The shared size, in cap heights. Default EMBLEM = 2.3: a square emblem stands 2.3 cap heights tall.

    Returns
    -------
    tuple[float, float]
        (size, floor): the shared size and the smallest ink height, in user units.
    """
    cap = CAP * font_size               # height of a capital letter, in user units
    return emblem * cap, FLOOR * cap


def column_size(entries: list[tuple[str, str | None]], h: float, fill: float = FILL,
                *, max_width: float | None = None) -> float:
    """Return the shared size of a column of logos facing bars.

    A logo of median aspect and weight fills ``fill`` of the slot's height unless another logo needs more room.
    With ``max_width``, both slot dimensions constrain the shared size.

    Parameters
    ----------
    entries : list[tuple[str, str or None]]
        One (actor id, name written in front of its emblem or None) pair per logo of the column.
    h : float
        Height of each slot, in user units.
    fill : float, optional
        Share of the slot's height filled by a logo of median aspect and weight. Default FILL = 0.65.
    max_width : float, optional
        Width available to every logo.

    Returns
    -------
    float
        The shared size.
    """
    # cap: the size at which a logo of median aspect is fill x h tall (its height at size 1 is MEDIAN_UNIT_H)
    inks = [logo_source(i, n) for i, n in entries]
    cap = fill * h / MEDIAN_UNIT_H
    if max_width is not None:
        cap = min([cap, *(max_width / ink.unit()[0] for ink in inks)])
    return M.common_size(inks, h, cap)


def logo_markup(nid: str, x: float, y: float, w: float, h: float, alt: str | None, anchor: str = "start",
                size: float | None = None, min_height: float = 0.0,
                named: str | None = None) -> tuple[str, float]:
    """Place an actor's logo in the slot (x, y, w, h) at the shared ``size``.

    The logo carries a ``data-marque`` attribute with the actor's id.

    Parameters
    ----------
    nid : str
        Identifier of the actor, as in ``data/nodes.csv``.
    x : float
        Left edge of the slot, in user units of the figure.
    y : float
        Top edge of the slot, in user units.
    w : float
        Width of the slot, in user units.
    h : float
        Height of the slot, in user units.
    alt : str or None
        Name of the logo for screen readers; None falls back to ``nid``.
    anchor : str, optional
        Aligns the ink to the slot's ``"start"``, ``"middle"`` or ``"end"``. Default ``"start"``.
    size : float, optional
        The size shared by the logos that must look alike. Default None fits the logo alone to the slot.
    min_height : float, optional
        The smallest height of the ink box, in user units. Default 0.0.
    named : str, optional
        Name to write in front of an emblem (see ``logo_source``). Default None.

    Returns
    -------
    tuple[str, float]
        The markup, and the drawn width of the ink in user units.
    """
    return M.place(logo_source(nid, named), (x, y, w, h), size=size, anchor=anchor, min_height=min_height,
                   title=alt or nid, attrs={"data-marque": nid})


def row_size(ids: list[str], box: tuple[float, float, float, float], gap: float = 0.6) -> float:
    """Return the shared size ``logo_row`` would give these logos in ``box``.

    Use it to share one size between several rows.

    Parameters
    ----------
    ids : list[str]
        Identifiers of the actors, from left to right.
    box : tuple[float, float, float, float]
        The band (x, y, width, height), in user units of the figure.
    gap : float, optional
        Space between two inks, in units of the size. Default 0.6.

    Returns
    -------
    float
        The size the row would use on its own.
    """
    return M.row([logo_source(i) for i in ids], box, gap=gap)[0]


def logo_row(ids: list[str], box: tuple[float, float, float, float], titles: list[str], justify: str = "start",
             gap: float = 0.6, size: float | None = None) -> tuple[list[str], float]:
    """Lay out a row of logos at equal weight and even rhythm in the band ``box``.

    ``size`` (at most the row's own) shares one size between several rows: the gaps stay 0.6 x size.

    Parameters
    ----------
    ids : list[str]
        Identifiers of the actors, from left to right.
    box : tuple[float, float, float, float]
        The band (x, y, width, height), in user units of the figure.
    titles : list[str]
        Name of each logo for screen readers, in the order of ``ids``.
    justify : str, optional
        ``"center"`` centers the row in the band; anything else packs it to the left. Default ``"start"``.
    gap : float, optional
        Space between two inks, in units of the size. Default 0.6.
    size : float, optional
        A size to impose, shared with other rows. Default None computes the row's own.

    Returns
    -------
    tuple[list[str], float]
        The markup of each logo, and the x of the last ink's right edge (the band's left edge when ``ids`` is
        empty), in user units.
    """
    inks = [logo_source(i) for i in ids]
    sz, slots = M.row(inks, box, gap=gap, justify=justify, size=size)
    out, end = [], box[0]
    for i, ink, t, sl in zip(ids, inks, titles, slots):
        # each slot is already as wide as its ink at size sz, so the logo fills it from its start
        mk, w = M.place(ink, sl, size=sz, anchor="start", title=t, attrs={"data-marque": i})
        out.append(mk)
        end = sl[0] + w                 # right edge of the latest ink drawn
    return out, end


def flag_markup(cid: str, x: float, y: float, h: float, alt: str) -> tuple[str, float]:
    """Draw a national flag of height ``h`` at (x, y).

    The flag keeps its official proportions and gets a hairline when its edge fades into the page. It carries a
    ``data-marque`` attribute ``flag-<cid>``.

    Parameters
    ----------
    cid : str
        Identifier of the country: the name of its file in ``data/flags/`` without ``.svg`` (such as ``"canada"``).
    x : float
        Left edge of the flag, in user units of the figure.
    y : float
        Top edge of the flag, in user units.
    h : float
        Height of the flag, in user units.
    alt : str
        Name of the flag for screen readers.

    Returns
    -------
    tuple[str, float]
        The markup, and the flag's width in user units.
    """
    vb, ratio, inner = _flag(cid)
    # wrap the sanitized flag back into a standalone document for marks.flag
    doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return M.flag(doc, ratio, x, y, h, alt, attrs={"data-marque": f"flag-{cid}"})


@cache
def _flag(cid: str) -> tuple[str, float, str]:
    """Read and sanitize a flag file (cached).

    Parameters
    ----------
    cid : str
        Identifier of the country: the name of its file in ``data/flags/`` without ``.svg``.

    Returns
    -------
    tuple[str, float, str]
        The viewBox, the width over height, and the inner markup with its ids prefixed by ``flag-<cid>-``.

    Raises
    ------
    FileNotFoundError
        When ``data/flags/<cid>.svg`` does not exist.
    """
    raw = (FLAG_DIR / f"{cid}.svg").read_text(encoding="utf-8")
    # assainit ("sanitizes") strips anything unsafe and prefixes the ids, so two flags in one figure never clash
    return _logos().assainit(raw, f"flag-{cid}-")


def flag_ratio(cid: str) -> float:
    """Return the official width over height of a country's flag.

    Parameters
    ----------
    cid : str
        Identifier of the country: the name of its file in ``data/flags/`` without ``.svg``.

    Returns
    -------
    float
        Width over height of the flag.
    """
    return _flag(cid)[1]

# Latin Modern, the report's fonts: $CSAI_FONT_DIR, else the repository's fonts/ folder, else the user's fonts
FONT_DIR = Path(os.environ.get("CSAI_FONT_DIR") or next(
    (d for d in (ROOT / "fonts", Path.home() / "Library" / "Fonts", Path.home() / ".fonts",
                 Path.home() / ".local" / "share" / "fonts") if osh.file_exists(d / "lmsans10-regular.otf")),
    ROOT / "fonts"))
# OpenType file of each (role, bold) pair; a pair missing here falls back to the regular file of its role
FONT_FILES = {
    ("serif", False): "lmroman10-regular.otf", ("serif", True): "lmroman10-bold.otf",
    ("sans", False): "lmsans10-regular.otf", ("sans", True): "lmsans10-bold.otf",
    ("mono", False): "lmmono10-regular.otf", ("mono", True): "lmmonolt10-bold.otf",
    ("serif_it", False): "lmroman10-italic.otf",
}
# font-family attribute of each role, with system fonts as fallbacks for a viewer without Latin Modern
FAMILY = {
    "serif": "Latin Modern Roman, Georgia, serif",
    "serif_it": "Latin Modern Roman, Georgia, serif",
    "sans": "Latin Modern Sans, Helvetica, sans-serif",
    "mono": "Latin Modern Mono, Courier, monospace",
    "mono_bold": "Latin Modern Mono Light, Courier, monospace",  # LM Mono's only bold
}

# the eleven print colors of deraison.ai/colors (the eleventh is INK, kept for text) and their light versions
RED, ORANGE, YELLOW, GREEN = "#EE454C", "#F88D38", "#F7DE68", "#14B880"
BLUE, TURQUOISE, PURPLE, PINK = "#437DB5", "#4FBFB9", "#BC67AB", "#FF849B"
NEUTRAL, BROWN, INK = "#818690", "#A8704D", "#261F1F"
LIGHT = {RED: "#FCDADB", ORANGE: "#FEE8D7", YELLOW: "#FDF8E1", GREEN: "#B8EAD9", BLUE: "#D9E5F0",
         TURQUOISE: "#DCF2F1", PURPLE: "#F2E1EE", PINK: "#FFE6EB", BROWN: "#EEE2DB", NEUTRAL: "#E6E7E9"}
RULE, RULE_SOFT = "#D4D2D2", "#E6E7E9"           # gray of rules and of the softer grid lines
# NEUTRAL clears only 3.65:1 on white: a text asked in NEUTRAL is printed in this darker gray of the same hue, which
# clears 4.5:1 (WCAG AA) on white and on every light ground of LIGHT; lines and strokes keep NEUTRAL
NEUTRAL_TEXT = "#5E636C"

# one color per layer of the AI chain, and one per kind of money: purchases in blue, stakes in orange; the funds
# (finance layer) in yellow, the hue farthest from the five others under the three colour blindnesses (sprezzature-colors)
LAYER_COLOR = {"hardware": BROWN, "compute": TURQUOISE, "models": PINK, "uses": NEUTRAL, "finance": YELLOW}


@cache
def _font(role: str, bold: bool, size_tenths: int):
    """Open a Latin Modern font file with Pillow (cached).

    A role with no bold file falls back to its regular file.

    Parameters
    ----------
    role : str
        ``"serif"``, ``"sans"``, ``"mono"`` or ``"serif_it"``.
    bold : bool
        True for the bold file.
    size_tenths : int
        Size Pillow opens the font at, in points: the expression ``size_tenths / 10 * 10`` gives back the same
        number. ``width`` passes 100, ten times a usual text size, so that measures keep their precision.

    Returns
    -------
    PIL.ImageFont.FreeTypeFont
        The opened font.

    Raises
    ------
    OSError
        When the font file is missing from FONT_DIR.
    """
    f = FONT_FILES.get((role, bold)) or FONT_FILES[(role, False)]     # no bold file: use the regular one
    return ImageFont.truetype(str(FONT_DIR / f), size_tenths / 10 * 10)  # measured at 10x


def width(text: str, size: float, role: str = "sans", bold: bool = False) -> float:
    """Measure the advance width of ``text`` with the real font file.

    Glyphs the Latin Modern fonts lack are replaced by one of the same width before measuring: ≈ by ~, ≤ by <,
    ≥ by >, and the narrow and regular no-break spaces by a word space.

    Parameters
    ----------
    text : str
        The text to measure.
    size : float
        Font size, in user units of the figure.
    role : str, optional
        ``"serif"``, ``"sans"``, ``"mono"`` or ``"serif_it"``. Default ``"sans"``.
    bold : bool, optional
        True to measure the bold face. Default False.

    Returns
    -------
    float
        Width of the text, in user units.
    """
    f = _font(role, bold, 100)          # opened at 100 points; the result is scaled back to ``size`` below
    # replace glyphs the Latin Modern fonts lack by one of the same width before measuring
    t = text.replace("≈", "~").replace("≤", "<").replace("≥", ">").replace(" ", " ").replace(" ", " ")
    return f.getlength(t) * size / 100


def fmt(x: float, lang: str, nd: int = 0, approx: bool = False) -> str:
    """Format a number the French or the English way.

    French: 1 400,5 (no-break space between thousands, decimal comma). English: 1,400.5.

    Parameters
    ----------
    x : float
        The number.
    lang : str
        ``"fr"`` for French; any other value gives English.
    nd : int, optional
        Number of decimals. Default 0.
    approx : bool, optional
        True puts ``"≈ "`` in front. Default False.

    Returns
    -------
    str
        The formatted number.
    """
    s = f"{x:,.{nd}f}".replace("-", "−")   # English form first, with a true minus sign: −34.8, not -34.8
    if lang == "fr":
        # swap to French: thousands get a no-break space, the decimal point becomes a comma
        s = s.replace(",", " ").replace(".", ",")
    return ("≈ " if approx else "") + s


def money_compact(x_bn: float, lang: str, nd: int | None = None, approx: bool = False,
                  currency: str = "$") -> str:
    """Format an amount in billions using compact, space-free notation adapted to the language.

    French: ``25M$``, ``2,5G$``, ``1,4T$`` (decimal comma, k/M/G/T, currency after).
    English: ``$25M``, ``$2.5B``, ``$1.4T`` (decimal point, K/M/B/T, currency before).
    """
    prefix = "≈\u00a0" if approx else ""
    sign = "−" if x_bn < 0 else ""
    ax = abs(x_bn)
    if ax == 0:
        return f"{prefix}0{currency}" if lang == "fr" else f"{prefix}{currency}0"
    if ax >= 1000.0:
        v, mult = ax / 1000.0, "T"
    elif ax >= 1.0:
        v, mult = ax, ("G" if lang == "fr" else "B")
    elif ax >= 1e-3:
        v, mult = ax * 1000.0, "M"
    else:
        v, mult = ax * 1e6, ("k" if lang == "fr" else "K")
    if nd is None:
        nd = 1 if v < 10 and abs(v - round(v)) > 1e-9 else 0
    # an amount just under a unit that rounds up to 1000 of it is written in the next unit: $1T, not $1000B
    if round(v, nd) >= 1000.0 and mult != "T":
        v, mult = v / 1000.0, {"k": "M", "K": "M", "M": "G" if lang == "fr" else "B"}.get(mult, "T")
        nd = 1 if v < 10 and abs(v - round(v)) > 1e-9 and abs(round(v, 1) - round(v)) > 1e-9 else 0
    num = f"{v:.{nd}f}"
    if lang == "fr":
        num = num.replace(".", ",")
        return f"{prefix}{sign}{num}{mult}{currency}"
    return f"{prefix}{sign}{currency}{num}{mult}"


def pct(x: float, lang: str, nd: int = 0) -> str:
    """Format a share as a percentage: French writes "12 %" with a no-break space, English "12%".

    Parameters
    ----------
    x : float
        The share, between 0 and 1 (0.12 for 12 %).
    lang : str
        ``"fr"`` for French; any other value gives English.
    nd : int, optional
        Number of decimals of the percentage. Default 0.

    Returns
    -------
    str
        The formatted percentage.
    """
    s = fmt(100 * x, lang, nd)          # share 0.12 becomes 12
    # French typography puts a no-break space before %, English none
    return s + (" %" if lang == "fr" else "%")


class Svg:
    """Accumulates SVG elements; every text goes through :meth:`text`, which knows its role."""

    def __init__(self, w: float, h: float, title: str, desc: str, lang: str):
        """Start an empty figure.

        Parameters
        ----------
        w : float
            Width of the figure, in user units (pixels at scale 1).
        h : float
            Height of the figure, in user units.
        title : str
            Title of the figure, written in its ``<title>`` for screen readers.
        desc : str
            Longer description, written in its ``<desc>``.
        lang : str
            Language of the figure, ``"fr"`` or ``"en"``, written in its ``lang`` attribute.
        """
        self.w, self.h, self.lang = w, h, lang
        self.parts: list[str] = []      # the elements, in drawing order: later ones are painted on top
        self.title, self.desc = title, desc

    def add(self, s: str) -> None:
        """Append a piece of raw SVG markup to the figure.

        Parameters
        ----------
        s : str
            The markup.
        """
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1.0, rx=0.0, extra=""):
        """Draw a rectangle; a negative width or height is drawn as 0.

        Parameters
        ----------
        x : float
            Left edge, in user units.
        y : float
            Top edge, in user units (y grows downward in SVG).
        w : float
            Width, in user units.
        h : float
            Height, in user units.
        fill : str, optional
            Fill color, such as ``"#D9E5F0"``. Default ``"none"``.
        stroke : str, optional
            Outline color. Default ``"none"``.
        sw : float, optional
            Outline width, in user units. Default 1.0.
        rx : float, optional
            Radius of the rounded corners, in user units. Default 0.0.
        extra : str, optional
            Raw extra attributes, such as ``'stroke-dasharray="4 3"'``. Default empty.
        """
        # coordinates rounded to 0.01 user unit; a negative size is clamped to 0, which SVG would reject
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 0):.2f}" height="{max(h, 0):.2f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.0, dash: str | None = None, extra=""):
        """Draw a straight line from (x1, y1) to (x2, y2).

        Parameters
        ----------
        x1 : float
            Horizontal position of the start, in user units.
        y1 : float
            Vertical position of the start, in user units.
        x2 : float
            Horizontal position of the end, in user units.
        y2 : float
            Vertical position of the end, in user units.
        stroke : str, optional
            Line color. Default INK.
        sw : float, optional
            Line width, in user units. Default 1.0.
        dash : str, optional
            Dash pattern, such as ``"4 3"`` (4 units drawn, 3 left blank). Default None draws a solid line.
        extra : str, optional
            Raw extra attributes. Default empty.
        """
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{d} {extra}/>')

    def path(self, d: str, fill="none", stroke=INK, sw=1.0, extra=""):
        """Draw an SVG path.

        Parameters
        ----------
        d : str
            The path data, such as ``"M160,186 C206,186 222,130 320,130"``.
        fill : str, optional
            Fill color. Default ``"none"``.
        stroke : str, optional
            Outline color. Default INK.
        sw : float, optional
            Outline width, in user units. Default 1.0.
        extra : str, optional
            Raw extra attributes. Default empty.
        """
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def circle(self, cx, cy, r, fill="none", stroke="none", sw=1.0):
        """Draw a circle.

        Parameters
        ----------
        cx : float
            Horizontal position of the center, in user units.
        cy : float
            Vertical position of the center, in user units.
        r : float
            Radius, in user units.
        fill : str, optional
            Fill color. Default ``"none"``.
        stroke : str, optional
            Outline color. Default ``"none"``.
        sw : float, optional
            Outline width, in user units. Default 1.0.
        """
        self.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s: str, size=13.5, role="sans", bold=False, anchor="start", fill=INK, italic=False,
             extra=""):
        """Write one line of text; every text of a figure goes through here, which knows its role.

        The role picks the font family (FAMILY); a bold mono text uses Latin Modern Mono Light, the only bold of
        Latin Modern Mono. No-break spaces are printed as word spaces, the width ``width`` measured them at. The
        element is tagged ``data-placed="data"``.

        Parameters
        ----------
        x : float
            Horizontal position of the anchor point, in user units.
        y : float
            Vertical position of the baseline, in user units.
        s : str
            The text.
        size : float, optional
            Font size, in user units. Default 13.5.
        role : str, optional
            ``"serif"`` (sentences and notes), ``"sans"`` (names, labels, axis words, legend entries), ``"mono"``
            (amounts and numbers) or ``"serif_it"``. Default ``"sans"``.
        bold : bool, optional
            True for bold. Default False.
        anchor : str, optional
            Which point of the text stands at x: ``"start"``, ``"middle"`` or ``"end"``. Default ``"start"``.
        fill : str, optional
            Text color. Default INK, the color of every label. NEUTRAL is printed as NEUTRAL_TEXT.
        italic : bool, optional
            True for italic. Default False.
        extra : str, optional
            Raw extra attributes. Default empty.
        """
        # bold numbers use Latin Modern Mono Light, the only bold face of Latin Modern Mono
        fam = FAMILY["mono_bold"] if role == "mono" and bold else FAMILY[role]
        st = ' font-style="italic"' if italic else ""
        wt = ' font-weight="bold"' if bold else ""
        fill = NEUTRAL_TEXT if fill == NEUTRAL else fill
        # Latin Modern's no-break space is as wide as a figure (a hole in « 121 Md$ »), and width() measures it as a
        # word space: the line is already laid out, so it is printed as the word space it was measured as.
        s = s.replace(" ", " ").replace(" ", " ")
        # escape() turns &, < and > into entities, so any text is safe inside the XML
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{fam}" font-size="{size}"{wt}{st} '
                 f'text-anchor="{anchor}" fill="{fill}" data-placed="data" {extra}>{escape(s)}</text>')

    def lines(self, x, y, rows: list[str], size=13.5, lead=1.25, **kw) -> float:
        """Write several lines of text, one under the other.

        Parameters
        ----------
        x : float
            Horizontal position of the anchor point, in user units.
        y : float
            Baseline of the first line, in user units.
        rows : list[str]
            The lines, from top to bottom.
        size : float, optional
            Font size, in user units. Default 13.5.
        lead : float, optional
            Distance between two baselines, in multiples of ``size``. Default 1.25.
        **kw : dict
            Other arguments of ``text`` (role, bold, anchor, fill, italic, extra).

        Returns
        -------
        float
            Baseline of the last line, in user units.
        """
        for n, r in enumerate(rows):
            # baselines are size x lead apart
            self.text(x, y + n * size * lead, r, size=size, **kw)
        return y + (len(rows) - 1) * size * lead

    def logo(self, nid: str, x: float, y: float, w: float, h: float, alt: str, anchor: str = "start",
             size: float | None = None, min_height: float = 0.0, named: str | None = None) -> float:
        """Embed an actor's logo in the slot (x, y, w, h) at the shared ``size`` (see ``logo_markup``).

        The logo is copied into the SVG (no external link) and carries a ``<title>`` with its name.

        Parameters
        ----------
        nid : str
            Identifier of the actor, as in ``data/nodes.csv``.
        x : float
            Left edge of the slot, in user units.
        y : float
            Top edge of the slot, in user units.
        w : float
            Width of the slot, in user units.
        h : float
            Height of the slot, in user units.
        alt : str
            Name of the logo for screen readers.
        anchor : str, optional
            Aligns the ink to the slot's ``"start"``, ``"middle"`` or ``"end"``. Default ``"start"``.
        size : float, optional
            The size shared by the logos that must look alike. Default None fits the logo alone to the slot.
        min_height : float, optional
            The smallest height of the ink box, in user units. Default 0.0.
        named : str, optional
            Name to write in front of an emblem (see ``logo_source``). Default None.

        Returns
        -------
        float
            The drawn width of the ink, in user units.
        """
        mk, lw = logo_markup(nid, x, y, w, h, alt, anchor, size, min_height, named)
        self.add(mk)
        return lw

    def flag(self, cid: str, x: float, y: float, h: float, alt: str) -> float:
        """Embed a national flag of height ``h`` at (x, y), its official proportions kept.

        Parameters
        ----------
        cid : str
            Identifier of the country: the name of its file in ``data/flags/`` without ``.svg``.
        x : float
            Left edge of the flag, in user units.
        y : float
            Top edge of the flag, in user units.
        h : float
            Height of the flag, in user units.
        alt : str
            Name of the flag for screen readers.

        Returns
        -------
        float
            The drawn width of the flag, in user units.
        """
        mk, fw = flag_markup(cid, x, y, h, alt)
        self.add(mk)
        return fw

    def markup(self) -> str:
        """Return the whole SVG document.

        The document opens with its ``<title>``, its ``<desc>`` and a white background rectangle, then holds every
        element added, in order.

        Returns
        -------
        str
            The SVG document, ending with a newline.
        """
        # width, height and viewBox are equal, so one user unit is one pixel at scale 1; a white rectangle
        # paints the page under everything else
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.0f}" height="{self.h:.0f}" '
                f'viewBox="0 0 {self.w:.0f} {self.h:.0f}" role="img" lang="{self.lang}">'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>'
                f'<rect x="0" y="0" width="{self.w:.0f}" height="{self.h:.0f}" fill="#FFFFFF"/>')
        return head + "".join(self.parts) + "</svg>\n"


def wrap(text: str, maxw: float, size: float, role="serif", bold=False) -> list[str]:
    """Break a text into lines no wider than ``maxw``, greedily on word boundaries, measured with the real font.

    A single word wider than ``maxw`` stays alone on its line.

    Parameters
    ----------
    text : str
        The text, words separated by spaces.
    maxw : float
        Largest width of a line, in user units.
    size : float
        Font size, in user units.
    role : str, optional
        Font role used to measure. Default ``"serif"``.
    bold : bool, optional
        True to measure the bold face. Default False.

    Returns
    -------
    list[str]
        The lines, from top to bottom.
    """
    words, rows, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()     # the current line with one more word
        # keep the word on this line when it fits, or when the line is empty (a word wider than maxw stays alone)
        if width(t, size, role, bold) <= maxw or not cur:
            cur = t
        else:
            rows.append(cur)            # the line is full: close it and start the next one with this word
            cur = w
    if cur:
        rows.append(cur)
    return rows


def arrow_head(x, y, ang, size, fill):
    """Return a triangular arrow tip whose point is at (x, y), pointing along angle ``ang``.

    The two back corners lie ``size`` away from the point, 0.42 radian (about 24 degrees) on each side of the
    direction opposite to ``ang``.

    Parameters
    ----------
    x : float
        Horizontal position of the point, in user units.
    y : float
        Vertical position of the point, in user units.
    ang : float
        Direction of the arrow, in radians: 0 points right, π / 2 points down (SVG's y axis grows downward).
    size : float
        Length of the tip, in user units.
    fill : str
        Fill color.

    Returns
    -------
    str
        A ``<path>`` element.
    """
    # the two back corners: from the tip, go backward (ang + π) turned by ±0.42 radian, about 24 degrees
    a1, a2 = ang + math.pi - 0.42, ang + math.pi + 0.42
    p = [(x, y), (x + size * math.cos(a1), y + size * math.sin(a1)), (x + size * math.cos(a2), y + size * math.sin(a2))]
    return f'<path d="M{p[0][0]:.2f},{p[0][1]:.2f} L{p[1][0]:.2f},{p[1][1]:.2f} L{p[2][0]:.2f},{p[2][1]:.2f} Z" fill="{fill}"/>'


# --------------------------------------------------------------------------- the nature of an amount
# One visual code for every figure that draws an amount of the flows (see csai.nature for the data side). The fill
# says how firm the money is, never a dash: a dashed line reads as a border and fades in print.
#   paid       solid fill in the hue: money already paid or a closed investment;
#   committed  light fill, outline in the hue: a promise to pay (contract, filed commitment, lease);
#   open       white fill, outline in the hue: nothing firm, an announcement or the part of a promise above its firm
#              floor (a ceiling « up to »).
# The label carries the rest: « ≈ » for an estimate, « jusqu'à » / « up to » for a ceiling, « /an » / « /yr » for a
# yearly flow and « sur N ans » / « over N yr » for the horizon of a commitment when one is known.
NATURE_PARTS = ("paid", "committed", "open")


def nature_style(part: str, colour: str, sw: float = 1.1) -> dict:
    """Return the fill, outline and outline width that draw one part of an amount.

    Parameters
    ----------
    part : {"paid", "committed", "open"}
        The part, as ``csai.nature.firmness`` splits an amount.
    colour : str
        The hue of the shape (one of the print colours, such as ``BLUE``).
    sw : float, optional
        Outline width, in user units. Default 1.1.

    Returns
    -------
    dict
        ``fill``, ``stroke`` and ``sw``, ready for ``Svg.rect`` or ``Svg.path``.

    Raises
    ------
    KeyError
        When ``part`` is none of ``NATURE_PARTS``.
    """
    fills = {"paid": colour, "committed": LIGHT.get(colour, "#FFFFFF"), "open": "#FFFFFF"}
    return {"fill": fills[part], "stroke": colour, "sw": sw}


def dominant(parts: dict) -> str:
    """Return the part that holds the largest amount.

    Parameters
    ----------
    parts : dict
        Part (``paid``, ``committed``, ``open``) to amount.

    Returns
    -------
    str
        The part with the largest amount; ``committed`` when every amount is zero.
    """
    best = max(NATURE_PARTS, key=lambda k: (parts.get(k, 0.0), k == "committed"))
    return best if parts.get(best, 0.0) > 0 else "committed"


def nature_bar(svg: Svg, x: float, y: float, h: float, parts: dict, colour: str, sw: float = 1.1) -> float:
    """Draw a horizontal bar split into its paid, committed and open parts, in that order from the left.

    Parameters
    ----------
    svg : Svg
        The figure.
    x, y : float
        Left end and top of the bar, in user units.
    h : float
        Height of the bar, in user units.
    parts : dict
        Part to length, in user units (an amount already multiplied by the scale).
    colour : str
        The hue of the bar.
    sw : float, optional
        Outline width. Default 1.1.

    Returns
    -------
    float
        The right end of the bar.
    """
    for part in NATURE_PARTS:
        w = parts.get(part, 0.0)
        if w > 0:
            st = nature_style(part, colour, sw)
            svg.rect(x, y, w, h, fill=st["fill"], stroke=st["stroke"], sw=st["sw"])
            x += w
    return x


def nature_band(svg: Svg, path_at, parts: dict, colour: str, sw: float = 1.1) -> None:
    """Draw a band along a path as parallel strips: paid, then committed, then open, from one edge to the other.

    Each strip is as wide as its part and drawn in its style (``nature_style``): a stroke in the hue, then, for a
    committed or open strip, a narrower stroke in the light colour or in white, which leaves an outline in the hue. A
    band too thin to show its strips (under four outlines) is one stroke in the hue, hollowed when most of it is
    open.

    Parameters
    ----------
    svg : Svg
        The figure.
    path_at : callable
        ``path_at(dy)`` returns the path data of the center line moved ``dy`` user units across the band (down for a
        horizontal band); the strips are drawn along ``path_at(offset)`` for the offset of each strip's center.
    parts : dict
        Part to width, in user units.
    colour : str
        The hue of the band.
    sw : float, optional
        Outline width of each strip. Default 1.1.
    """
    total = sum(parts.get(k, 0.0) for k in NATURE_PARTS)
    if total <= 0:
        return
    if total < 4 * sw:
        svg.path(path_at(0.0), stroke=colour, sw=round(total, 3))
        if dominant(parts) == "open":
            svg.path(path_at(0.0), stroke="#FFFFFF", sw=round(max(total - 2 * sw, 0.4), 3))
        return
    edge = -total / 2
    for part in NATURE_PARTS:
        w = parts.get(part, 0.0)
        if w <= 0:
            continue
        d = path_at(round(edge + w / 2, 3))
        svg.path(d, stroke=colour, sw=round(w, 3))
        if part != "paid" and w > 2 * sw:
            svg.path(d, stroke=nature_style(part, colour)["fill"], sw=round(w - 2 * sw, 3))
        edge += w


def nature_swatch(svg: Svg, x: float, y: float, part: str, colour: str, w: float = 20, h: float = 12) -> None:
    """Draw the legend swatch of one part: a small rectangle in the part's style.

    Parameters
    ----------
    svg : Svg
        The figure.
    x, y : float
        Left and top of the swatch, in user units.
    part : {"paid", "committed", "open"}
        The part it stands for.
    colour : str
        The hue.
    w, h : float, optional
        Width and height of the swatch. Default 20 by 12.
    """
    st = nature_style(part, colour)
    svg.rect(x, y, w, h, fill=st["fill"], stroke=st["stroke"], sw=st["sw"])


def save(svg: Svg, out: Path, png_width: int = 2200) -> None:
    """Write the figure as SVG, PDF (fonts embedded) and PNG (for the eyeball loop and the web).

    The PDF and PNG are made by rsvg-convert. SOURCE_DATE_EPOCH defaults to 1764547200 (1 December 2025, midnight
    UTC) so that the PDF's date, and hence its bytes, stay the same from one run to the next.

    Parameters
    ----------
    svg : Svg
        The figure.
    out : pathlib.Path
        Path of the output files without extension; ``.svg``, ``.pdf`` and ``.png`` are added. Missing folders
        are created.
    png_width : int, optional
        Width of the PNG, in pixels, on a white background. Default 2200, narrowed for a figure so tall that its
        PNG would pass the 32,767 pixels rsvg-convert can render.

    Raises
    ------
    AssertionError
        When rsvg-convert fails (``osh.system`` checks its exit code).
    """
    osh.make_directory(out.parent)
    out.with_suffix(".svg").write_text(svg.markup(), encoding="utf-8")
    # SOURCE_DATE_EPOCH fixes the date written in the PDF (1 December 2025 by default), for identical files
    # (osh.system takes no environment: rsvg-convert inherits this process's, where the default is set)
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1764547200")
    osh.system(shlex.join(["rsvg-convert", "-f", "pdf", "-o", str(out.with_suffix(".pdf")),
                           str(out.with_suffix(".svg"))]))
    # the PNG on a white background, png_width pixels wide (2200 by default, sharp on high-density screens); a very
    # tall figure is narrowed so that its height stays under the 32,767 pixels rsvg-convert can render
    png_width = min(png_width, int(32000 * svg.w / svg.h)) if svg.h else png_width
    osh.system(shlex.join(["rsvg-convert", "-w", str(png_width), "-b", "#FFFFFF", "-o", str(out.with_suffix(".png")),
                           str(out.with_suffix(".svg"))]))
