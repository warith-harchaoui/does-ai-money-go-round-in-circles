#!/usr/bin/env python3
"""The logos of the AI players, shared by every figure of the flows.

One folder, ``data/logos/``: one SVG per player, named after its
identifier in the CSV files (``nvidia.svg``, ``tencent.svg``...), and
``SOURCES.csv``, which gives for each one the source page, the file's URL,
the author and the license or trademark status.

The files are read back as untrusted data: only a few tags and a few drawing
attributes get through, with no script, no external link and no embedded
image. Internal ids are prefixed with the player's identifier, so that two
logos placed in the same document never mix.

``python3 tools/logos.py nettoie <brut.svg> <id>`` rewrites a downloaded file
into its clean form (``<id>.svg``), cropped tight around the drawing.
``python3 tools/logos.py nettoie_png <brut.png> <id>`` does the same for a bitmap.
``python3 tools/logos.py planche`` draws the contact sheet of all the logos.

The Musk group has no logo of its own: ``musk`` puts SpaceX on top, with
xAI, X and Tesla below, as in the US matrix.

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

import csv
import re
import shlex
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape as esc

import os_helper as osh

# The folder of this file, which holds the logos and SOURCES.csv.
# the logo files: this script lives in tools/, the files in data/logos/
ICI = Path(__file__).resolve().parents[1] / "data" / "logos"

# The players with no logo of their own keep their name as text.
SANS_LOGO = {"japon", "campus", "chine", "etats_unis"}
# Cleaned files are cropped tight around the drawing (``nettoie``):
# no margin to correct here.
VIEWBOX: dict = {}
# The companies of the Musk group, in drawing order: SpaceX on top, the other three below.
MUSK = ["spacex", "xai", "x", "tesla"]

# Allow-lists for untrusted SVG: the tags kept (drawing, grouping, gradients, clipping and masking only; no
# script, image, link or text), the attributes kept on them, and the CSS properties kept in styles.
BALISES = {"svg", "g", "path", "rect", "circle", "ellipse", "polygon", "polyline",
           "line", "defs", "linearGradient", "radialGradient", "stop", "use", "style",
           "clipPath", "mask"}
ATTRIBUTS = {"d", "fill", "stroke", "stroke-width", "stroke-linejoin", "stroke-linecap",
             "stroke-miterlimit", "fill-rule", "clip-rule", "opacity", "fill-opacity",
             "stroke-opacity", "transform", "x", "y", "width", "height", "rx", "ry", "cx", "cy",
             "r", "fx", "fy", "points", "x1", "y1", "x2", "y2", "offset", "stop-color",
             "stop-opacity", "gradientUnits", "gradientTransform", "spreadMethod", "id", "class",
             "style", "clip-path", "mask", "clipPathUnits", "maskUnits", "maskContentUnits",
             "stroke-dasharray", "viewBox"}
PROPRIETES = {"fill", "fill-rule", "clip-rule", "fill-opacity", "stroke", "stroke-width",
              "stroke-linejoin", "stroke-linecap", "stroke-miterlimit", "opacity",
              "stop-color", "stop-opacity", "stroke-opacity", "clip-path", "mask",
              "stroke-dasharray", "display"}


def _local(nom: str) -> str:
    """Strip the XML namespace from a tag or attribute name.

    Parameters
    ----------
    nom : str
        A name as ElementTree gives it, such as ``{http://www.w3.org/2000/svg}path``.

    Returns
    -------
    str
        The local name, such as ``path``.
    """
    return nom.split("}", 1)[-1]


def _url_sure(valeur: str, prefixe: str) -> str:
    """Rewrite url(#x) to the prefixed id; refuse any other url().

    Parameters
    ----------
    valeur : str
        An attribute or CSS value that holds zero or more ``url(...)``.
    prefixe : str
        Prefix added to every internal id (the player's identifier followed by ``-``).

    Returns
    -------
    str
        The value with every ``url(#x)`` turned into ``url(#<prefixe>x)``.

    Raises
    ------
    ValueError
        When a ``url(...)`` points anywhere but to an id of the same document.
    """
    def rep(m):
        """Return the prefixed ``url(#...)`` for one match.

        Parameters
        ----------
        m : re.Match
            A match of ``url(...)``, its target in group 1.

        Returns
        -------
        str
            ``url(#<prefixe><id>)``.

        Raises
        ------
        ValueError
            When the target does not start with ``#`` (an external reference).
        """
        cible = m.group(1).strip().strip("'\"")
        if not cible.startswith("#"):
            raise ValueError(f"référence externe refusée : {cible}")
        return f"url(#{prefixe}{cible[1:]})"
    return re.sub(r"url\(([^)]*)\)", rep, valeur)


def _style_sur(style: str, prefixe: str) -> str:
    """Keep only the safe declarations of an inline CSS style.

    A declaration passes when its property is in ``PROPRIETES`` and its value holds neither ``expression`` nor
    ``javascript``; its ``url(#x)`` references are prefixed.

    Parameters
    ----------
    style : str
        CSS declarations separated by ``;``, as in a ``style`` attribute or a class rule.
    prefixe : str
        Prefix added to every internal id.

    Returns
    -------
    str
        The kept declarations, joined by ``;``.

    Raises
    ------
    ValueError
        When a kept value holds a ``url(...)`` that points outside the document.
    """
    garde = []
    for decl in style.split(";"):
        if ":" not in decl:
            continue
        k, v = (s.strip() for s in decl.split(":", 1))
        if k in PROPRIETES and "expression" not in v and "javascript" not in v.lower():
            garde.append(f"{k}:{_url_sure(v, prefixe)}")
    return ";".join(garde)


def assainit(brut: str, prefixe: str, viewbox: str | None = None) -> tuple[str, float, str]:
    """Return (viewBox, aspect ratio, safe inner markup) of an untrusted SVG document.

    ``currentColor`` is replaced by black, class rules are inlined as styles, ``<use>`` references are copied in
    place (up to four levels deep), nested ``<svg>`` become groups, and every tag or attribute outside ``BALISES``
    and ``ATTRIBUTS`` is dropped.

    Parameters
    ----------
    brut : str
        The SVG document, as read from the file.
    prefixe : str
        Prefix added to every internal id, so that two logos in one document never mix.
    viewbox : str or None, optional
        A viewBox that overrides the document's own. Default is None: the document's viewBox, or else
        ``0 0 width height`` read from its size.

    Returns
    -------
    tuple of (str, float, str)
        The viewBox, the width over height ratio, and the safe inner markup.

    Raises
    ------
    ValueError
        When the document declares an entity, when the cleaned markup still holds a script, a link, an image,
        a foreignObject, ``javascript:`` or text, or when a ``url(...)`` points outside the document.
    xml.etree.ElementTree.ParseError
        When the document is not well-formed XML.
    """
    # Entity declarations are refused outright: they could expand into huge or external content. A real raise,
    # not an assert, so the guard still holds when Python runs with -O.
    if "<!ENTITY" in brut:
        raise ValueError(f"{prefixe}: entity declaration refused")
    # currentColor would take the color of the page's text: white in dark
    # mode, on the white badge. The logo keeps its black.
    brut = re.sub(r"currentColor", "#000000", brut, flags=re.IGNORECASE)
    # The DOCTYPE is dropped before parsing; ElementTree then reads the document.
    racine = ET.fromstring(re.sub(r"<!DOCTYPE[^>]*>", "", brut))
    # Class rules of every <style> block, cleaned, keyed by class name; a rule for several classes
    # (".a, .b { ... }") is given to each of them, and rules for the same class add up.
    classes = {}
    for el in racine.iter():
        if _local(el.tag) == "style" and el.text:
            for sel, decls in re.findall(r"\.([\w-]+)\s*\{([^}]*)\}", el.text):
                for s in sel.split(","):
                    classes[s.strip()] = ";".join(x for x in (classes.get(s.strip(), ""), _style_sur(decls, prefixe)) if x)
    # Every element with an id, so that each <use href="#id"> resolves to a copy of its target.
    ids = {el.get("id"): el for el in racine.iter() if el.get("id")}

    def rendre(el, profondeur=0) -> str:
        """Return the safe markup of one element and its children.

        Parameters
        ----------
        el : xml.etree.ElementTree.Element
            The element to render.
        profondeur : int, optional
            How many ``<use>`` references have been followed to reach this element. Default is 0; past 4 a
            ``<use>`` renders as nothing.

        Returns
        -------
        str
            The element's markup, or an empty string when its tag is not allowed (``<style>`` included).
        """
        tag = _local(el.tag)
        if tag not in BALISES or tag == "style":
            return ""
        # A <use> is replaced by a copy of its target, shifted by its x and y. Only a reference to an id of
        # this document is followed, and at most 4 levels deep, so a loop of references cannot run forever.
        if tag == "use":
            ref = next((v for k, v in el.attrib.items() if _local(k) == "href"), "")
            if not (ref.startswith("#") and ref[1:] in ids) or profondeur >= 4:
                return ""
            tr = el.get("transform", "")
            dx, dy = el.get("x", "0"), el.get("y", "0")
            tr = f'{tr} translate({float(dx)},{float(dy)})'.strip()
            copie = ET.fromstring(ET.tostring(ids[ref[1:]]))
            copie.attrib.pop("id", None)
            return f'<g transform="{esc(tr)}">{rendre(copie, profondeur + 1)}</g>'
        if tag == "svg":                      # a nested <svg> becomes a group
            tag = "g"
        # Filter the attributes: class rules are folded into the style, event handlers (on*) and unknown
        # attributes are dropped, a group loses the sizing attributes of the <svg> it replaces, ids get the
        # prefix, and every url() is checked and prefixed.
        attrs, style = [], []
        for k, v in el.attrib.items():
            k = _local(k)
            if k == "class":
                style += [classes.get(c, "") for c in v.split()]
                continue
            if k not in ATTRIBUTS or k.startswith("on") or (tag == "g" and k in ("viewBox", "width", "height", "x", "y")):
                continue
            if k == "id":
                v = prefixe + v
            elif k == "style":
                style.append(_style_sur(v, prefixe))
                continue
            else:
                v = _url_sure(v, prefixe)
            attrs.append(f'{k}="{esc(v, {chr(34): "&quot;"})}"')
        # The collected style declarations go into a single style attribute, quotes escaped.
        style = ";".join(s for s in style if s)
        if style:
            attrs.append(f'style="{esc(style, {chr(34): "&quot;"})}"')
        dedans = "".join(rendre(c, profondeur) for c in el)
        return f'<{tag} {" ".join(attrs)}>{dedans}</{tag}>' if attrs else f"<{tag}>{dedans}</{tag}>"

    # The viewBox: the one given, or the document's own, or else 0 0 width height read from the root's size
    # (units such as "px" dropped). It is then normalized to four numbers separated by spaces.
    vb = viewbox or racine.get("viewBox")
    if not vb:
        nombre = lambda s: float(re.match(r"[\d.]+", s).group(0))
        vb = f"0 0 {nombre(racine.get('width'))} {nombre(racine.get('height'))}"
    vb = " ".join(f"{float(v):g}" for v in vb.replace(",", " ").split())
    _, _, vw, vh = (float(v) for v in vb.split())
    # The root's own style, fill, fill-rule, stroke and classes would be lost with the root itself: they move to
    # a wrapping group.
    st = _style_sur(racine.get("style", ""), prefixe)
    for k in ("fill", "fill-rule", "stroke"):
        if racine.get(k):
            st = ";".join(s for s in (st, f"{k}:{_url_sure(racine.get(k), prefixe)}") if s)
    for c in (racine.get("class") or "").split():
        st = ";".join(s for s in (st, classes.get(c, "")) if s)
    dedans = "".join(rendre(c) for c in racine)
    dedans = f'<g style="{esc(st, {chr(34): "&quot;"})}">{dedans}</g>' if st else dedans
    # Last guard: the cleaning has removed every one of these strings, or the logo is refused.
    for interdit in ("<script", "href=", "<image", "<foreignObject", "javascript:", "<text"):
        if interdit in dedans:
            raise ValueError(f"{prefixe}: {interdit} left after cleaning")
    return vb, vw / vh, dedans


# Logos already read and cleaned, keyed by player id; nettoie and nettoie_png drop the entry they rewrite.
_CACHE: dict = {}


def existe(nid: str) -> bool:
    """Tell whether a player has a logo.

    Parameters
    ----------
    nid : str
        Identifier of the player, as in the CSV files.

    Returns
    -------
    bool
        True when ``<nid>.svg`` or ``<nid>.png`` exists and the player is not in ``SANS_LOGO``; for ``musk``,
        True when the SVG of every company of the group exists.
    """
    if nid == "musk":
        return all(osh.file_exists(ICI / f"{n}.svg") for n in MUSK)
    return nid not in SANS_LOGO and (osh.file_exists(ICI / f"{nid}.svg") or osh.file_exists(ICI / f"{nid}.png"))


def bitmap(nid: str) -> bool:
    """Tell whether the player's logo is a bitmap (last resort: no reliable SVG exists).

    Parameters
    ----------
    nid : str
        Identifier of the player.

    Returns
    -------
    bool
        True when ``<nid>.png`` exists and ``<nid>.svg`` does not.
    """
    return not osh.file_exists(ICI / f"{nid}.svg") and osh.file_exists(ICI / f"{nid}.png")


def _logo_bitmap(nid: str) -> tuple[str, float, str]:
    """Return a PNG logo embedded as a data URI, the only <image> a logo is allowed to carry.

    Parameters
    ----------
    nid : str
        Identifier of the player; the file read is ``<nid>.png``.

    Returns
    -------
    tuple of (str, float, str)
        The viewBox (the image's pixel size), the width over height ratio, and the ``<image>`` markup.
    """
    # Imported here so that the SVG-only paths need neither module.
    import base64

    from PIL import Image
    chemin = ICI / f"{nid}.png"
    w, h = Image.open(chemin).size
    b64 = base64.b64encode(chemin.read_bytes()).decode("ascii")
    return f"0 0 {w} {h}", w / h, f'<image width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'


def logo(nid: str) -> tuple[str, float, str]:
    """Return (viewBox, width/height, inner markup) of a player's logo, ids prefixed by the player.

    Results are cached. ``musk`` is assembled from the group's logos, a PNG is embedded when no SVG exists, and an
    SVG is cleaned by ``assainit`` with the prefix ``<nid>-``.

    Parameters
    ----------
    nid : str
        Identifier of the player.

    Returns
    -------
    tuple of (str, float, str)
        The viewBox, the width over height ratio, and the inner markup.
    """
    if nid in _CACHE:
        return _CACHE[nid]
    if nid == "musk":
        res = _groupe_musk()
    elif bitmap(nid):
        res = _logo_bitmap(nid)
    else:
        brut = (ICI / f"{nid}.svg").read_text(encoding="utf-8")
        res = assainit(brut, f"{nid}-", VIEWBOX.get(nid))
    _CACHE[nid] = res
    return res


def _groupe_musk() -> tuple[str, float, str]:
    """Assemble the Musk group's logo: SpaceX's wordmark on top, xAI, X and Tesla below, in one 100-wide box.

    Each brand keeps its own ``data-marque``, so the nested ``<svg>`` stays recognized as a logo.

    Returns
    -------
    tuple of (str, float, str)
        The viewBox, the width over height ratio, and the inner markup.
    """
    W = 100.0
    # SpaceX's wordmark: full width, but at most 16 units high, centered.
    vb, r, d = logo("spacex")
    h1 = min(W / r, 16.0)
    w1 = h1 * r
    # Each brand of the group carries its own data-marque: the <svg> nested
    # in the "musk" one stays recognized as a logo by the style-guide guard,
    # which leaves it alone (Warith's decision of 2026-11-21: logos keep
    # their brand colors, in print as on the site).
    parts = [(f'<svg data-marque="spacex" x="{(W - w1) / 2:.2f}" y="0" width="{w1:.2f}" height="{h1:.2f}" viewBox="{vb}" '
             f'preserveAspectRatio="xMidYMid meet" overflow="hidden">{d}</svg>')]
    # The row below: xAI, X and Tesla, each 22 units high, 12 units apart, the row centered, 7 units under
    # the wordmark.
    hs, gap = 22.0, 12.0
    ws = [hs * logo(n)[1] for n in MUSK[1:]]
    x = (W - sum(ws) - gap * (len(ws) - 1)) / 2
    y = h1 + 7
    for n, w in zip(MUSK[1:], ws):
        vb_n, _, d_n = logo(n)
        parts.append(f'<svg data-marque="{n}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{hs:.2f}" viewBox="{vb_n}" '
                     f'preserveAspectRatio="xMidYMid meet" overflow="hidden">{d_n}</svg>')
        x += w + gap
    H = y + hs
    return f"0 0 {W:g} {H:.2f}", W / H, "".join(parts)


def taille(nid: str, hmax: float, wmax: float) -> tuple[float, float]:
    """Return the (w, h) of the logo fitted in a box, its proportions kept.

    Parameters
    ----------
    nid : str
        Identifier of the player.
    hmax : float
        Height of the box.
    wmax : float
        Width of the box.

    Returns
    -------
    tuple of (float, float)
        The width and the height of the fitted logo.
    """
    _, ratio, _ = logo(nid)
    # The full height, unless the width would then exceed wmax.
    h = min(hmax, wmax / ratio)
    return h * ratio, h


def pose(nid: str, x: float, y: float, w: float, h: float, aria: str | None = None, classe: str = "") -> str:
    """Return the logo as a nested <svg> filling the box (x, y, w, h), proportions kept.

    Parameters
    ----------
    nid : str
        Identifier of the player.
    x : float
        Left edge of the box.
    y : float
        Top edge of the box.
    w : float
        Width of the box.
    h : float
        Height of the box.
    aria : str or None, optional
        Accessible name of the logo. Default is None, which hides the logo from screen readers.
    classe : str, optional
        CSS class of the ``<svg>``. Default is ``""``, no class.

    Returns
    -------
    str
        The ``<svg data-marque="<nid>">`` markup.
    """
    vb, _, dedans = logo(nid)
    # A named logo is announced as an image; an unnamed one is hidden from screen readers.
    a11y = (f' role="img" aria-label="{esc(aria, {chr(34): "&quot;"})}"' if aria else ' aria-hidden="true"')
    cl = f' class="{classe}"' if classe else ""
    return (f'<svg data-marque="{nid}"{cl} x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'viewBox="{vb}" preserveAspectRatio="xMidYMid meet" overflow="hidden"{a11y}>{dedans}</svg>')


def autonome(nid: str, hauteur: float = 28.0, aria: str | None = None) -> str:
    """Return a standalone inline <svg> of the logo, for an HTML page (the player's card).

    Parameters
    ----------
    nid : str
        Identifier of the player.
    hauteur : float, optional
        Height of the logo; its width follows from its proportions. Default is 28.0.
    aria : str or None, optional
        Accessible name of the logo. Default is None, which hides the logo from screen readers.

    Returns
    -------
    str
        The ``<svg>`` markup, with its own ``xmlns``.
    """
    vb, ratio, dedans = logo(nid)
    a11y = f' role="img" aria-label="{esc(aria, {chr(34): "&quot;"})}"' if aria else ' aria-hidden="true"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" data-marque="{nid}" width="{hauteur * ratio:.1f}" '
            f'height="{hauteur:.1f}" viewBox="{vb}" preserveAspectRatio="xMidYMid meet"{a11y}>{dedans}</svg>')


# --------------------------------------------------------------------------
# Shielding the logos from the palette and scale passes.
# --------------------------------------------------------------------------


def _bloc_marques(doc: str):
    """Yield (start, end) of every top-level data-marque <svg>, nested <svg> included.

    Parameters
    ----------
    doc : str
        An SVG or HTML document.

    Yields
    ------
    tuple of (int, int)
        Start and end offsets of each logo block in ``doc``, its closing ``</svg>`` included.

    Raises
    ------
    ValueError
        When a logo block has no matching ``</svg>``.
    """
    i = 0
    while True:
        m = re.search(r'<svg\b[^>]*\bdata-marque="', doc[i:])
        if not m:
            return
        d = i + m.start()
        # Walk the <svg> openings and closings from the logo's start, counting the depth, until the one that
        # closes the logo.
        prof, j = 0, None
        for t in re.finditer(r'<svg\b|</svg>', doc[d:]):
            prof += 1 if t.group(0) == "<svg" else -1
            if prof == 0:
                j = d + t.end()
                break
        # Without a matching close the search would restart at d and find the same logo forever.
        if j is None:
            raise ValueError(f"unclosed logo <svg> at offset {d}")
        yield d, j
        # Resume the search after this block, so the logos nested in it are not reported again.
        i = j


def protege(doc: str) -> tuple[str, list[str]]:
    """Replace every logo with a placeholder comment, to shield it from palette and scale passes.

    Parameters
    ----------
    doc : str
        An SVG or HTML document.

    Returns
    -------
    tuple of (str, list of str)
        The document with ``<!--MARQUE<n>-->`` in place of each logo, and the logos removed, in order.
    """
    # Pieces of the document between the logos, and the logos themselves, numbered in order.
    morceaux, garde, i = [], [], 0
    for d, f in list(_bloc_marques(doc)):
        morceaux.append(doc[i:d])
        morceaux.append(f"<!--MARQUE{len(garde)}-->")
        garde.append(doc[d:f])
        i = f
    morceaux.append(doc[i:])
    return "".join(morceaux), garde


def restaure(doc: str, garde: list[str]) -> str:
    """Put back the logos that ``protege`` replaced with placeholder comments.

    Parameters
    ----------
    doc : str
        A document holding ``<!--MARQUE<n>-->`` placeholders.
    garde : list of str
        The logos returned by ``protege``, in order.

    Returns
    -------
    str
        The document with each placeholder replaced by its logo.
    """
    return re.sub(r"<!--MARQUE(\d+)-->", lambda m: garde[int(m.group(1))], doc)


# --------------------------------------------------------------------------
# Cleaning a downloaded file, and cropping it tight around the drawing.
# --------------------------------------------------------------------------
def cadre_serre(chemin: Path, vb: str) -> str:
    """Return the viewBox cropped to the drawn pixels (rendered by rsvg-convert).

    The SVG is rendered 1200 pixels wide into a temporary PNG beside it, which is deleted afterwards. Pixels with
    an alpha above 8 count as drawn, and a margin of 1% of the larger side is kept around them.

    Parameters
    ----------
    chemin : pathlib.Path
        The SVG file to render.
    vb : str
        Its current viewBox, ``"x y width height"``.

    Returns
    -------
    str
        The cropped viewBox, or ``vb`` unchanged when nothing is drawn.

    Raises
    ------
    AssertionError
        When rsvg-convert fails (``osh.system`` checks its exit code).
    """
    from PIL import Image
    x0, y0, vw, vh = (float(v) for v in vb.split())
    # Render to a temporary PNG, 1200 pixels wide: enough detail for a 1% margin.
    larg_px = 1200
    with osh.temporary_filename(suffix=".png") as tmp:
        osh.system(shlex.join(["rsvg-convert", "-w", str(larg_px), "-o", tmp, str(chemin)]))
        im = Image.open(tmp).convert("RGBA")
    # Bounding box of the pixels with an alpha above 8 (fainter ones count as empty).
    boite = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if not boite:
        return vb
    # Pixels back to viewBox units, plus a margin of 1% of the larger side all around.
    kx, ky = vw / im.width, vh / im.height
    a, b, c, d = boite
    m = 0.01 * max(vw, vh)
    nx0, ny0 = x0 + a * kx - m, y0 + b * ky - m
    return f"{nx0:g} {ny0:g} {(c - a) * kx + 2 * m:g} {(d - b) * ky + 2 * m:g}"


def nettoie(brut_chemin: Path, nid: str, viewbox: str | None = None) -> Path:
    """Write data/logos/<nid>.svg: the safe, cropped, standalone form of a raw SVG.

    Parameters
    ----------
    brut_chemin : pathlib.Path
        The downloaded SVG file.
    nid : str
        Identifier of the player, which names the output file.
    viewbox : str or None, optional
        A viewBox that overrides the file's own. Default is None.

    Returns
    -------
    pathlib.Path
        The path of the file written.

    Raises
    ------
    ValueError
        When the raw file declares an entity, keeps forbidden markup after cleaning, or holds a ``url(...)``
        pointing outside the document.
    AssertionError
        When rsvg-convert fails (``osh.system`` checks its exit code) during the cropping.
    """
    brut = brut_chemin.read_text(encoding="utf-8")
    vb, _, dedans = assainit(brut, "", viewbox)
    sortie = ICI / f"{nid}.svg"
    # Write the clean file once with its own viewBox, render it to find the drawn area, then write it again
    # with the cropped viewBox.
    tete = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
    sortie.write_text(tete.format(vb=vb) + dedans + "</svg>\n", encoding="utf-8")
    serre = cadre_serre(sortie, vb)
    sortie.write_text(tete.format(vb=serre) + dedans + "</svg>\n", encoding="utf-8")
    _CACHE.pop(nid, None)
    return sortie


def nettoie_png(brut_chemin: Path, nid: str) -> Path:
    """Write data/logos/<nid>.png: the bitmap re-encoded by PIL (no metadata), cropped to its drawing.

    When the image has no transparency, white is taken as the background and pixels darker than 245 count as
    drawn; otherwise pixels with an alpha above 8 do.

    Parameters
    ----------
    brut_chemin : pathlib.Path
        The downloaded image file.
    nid : str
        Identifier of the player, which names the output file.

    Returns
    -------
    pathlib.Path
        The path of the file written.
    """
    from PIL import Image
    im = Image.open(brut_chemin).convert("RGBA")
    # A fully transparent background; compositing the image on it re-encodes the pixels and drops the metadata.
    fond = Image.new("RGBA", im.size, (255, 255, 255, 0))
    alpha = im.getchannel("A")
    if alpha.getextrema()[0] == 255:            # no transparency: white is the background
        gris = im.convert("L").point(lambda v: 255 if v < 245 else 0)
        boite = gris.getbbox()
    else:
        boite = alpha.point(lambda a: 255 if a > 8 else 0).getbbox()
    im = im.crop(boite) if boite else im
    sortie = ICI / f"{nid}.png"
    Image.alpha_composite(fond.crop((0, 0) + im.size), im).save(sortie, optimize=True)
    _CACHE.pop(nid, None)
    return sortie


def sources() -> list[dict]:
    """Read ``SOURCES.csv``: for each logo, its source page, file URL, author and license or trademark status.

    Returns
    -------
    list of dict
        One dict per row, keyed by the CSV header.
    """
    with open(ICI / "SOURCES.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def planche(sortie: Path) -> None:
    """Write a contact sheet: every logo in a fixed box, its id under it, to eyeball.

    The sheet holds every SVG and PNG of the folder (except the sheets themselves) plus ``musk``, six per row.

    Parameters
    ----------
    sortie : pathlib.Path
        The SVG file to write.
    """
    # Every logo file of the folder (an id with both an SVG and a PNG counts once), the sheets themselves
    # excluded, plus the assembled Musk group.
    ids = sorted({Path(p).stem for ext in ("*.svg", "*.png") for p in osh.recursive_glob(ICI, ext)
                  if not Path(p).stem.startswith("planche")}) + ["musk"]
    # Six cells per row, each 120 by 70: the logo fitted in 34 by 104 near the top, its id under it.
    col, bw, bh = 6, 120, 70
    out = []
    for k, nid in enumerate(ids):
        x, y = (k % col) * bw, (k // col) * bh
        w, h = taille(nid, 34, bw - 16)
        out.append(f'<rect x="{x + 2}" y="{y + 2}" width="{bw - 4}" height="{bh - 4}" fill="#FFFFFF" stroke="#D4D2D2"/>')
        out.append(pose(nid, x + (bw - w) / 2, y + 8 + (34 - h) / 2, w, h))
        out.append(f'<text x="{x + bw / 2}" y="{y + bh - 10}" font-size="10" text-anchor="middle" '
                   f'font-family="Georgia">{nid}</text>')
    H = ((len(ids) + col - 1) // col) * bh
    sortie.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{col * bw}" height="{H}" '
                      f'viewBox="0 0 {col * bw} {H}"><rect width="100%" height="100%" fill="#F0F0F0"/>'
                      + "".join(out) + "</svg>\n", encoding="utf-8")


# Command line: nettoie_png <raw.png> <id>, nettoie <raw.svg> <id> [viewBox], or planche [output.svg]. Each
# command prints the path it wrote; any other first word does nothing.
if __name__ == "__main__":
    sys.path.insert(0, str(ICI.parents[1] / "src"))
    from csai.conventions import init_logging
    init_logging()
    if sys.argv[1:2] == ["nettoie_png"]:
        osh.info(str(nettoie_png(Path(sys.argv[2]), sys.argv[3])))
    elif sys.argv[1:2] == ["nettoie"]:
        osh.info(str(nettoie(Path(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)))
    elif sys.argv[1:2] == ["planche"]:
        dest = Path(sys.argv[2]) if len(sys.argv) > 2 else ICI / "planche.svg"
        planche(dest)
        osh.info(str(dest))
