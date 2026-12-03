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
Warith HARCHAOUI <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith HARCHAOUI"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import ImageFont

from . import marks as M

ROOT = Path(__file__).resolve().parents[2]
LOGO_DIR = ROOT / "data" / "logos"
FLAG_DIR = ROOT / "data" / "flags"


@lru_cache(maxsize=1)
def _logos():
    """The logo module of data/raw/logos (sanitising, cropping, embedding), loaded from its file."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("csai_logos", LOGO_DIR / "logos.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def has_logo(nid: str) -> bool:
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
MEDIAN_UNIT_H = 4.5 ** -0.5   # ink height at size 1 of a logo of median aspect (4.5:1) and median density


def _glyph_paths(text: str, x0: float, baseline: float) -> tuple[str, float]:
    """``text`` in Latin Modern Sans as SVG paths (font units, 1000 per em), from x0 on ``baseline``; (paths, end x)."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTFont
    font = TTFont(str(FONT_DIR / FONT_FILES[("sans", False)]))
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    out, x = [], x0
    for ch in text:
        g = glyphs[cmap[ord(ch)]]
        pen = SVGPathPen(glyphs)
        g.draw(pen)
        if pen.getCommands():
            out.append(f'<path transform="translate({x:.1f},{baseline:.1f}) scale(1,-1)" d="{pen.getCommands()}"/>')
        x += g.width
    return f'<g fill="{INK}">{"".join(out)}</g>', x


@lru_cache(maxsize=None)
def logo_source(nid: str, named: str | None = None) -> M.Ink:
    """The actor's logo, measured on its ink (the Musk group assembled by logos.py).

    ``named``: an emblem that does not say its name gets it written in front of it (Latin Modern Sans, ink), and the pair
    is measured and sized as one logo, so it weighs as much as a wordmark of the same column."""
    vb, ratio, inner = _logos().logo(nid)
    if named:
        e = 1.6 * CAP * 1000                     # the emblem 1.6 cap heights tall, centred on the capitals
        top = CAP * 1000 / 2 + e / 2             # baseline, so that the emblem's top is at 0
        text, tw = _glyph_paths(named, 0, top)
        ex = tw + 0.3 * 1000
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ex + e * ratio:.1f} {e:.1f}">'
               f'{text}<svg x="{ex:.1f}" y="0" width="{e * ratio:.1f}" height="{e:.1f}" viewBox="{vb}" '
               f'preserveAspectRatio="xMidYMid meet">{inner}</svg></svg>')
    else:
        doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return M.measure(doc)


def logo_ratio(nid: str) -> float:
    """Aspect (w/h) of the logo's ink box."""
    return logo_source(nid).aspect


def text_size(font_size: float, emblem: float = EMBLEM) -> tuple[float, float]:
    """(size, floor) for logos standing beside text of ``font_size``: the shared size and the smallest ink height."""
    cap = CAP * font_size
    return emblem * cap, FLOOR * cap


def column_size(entries: list[tuple[str, str | None]], w: float, h: float, fill: float = FILL) -> float:
    """The shared size of a column of logos facing bars, each in a slot w x h: a logo of median aspect and weight
    fills ``fill`` of the slot's height, unless a logo would then be taller than its slot."""
    return M.common_size([logo_source(i, n) for i, n in entries], w, h, fill * h / MEDIAN_UNIT_H)


def logo_markup(nid: str, x: float, y: float, w: float, h: float, alt: str | None, anchor: str = "start",
                size: float | None = None, min_height: float = 0.0, group: str = "",
                named: str | None = None) -> tuple[str, float]:
    """The logo placed in the slot (x, y, w, h) at the shared ``size``: (markup, drawn width of the ink).

    ``anchor`` aligns the ink to the slot's start, middle or end; ``size`` None fits it alone to the slot."""
    return M.place(logo_source(nid, named), (x, y, w, h), size=size, anchor=anchor, min_height=min_height,
                   title=alt or nid, attrs={"data-marque": nid})


def row_size(ids: list[str], box: tuple[float, float, float, float], gap: float = 0.6) -> float:
    """The shared size logo_row would give these logos in ``box`` (to share one size between several rows)."""
    return M.row([logo_source(i) for i in ids], box, gap=gap)[0]


def logo_row(ids: list[str], box: tuple[float, float, float, float], titles: list[str], justify: str = "start",
             gap: float = 0.6, group: str = "row", size: float | None = None) -> tuple[list[str], float]:
    """A row of logos at equal weight and even rhythm in the band ``box``: (markups, x of the last ink edge).

    ``size`` (at most the row's own) shares one size between several rows: the gaps stay 0.6 x size."""
    inks = [logo_source(i) for i in ids]
    sz, slots = M.row(inks, box, gap=gap, justify=justify, size=size)
    out, end = [], box[0]
    for i, ink, t, sl in zip(ids, inks, titles, slots):
        mk, w = M.place(ink, sl, size=sz, anchor="start", title=t, attrs={"data-marque": i})
        out.append(mk)
        end = sl[0] + w
    return out, end


def flag_markup(cid: str, x: float, y: float, h: float, alt: str) -> tuple[str, float]:
    """A national flag of height ``h`` at (x, y), official proportions, hairline when its edge fades into the page."""
    vb, ratio, inner = _flag(cid)
    doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return M.flag(doc, ratio, x, y, h, alt, attrs={"data-marque": f"flag-{cid}"})


@lru_cache(maxsize=None)
def _flag(cid: str) -> tuple[str, float, str]:
    raw = (FLAG_DIR / f"{cid}.svg").read_text(encoding="utf-8")
    return _logos().assainit(raw, f"flag-{cid}-")


def flag_ratio(cid: str) -> float:
    return _flag(cid)[1]

# Latin Modern, the report's fonts: $CSAI_FONT_DIR, else the repository's fonts/ folder, else the user's fonts
FONT_DIR = Path(os.environ.get("CSAI_FONT_DIR") or next(
    (d for d in (ROOT / "fonts", Path.home() / "Library" / "Fonts", Path.home() / ".fonts",
                 Path.home() / ".local" / "share" / "fonts") if (d / "lmsans10-regular.otf").exists()),
    ROOT / "fonts"))
FONT_FILES = {
    ("serif", False): "lmroman10-regular.otf", ("serif", True): "lmroman10-bold.otf",
    ("sans", False): "lmsans10-regular.otf", ("sans", True): "lmsans10-bold.otf",
    ("mono", False): "lmmono10-regular.otf", ("mono", True): "lmmonolt10-bold.otf",
    ("serif_it", False): "lmroman10-italic.otf",
}
FAMILY = {
    "serif": "Latin Modern Roman, Georgia, serif",
    "serif_it": "Latin Modern Roman, Georgia, serif",
    "sans": "Latin Modern Sans, Helvetica, sans-serif",
    "mono": "Latin Modern Mono, Courier, monospace",
    "mono_bold": "Latin Modern Mono Light, Courier, monospace",  # LM Mono's only bold
}

RED, ORANGE, YELLOW, GREEN = "#EE454C", "#F88D38", "#F7DE68", "#14B880"
BLUE, TURQUOISE, PURPLE, PINK = "#437DB5", "#4FBFB9", "#BC67AB", "#FF849B"
NEUTRAL, BROWN, INK = "#818690", "#A8704D", "#261F1F"
LIGHT = {RED: "#FCDADB", ORANGE: "#FEE8D7", YELLOW: "#FDF8E1", GREEN: "#B8EAD9", BLUE: "#D9E5F0",
         TURQUOISE: "#DCF2F1", PURPLE: "#F2E1EE", PINK: "#FFE6EB", BROWN: "#EEE2DB", NEUTRAL: "#E6E7E9"}
RULE, RULE_SOFT = "#D4D2D2", "#E6E7E9"

LAYER_COLOR = {"hardware": BROWN, "compute": TURQUOISE, "models": PINK, "uses": NEUTRAL}
KIND_COLOR = {"purchase": BLUE, "investment": ORANGE}


@lru_cache(maxsize=None)
def _font(role: str, bold: bool, size_tenths: int):
    f = FONT_FILES.get((role, bold)) or FONT_FILES[(role, False)]
    return ImageFont.truetype(str(FONT_DIR / f), size_tenths / 10 * 10)  # measured at 10x


def width(text: str, size: float, role: str = "sans", bold: bool = False) -> float:
    """Advance width of ``text`` in user units at ``size``."""
    f = _font(role, bold, 100)
    # replace glyphs the Latin Modern fonts lack by one of the same width before measuring
    t = text.replace("≈", "~").replace("≤", "<").replace("≥", ">").replace(" ", " ").replace(" ", " ")
    return f.getlength(t) * size / 100


def fmt(x: float, lang: str, nd: int = 0, approx: bool = False) -> str:
    """French: 1 400,5 (no-break space, decimal comma). English: 1,400.5."""
    s = f"{x:,.{nd}f}"
    if lang == "fr":
        s = s.replace(",", " ").replace(".", ",")
    return ("≈ " if approx else "") + s


def pct(x: float, lang: str, nd: int = 0) -> str:
    s = fmt(100 * x, lang, nd)
    return s + (" %" if lang == "fr" else "%")


class Svg:
    """Accumulates SVG elements; every text goes through :meth:`text`, which knows its role."""

    def __init__(self, w: float, h: float, title: str, desc: str, lang: str):
        self.w, self.h, self.lang = w, h, lang
        self.parts: list[str] = []
        self.title, self.desc = title, desc

    def add(self, s: str) -> None:
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1.0, rx=0.0, extra=""):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 0):.2f}" height="{max(h, 0):.2f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.0, dash: str | None = None, extra=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{d} {extra}/>')

    def path(self, d: str, fill="none", stroke=INK, sw=1.0, extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def circle(self, cx, cy, r, fill="none", stroke="none", sw=1.0):
        self.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s: str, size=13.5, role="sans", bold=False, anchor="start", fill=INK, italic=False,
             extra=""):
        fam = FAMILY["mono_bold"] if role == "mono" and bold else FAMILY[role]
        st = ' font-style="italic"' if italic else ""
        wt = ' font-weight="bold"' if bold else ""
        # Latin Modern's no-break space is as wide as a figure (a hole in « 121 Md$ »), and width() measures it as a
        # word space: the line is already laid out, so it is printed as the word space it was measured as.
        s = s.replace(" ", " ").replace(" ", " ")
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{fam}" font-size="{size}"{wt}{st} '
                 f'text-anchor="{anchor}" fill="{fill}" data-placed="data" {extra}>{escape(s)}</text>')

    def lines(self, x, y, rows: list[str], size=13.5, lead=1.25, **kw) -> float:
        for n, r in enumerate(rows):
            self.text(x, y + n * size * lead, r, size=size, **kw)
        return y + (len(rows) - 1) * size * lead

    def logo(self, nid: str, x: float, y: float, w: float, h: float, alt: str, anchor: str = "start",
             size: float | None = None, min_height: float = 0.0, group: str = "", named: str | None = None) -> float:
        """Embed an actor's logo in the slot (x, y, w, h) at the shared ``size`` (see logo_markup); returns the drawn
        width. The logo is copied into the SVG (no external link) and carries a <title> with its name."""
        mk, lw = logo_markup(nid, x, y, w, h, alt, anchor, size, min_height, group, named)
        self.add(mk)
        return lw

    def flag(self, cid: str, x: float, y: float, h: float, alt: str) -> float:
        """Embed a national flag of height ``h`` at (x, y), its official proportions kept; returns the drawn width."""
        mk, fw = flag_markup(cid, x, y, h, alt)
        self.add(mk)
        return fw

    def markup(self) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.0f}" height="{self.h:.0f}" '
                f'viewBox="0 0 {self.w:.0f} {self.h:.0f}" role="img" lang="{self.lang}">'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>'
                f'<rect x="0" y="0" width="{self.w:.0f}" height="{self.h:.0f}" fill="#FFFFFF"/>')
        return head + "".join(self.parts) + "</svg>\n"


def wrap(text: str, maxw: float, size: float, role="serif", bold=False) -> list[str]:
    """Greedy wrap on word boundaries, measured with the real font."""
    words, rows, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if width(t, size, role, bold) <= maxw or not cur:
            cur = t
        else:
            rows.append(cur)
            cur = w
    if cur:
        rows.append(cur)
    return rows


def arrow_head(x, y, ang, size, fill):
    """Triangle tip at (x, y), pointing along angle ``ang`` (radians)."""
    import math
    a1, a2 = ang + math.pi - 0.42, ang + math.pi + 0.42
    p = [(x, y), (x + size * math.cos(a1), y + size * math.sin(a1)), (x + size * math.cos(a2), y + size * math.sin(a2))]
    return f'<path d="M{p[0][0]:.2f},{p[0][1]:.2f} L{p[1][0]:.2f},{p[1][1]:.2f} L{p[2][0]:.2f},{p[2][1]:.2f} Z" fill="{fill}"/>'


def save(svg: Svg, out: Path, png_width: int = 2200) -> None:
    """Write SVG, PDF (fonts embedded) and PNG (for the eyeball loop and the blog)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".svg").write_text(svg.markup(), encoding="utf-8")
    env = dict(os.environ, SOURCE_DATE_EPOCH=os.environ.get("SOURCE_DATE_EPOCH", "1764547200"))
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out.with_suffix(".pdf")), str(out.with_suffix(".svg"))],
                   check=True, env=env)
    subprocess.run(["rsvg-convert", "-w", str(png_width), "-b", "#FFFFFF", "-o", str(out.with_suffix(".png")),
                    str(out.with_suffix(".svg"))], check=True, env=env)
