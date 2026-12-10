"""Logos and flags at equal visual weight, measured on their ink.

Every logo is drawn once by rsvg-convert on white, at a fixed height. Its ink is every pixel that differs from the
white page; the ink box and the ink density (mean darkness inside that box) are what the rules below use, never the
margins of the file.

Every logo that must look alike shares one ``size``. At size s, a logo of ink aspect a (width over height) and density
d gets an ink box s·√a·g wide and s/√a·g tall, with g = (D / d)^½ bounded to [0.85, 1.15] and D the median density
of the study's logos: a long wordmark spreads out, a square emblem stands taller, and a pale logo grows a little
while a heavy one shrinks, so that a column of logos reads as one weight. The slot is a hard bound: a logo that
would leave it is shrunk alone. The ink, not the file, is aligned to the slot.

The companies' logos are used to name them, as a newspaper does; ``data/logos/SOURCES.csv`` gives where each file
comes from. Flags keep their official proportions at one height, with a hairline when their edge fades into the page.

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

import hashlib
import math
import subprocess
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image

RASTER_H = 240          # height in pixels of the drawing the ink is measured on
INK_DIFF = 14           # a pixel is ink when one channel departs from white by more than this (0-255)
D_MED = 0.42            # median ink density of the study's logos
# bounds of the weight factor g: a pale or heavy logo changes size by at most 15 %, so its shape still decides
G_MIN, G_MAX = 0.85, 1.15
HAIRLINE = "#D4D2D2"    # light gray of the frame drawn around a flag whose edge fades into the white page


@dataclass(frozen=True)
class Ink:
    """A logo document and what its ink measures: box in viewBox units, aspect, density."""
    doc: str                # a standalone <svg> document
    vb: tuple[float, float, float, float]       # viewBox of the document (x, y, w, h)
    box: tuple[float, float, float, float]       # ink box (x, y, w, h) in viewBox units
    aspect: float           # width over height of the ink box
    density: float          # mean darkness inside the ink box, 0 (white) to 1 (black)

    @property
    def g(self) -> float:
        """Return the weight correction factor g of this logo.

        A pale logo (low ink density) gets a factor above 1 and grows a little; a heavy logo gets a factor below 1
        and shrinks, so that a column of logos reads as one weight. The factor is g = (D_MED / density)^½, bounded to
        [G_MIN, G_MAX] = [0.85, 1.15]; the density is floored at 0.001 so that a blank drawing never divides by zero.

        Returns
        -------
        float
            The factor g, between 0.85 and 1.15.
        """
        # the square root softens the correction: a logo half as dense as the median would grow by √2, but
        # the bounds cap the change at 15 %
        return min(G_MAX, max(G_MIN, (D_MED / max(self.density, 1e-3)) ** 0.5))

    def unit(self) -> tuple[float, float]:
        """Return the size of the ink box at size 1.

        The width is √aspect x g and the height is g / √aspect: a long wordmark spreads out, a square emblem stands
        taller, and every logo drawn at one shared size looks equally heavy.

        Returns
        -------
        tuple[float, float]
            (width, height) of the ink box at size 1, in units of the size.
        """
        # width x height = g², whatever the aspect: at one size, every logo covers the same area of ink box
        r = math.sqrt(self.aspect)
        return r * self.g, self.g / r


def _render(doc: str, height: int) -> Image.Image:
    """Draw an SVG document on a white background with rsvg-convert.

    Parameters
    ----------
    doc : str
        A standalone ``<svg>`` document.
    height : int
        Height of the drawing, in pixels; the width follows the document's proportions.

    Returns
    -------
    PIL.Image.Image
        The drawing as an RGB image.

    Raises
    ------
    FileNotFoundError
        When the ``rsvg-convert`` program is not installed.
    subprocess.CalledProcessError
        When rsvg-convert fails on the document.
    """
    # rsvg-convert reads and writes files, so the document goes through a temporary folder deleted afterward
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d) / "l.svg", Path(d) / "l.png"
        src.write_text(doc, encoding="utf-8")
        # -h fixes the height in pixels, -b paints the white page the ink is measured against
        subprocess.run(["rsvg-convert", "-h", str(height), "-b", "white", "-o", str(out), str(src)], check=True)
        return Image.open(out).convert("RGB")


@lru_cache(maxsize=None)
def _measure(doc: str) -> Ink:
    """Measure the ink of a standalone SVG document (cached on its content).

    The document is drawn RASTER_H pixels tall on white. A pixel is ink when one of its color channels departs
    from white by more than INK_DIFF (on a 0 to 255 scale). The ink box is the smallest rectangle that holds every
    ink pixel (the whole drawing when there is no ink at all). The ink density is the mean darkness, one minus the
    luminance, inside that box. The box is then converted back to the document's viewBox units.

    Parameters
    ----------
    doc : str
        A standalone ``<svg>`` document with a ``viewBox`` attribute.

    Returns
    -------
    Ink
        The document with its viewBox, its ink box, its ink aspect (width over height) and its ink density.

    Raises
    ------
    IndexError
        When the document has no ``viewBox`` attribute.
    subprocess.CalledProcessError
        When rsvg-convert fails on the document.
    """
    # the four numbers of the viewBox attribute: x, y, width, height in the document's own units
    vb = tuple(float(v) for v in doc.split('viewBox="', 1)[1].split('"', 1)[0].split())
    a = np.asarray(_render(doc, RASTER_H), dtype=float)     # array of shape (H, W, 3), values 0 to 255
    H, W = a.shape[:2]
    # a pixel is ink when its darkest channel is more than INK_DIFF below white (255)
    ys, xs = np.nonzero(255 - a.min(axis=2) > INK_DIFF)
    # ink box in pixels, the right and bottom edges exclusive; a blank drawing keeps the whole picture
    x0, y0, x1, y1 = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0, W, H)
    # relative luminance (ITU-R BT.709 weights), 0 for black and 1 for white
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255
    density = float((1 - lum[y0:y1, x0:x1]).mean())
    # pixels to viewBox units: the picture covers the whole viewBox
    kx, ky = vb[2] / W, vb[3] / H
    box = (vb[0] + x0 * kx, vb[1] + y0 * ky, (x1 - x0) * kx, (y1 - y0) * ky)
    return Ink(doc, vb, box, box[2] / box[3], density)


def measure(doc: str) -> Ink:
    """Return the ink of a standalone SVG document (cached on its content).

    Parameters
    ----------
    doc : str
        A standalone ``<svg>`` document with a ``viewBox`` attribute.

    Returns
    -------
    Ink
        The document with its viewBox, its ink box, its ink aspect and its ink density (see ``_measure``).

    Raises
    ------
    IndexError
        When the document has no ``viewBox`` attribute.
    subprocess.CalledProcessError
        When rsvg-convert fails on the document.
    """
    return _measure(doc)


def _fit_one(ink: Ink, slot: tuple[float, float, float, float], size: float | None, min_height: float) -> tuple[float, float]:
    """Compute the size of a logo's ink box inside its slot.

    The ink box takes the shared ``size``, grows to at least ``min_height`` tall, and never leaves the slot: a
    logo that would overflow is shrunk alone, its proportions kept.

    Parameters
    ----------
    ink : Ink
        The measured logo.
    slot : tuple[float, float, float, float]
        The slot (x, y, width, height), in user units of the figure (pixels of the SVG).
    size : float or None
        The size shared by the logos that must look alike; None fits the logo alone to the slot, as large as
        the slot allows.
    min_height : float
        The smallest height of the ink box, in user units.

    Returns
    -------
    tuple[float, float]
        (width, height) of the ink box, in user units.
    """
    uw, uh = ink.unit()                 # ink box at size 1
    _, _, sw, sh = slot
    # without a shared size, the largest size at which the ink box fits the slot
    s = min(sw / uw, sh / uh) if size is None else size
    w, h = s * uw, s * uh
    # a flat wordmark too low to read is raised to min_height, its proportions kept
    if h < min_height:
        w, h = w * min_height / h, min_height
    # the slot is a hard bound: shrink (never enlarge) until both sides fit
    k = min(1.0, sw / w, sh / h)
    return w * k, h * k


def place(ink: Ink, slot: tuple[float, float, float, float], size: float | None = None, anchor: str = "start",
          min_height: float = 0.0, title: str = "", attrs: dict | None = None) -> tuple[str, float]:
    """Place a logo in a slot and return its nested SVG markup.

    The ink, not the file's margins, is aligned to the slot: horizontally by ``anchor``, and centered on the
    slot's height. The nested ``<svg>`` shows the document cropped to its ink box, is marked ``role="img"`` and
    carries a ``<title>`` with the logo's name for screen readers.

    Parameters
    ----------
    ink : Ink
        The measured logo.
    slot : tuple[float, float, float, float]
        The slot (x, y, width, height), in user units of the figure.
    size : float, optional
        The size shared by the logos that must look alike (see ``common_size`` and ``row``). Default None fits
        the logo alone to the slot.
    anchor : str, optional
        Horizontal alignment of the ink in the slot: ``"start"``, ``"end"``, or anything else for the middle.
        Default ``"start"``.
    min_height : float, optional
        The smallest height of the ink box, in user units. Default 0.0.
    title : str, optional
        Name of the logo, written in its ``<title>`` and its ``aria-label``. Default empty.
    attrs : dict[str, object], optional
        Extra attributes of the nested ``<svg>``, such as ``{"data-marque": "openai"}``. Default None adds none.

    Returns
    -------
    tuple[str, float]
        The nested ``<svg>`` markup, and the drawn width of the ink in user units.
    """
    x, y, sw, sh = slot
    w, h = _fit_one(ink, slot, size, min_height)
    # top-left corner of the ink box: x by the anchor, y centered on the slot's height
    px = x if anchor == "start" else x + sw - w if anchor == "end" else x + (sw - w) / 2
    py = y + (sh - h) / 2
    bx, by, bw, bh = ink.box
    # the document's content without its outer <svg ...> and </svg> tags
    inner = ink.doc.split(">", 1)[1].rsplit("</svg>", 1)[0]
    extra = "".join(f' {k}="{escape(str(v))}"' for k, v in (attrs or {}).items())
    t = escape(title)
    # the nested <svg> shows only the ink box (its viewBox) stretched over (px, py, w, h); overflow="hidden" cuts
    # whatever lies outside the ink box
    return (f'<svg{extra} x="{px:.2f}" y="{py:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'viewBox="{bx:.3f} {by:.3f} {bw:.3f} {bh:.3f}" preserveAspectRatio="xMidYMid meet" overflow="hidden" '
            f'role="img" aria-label="{t}"><title>{t}</title>{inner}</svg>'), w


def common_size(inks: list[Ink], w: float, h: float, cap: float) -> float:
    """Return one size for logos that each stand in a w x h slot.

    The size is ``cap`` at most, and small enough that no logo is taller than its slot. A long wordmark too wide
    at that size is shrunk alone by ``place``.

    Parameters
    ----------
    inks : list[Ink]
        The measured logos that must look alike.
    w : float
        Width of each slot, in user units. The computation does not use it: ``place`` handles the width.
    h : float
        Height of each slot, in user units.
    cap : float
        The largest size allowed.

    Returns
    -------
    float
        The shared size.
    """
    # h / unit height is the size at which a logo is exactly as tall as its slot; the smallest of these wins
    return min([cap] + [h / ink.unit()[1] for ink in inks])


def row(inks: list[Ink], box: tuple[float, float, float, float], gap: float = 0.6, justify: str = "start",
        size: float | None = None) -> tuple[float, list[tuple[float, float, float, float]]]:
    """Lay out logos side by side in a band, at one shared size.

    Two neighbors are separated by ``gap`` x size. Without a given ``size``, the size is the largest at which the
    whole row fits the band's width and every logo fits the band's height.

    Parameters
    ----------
    inks : list[Ink]
        The measured logos, from left to right.
    box : tuple[float, float, float, float]
        The band (x, y, width, height), in user units of the figure.
    gap : float, optional
        Space between two inks, in units of the size. Default 0.6.
    justify : str, optional
        ``"center"`` centers the row in the band; anything else packs it to the left. Default ``"start"``.
    size : float, optional
        A size to impose, such as one shared between several rows. Default None computes the row's own.

    Returns
    -------
    tuple[float, list[tuple[float, float, float, float]]]
        The size used, and the slot (x, y, width, height) of each logo's ink, in user units.
    """
    x0, y0, bw, bh = box
    units = [ink.unit() for ink in inks]
    if size is None:
        # at size s the row is s x (sum of unit widths + gap x number of gaps) wide: solve for the band's width,
        # then make sure no logo is taller than the band
        size = min([bw / (sum(u[0] for u in units) + gap * (len(units) - 1))] + [bh / u[1] for u in units])
    ws = [u[0] * size for u in units]                   # width of each ink box, in user units
    total = sum(ws) + gap * size * (len(ws) - 1)        # width of the whole row
    x = x0 + (bw - total) / 2 if justify == "center" else x0
    slots = []
    # each slot is exactly as wide as its ink and as tall as the band; place() centers the ink vertically
    for wi, u in zip(ws, units):
        slots.append((x, y0, wi, bh))
        x += wi + gap * size
    return size, slots


@lru_cache(maxsize=None)
def edge_fades(doc: str) -> bool:
    """Tell whether the border of a drawing fades into the white page (cached).

    The drawing is rendered 60 pixels tall on white. Its border fades when more than a quarter of its edge pixels
    are lighter than 225 (on a 0 to 255 scale) in their darkest channel. A flag such as Japan's then needs a
    hairline around it.

    Parameters
    ----------
    doc : str
        A standalone ``<svg>`` document.

    Returns
    -------
    bool
        True when the drawing's border is close to white.
    """
    # 60 pixels tall is enough to judge the border; keep each pixel's darkest channel
    a = np.asarray(_render(doc, 60), dtype=float).min(axis=2)
    # the four borders: top row, bottom row, left column, right column (corners counted twice)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    light = int((edge > 225).sum())     # near-white pixels, on a 0 to 255 scale
    return light > 0.25 * len(edge)


def flag(doc: str, ratio: float, x: float, y: float, h: float, title: str, attrs: dict | None = None) -> tuple[str, float]:
    """Draw a flag at a given height, its official proportions kept.

    The flag fills its box exactly, with no cropping to its ink. A hairline frame (HAIRLINE gray, 0.5 wide) is
    added when the flag's edge fades into the page.

    Parameters
    ----------
    doc : str
        A standalone ``<svg>`` document of the flag, with a ``viewBox`` attribute.
    ratio : float
        Official width over height of the flag.
    x : float
        Left edge of the flag, in user units of the figure.
    y : float
        Top edge of the flag, in user units.
    h : float
        Height of the flag, in user units.
    title : str
        Name of the flag, written in its ``<title>`` and its ``aria-label``.
    attrs : dict[str, object], optional
        Extra attributes of the nested ``<svg>``. Default None adds none.

    Returns
    -------
    tuple[str, float]
        The markup (with its hairline when needed), and the flag's width h x ratio in user units.
    """
    w = h * ratio
    # a flag is never cropped to its ink: its whole viewBox is shown, stretched to the official proportions
    vb = doc.split('viewBox="', 1)[1].split('"', 1)[0]
    inner = doc.split(">", 1)[1].rsplit("</svg>", 1)[0]
    extra = "".join(f' {k}="{escape(str(v))}"' for k, v in (attrs or {}).items())
    t = escape(title)
    mk = (f'<svg{extra} x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" viewBox="{vb}" '
          f'preserveAspectRatio="none" overflow="hidden" role="img" aria-label="{t}"><title>{t}</title>{inner}</svg>')
    if edge_fades(doc):
        # an unfilled rectangle on the flag's outline, so that a mostly white flag keeps a visible edge
        mk += (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="{HAIRLINE}" '
               f'stroke-width="0.5"/>')
    return mk, w


def digest(doc: str) -> str:
    """Return a short fingerprint of an SVG document.

    Parameters
    ----------
    doc : str
        The document.

    Returns
    -------
    str
        The first 10 hexadecimal characters of the SHA-1 hash of the document in UTF-8.
    """
    # SHA-1 serves as a fingerprint here, not as security; 10 hexadecimal characters tell the logos apart
    return hashlib.sha1(doc.encode("utf-8")).hexdigest()[:10]
