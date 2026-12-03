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
Warith HARCHAOUI <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

__author__ = "Warith HARCHAOUI"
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
G_MIN, G_MAX = 0.85, 1.15
HAIRLINE = "#D4D2D2"


@dataclass(frozen=True)
class Ink:
    """A logo document and what its ink measures: box in viewBox units, aspect, density."""
    doc: str                # a standalone <svg> document
    vb: tuple[float, float, float, float]
    box: tuple[float, float, float, float]       # ink box (x, y, w, h) in viewBox units
    aspect: float
    density: float

    @property
    def g(self) -> float:
        return min(G_MAX, max(G_MIN, (D_MED / max(self.density, 1e-3)) ** 0.5))

    def unit(self) -> tuple[float, float]:
        """(width, height) of the ink box at size 1."""
        r = math.sqrt(self.aspect)
        return r * self.g, self.g / r


def _render(doc: str, height: int) -> Image.Image:
    with tempfile.TemporaryDirectory() as d:
        src, out = Path(d) / "l.svg", Path(d) / "l.png"
        src.write_text(doc, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-h", str(height), "-b", "white", "-o", str(out), str(src)], check=True)
        return Image.open(out).convert("RGB")


@lru_cache(maxsize=None)
def _measure(doc: str) -> Ink:
    vb = tuple(float(v) for v in doc.split('viewBox="', 1)[1].split('"', 1)[0].split())
    a = np.asarray(_render(doc, RASTER_H), dtype=float)
    H, W = a.shape[:2]
    ys, xs = np.nonzero(255 - a.min(axis=2) > INK_DIFF)
    x0, y0, x1, y1 = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else (0, 0, W, H)
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255
    density = float((1 - lum[y0:y1, x0:x1]).mean())
    kx, ky = vb[2] / W, vb[3] / H
    box = (vb[0] + x0 * kx, vb[1] + y0 * ky, (x1 - x0) * kx, (y1 - y0) * ky)
    return Ink(doc, vb, box, box[2] / box[3], density)


def measure(doc: str) -> Ink:
    """The ink of a standalone <svg> document (cached on its content)."""
    return _measure(doc)


def _fit_one(ink: Ink, slot: tuple[float, float, float, float], size: float | None, min_height: float) -> tuple[float, float]:
    """(w, h) of the ink box in the slot: at the shared size, at least min_height tall, never out of the slot."""
    uw, uh = ink.unit()
    _, _, sw, sh = slot
    s = min(sw / uw, sh / uh) if size is None else size
    w, h = s * uw, s * uh
    if h < min_height:
        w, h = w * min_height / h, min_height
    k = min(1.0, sw / w, sh / h)
    return w * k, h * k


def place(ink: Ink, slot: tuple[float, float, float, float], size: float | None = None, anchor: str = "start",
          min_height: float = 0.0, title: str = "", attrs: dict | None = None) -> tuple[str, float]:
    """The logo in the slot (x, y, w, h): (nested <svg> markup, drawn width). The ink is aligned to the slot by
    ``anchor`` (start, middle, end) and centred on the slot's height."""
    x, y, sw, sh = slot
    w, h = _fit_one(ink, slot, size, min_height)
    px = x if anchor == "start" else x + sw - w if anchor == "end" else x + (sw - w) / 2
    py = y + (sh - h) / 2
    bx, by, bw, bh = ink.box
    inner = ink.doc.split(">", 1)[1].rsplit("</svg>", 1)[0]
    extra = "".join(f' {k}="{escape(str(v))}"' for k, v in (attrs or {}).items())
    t = escape(title)
    return (f'<svg{extra} x="{px:.2f}" y="{py:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'viewBox="{bx:.3f} {by:.3f} {bw:.3f} {bh:.3f}" preserveAspectRatio="xMidYMid meet" overflow="hidden" '
            f'role="img" aria-label="{t}"><title>{t}</title>{inner}</svg>'), w


def common_size(inks: list[Ink], w: float, h: float, cap: float) -> float:
    """One size for logos each in a w x h slot: ``cap`` at most, and no taller than its slot. A long wordmark too
    wide at that size is shrunk alone by ``place``."""
    return min([cap] + [h / ink.unit()[1] for ink in inks])


def row(inks: list[Ink], box: tuple[float, float, float, float], gap: float = 0.6, justify: str = "start",
        size: float | None = None) -> tuple[float, list[tuple[float, float, float, float]]]:
    """Logos side by side in the band ``box`` at one size, separated by gap x size: (size, slots of their inks)."""
    x0, y0, bw, bh = box
    units = [ink.unit() for ink in inks]
    if size is None:
        size = min([bw / (sum(u[0] for u in units) + gap * (len(units) - 1))] + [bh / u[1] for u in units])
    ws = [u[0] * size for u in units]
    total = sum(ws) + gap * size * (len(ws) - 1)
    x = x0 + (bw - total) / 2 if justify == "center" else x0
    slots = []
    for wi, u in zip(ws, units):
        slots.append((x, y0, wi, bh))
        x += wi + gap * size
    return size, slots


@lru_cache(maxsize=None)
def edge_fades(doc: str) -> bool:
    """True when the drawing's border is close to white (a flag such as Japan's needs a hairline)."""
    a = np.asarray(_render(doc, 60), dtype=float).min(axis=2)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    light = int((edge > 225).sum())
    return light > 0.25 * len(edge)


def flag(doc: str, ratio: float, x: float, y: float, h: float, title: str, attrs: dict | None = None) -> tuple[str, float]:
    """A flag of height h at (x, y), its official proportions kept: (markup, width)."""
    w = h * ratio
    vb = doc.split('viewBox="', 1)[1].split('"', 1)[0]
    inner = doc.split(">", 1)[1].rsplit("</svg>", 1)[0]
    extra = "".join(f' {k}="{escape(str(v))}"' for k, v in (attrs or {}).items())
    t = escape(title)
    mk = (f'<svg{extra} x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" viewBox="{vb}" '
          f'preserveAspectRatio="none" overflow="hidden" role="img" aria-label="{t}"><title>{t}</title>{inner}</svg>')
    if edge_fades(doc):
        mk += (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="{HAIRLINE}" '
               f'stroke-width="0.5"/>')
    return mk, w


def digest(doc: str) -> str:
    return hashlib.sha1(doc.encode("utf-8")).hexdigest()[:10]
