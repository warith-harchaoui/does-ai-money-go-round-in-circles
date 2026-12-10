#!/usr/bin/env python3
"""Les logos des acteurs de l'IA, communs à toutes les figures des flux.

Un seul dossier, ``figures/logos/`` : un SVG par acteur, nommé par son
identifiant dans les CSV (``nvidia.svg``, ``tencent.svg``...), et
``SOURCES.csv`` qui donne pour chacun la page source, l'URL du fichier,
l'auteur et la licence ou le statut de marque.

Les fichiers sont relus comme des données non fiables : seules quelques
balises et quelques attributs de dessin passent, aucun script, aucun lien
externe, aucune image incorporée. Les identifiants internes sont préfixés par
l'acteur, pour que deux logos posés dans un même document ne se mêlent pas.

``python3 logos.py nettoie <brut.svg> <id>`` réécrit un fichier téléchargé
sous sa forme propre (``<id>.svg``), cadrée au plus près du dessin.
``python3 logos.py planche`` dessine la planche de contrôle de tous les logos.

Le groupe Musk n'a pas de logo propre : ``musk`` assemble SpaceX en haut,
xAI, X et Tesla en dessous, comme dans la matrice américaine.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape as esc

ICI = Path(__file__).resolve().parent

# Les acteurs qui n'ont pas de logo propre gardent leur nom en texte.
SANS_LOGO = {"japon", "campus", "chine", "etats_unis"}
# Les fichiers nettoyés sont cadrés au plus près du dessin (``nettoie``) :
# aucune marge à corriger ici.
VIEWBOX: dict = {}
MUSK = ["spacex", "xai", "x", "tesla"]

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
    return nom.split("}", 1)[-1]


def _url_sure(valeur: str, prefixe: str) -> str:
    """Rewrite url(#x) to the prefixed id; refuse any other url()."""
    def rep(m):
        cible = m.group(1).strip().strip("'\"")
        if not cible.startswith("#"):
            raise ValueError(f"référence externe refusée : {cible}")
        return f"url(#{prefixe}{cible[1:]})"
    return re.sub(r"url\(([^)]*)\)", rep, valeur)


def _style_sur(style: str, prefixe: str) -> str:
    garde = []
    for decl in style.split(";"):
        if ":" not in decl:
            continue
        k, v = (s.strip() for s in decl.split(":", 1))
        if k in PROPRIETES and "expression" not in v and "javascript" not in v.lower():
            garde.append(f"{k}:{_url_sure(v, prefixe)}")
    return ";".join(garde)


def assainit(brut: str, prefixe: str, viewbox: str | None = None) -> tuple[str, float, str]:
    """Return (viewBox, aspect ratio, safe inner markup) of an untrusted SVG document."""
    assert "<!ENTITY" not in brut, prefixe
    # « currentColor » prendrait la couleur du texte de la page : blanc en mode
    # sombre, sur la pastille blanche. Le logo garde son noir.
    brut = re.sub(r"currentColor", "#000000", brut, flags=re.I)
    racine = ET.fromstring(re.sub(r"<!DOCTYPE[^>]*>", "", brut))
    classes = {}
    for el in racine.iter():
        if _local(el.tag) == "style" and el.text:
            for sel, decls in re.findall(r"\.([\w-]+)\s*\{([^}]*)\}", el.text):
                for s in sel.split(","):
                    classes[s.strip()] = ";".join(x for x in (classes.get(s.strip(), ""), _style_sur(decls, prefixe)) if x)
    ids = {el.get("id"): el for el in racine.iter() if el.get("id")}

    def rendre(el, profondeur=0) -> str:
        tag = _local(el.tag)
        if tag not in BALISES or tag == "style":
            return ""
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
        if tag == "svg":                      # un <svg> imbriqué devient un groupe
            tag = "g"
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
        style = ";".join(s for s in style if s)
        if style:
            attrs.append(f'style="{esc(style, {chr(34): "&quot;"})}"')
        dedans = "".join(rendre(c, profondeur) for c in el)
        return f'<{tag} {" ".join(attrs)}>{dedans}</{tag}>' if attrs else f"<{tag}>{dedans}</{tag}>"

    vb = viewbox or racine.get("viewBox")
    if not vb:
        nombre = lambda s: float(re.match(r"[\d.]+", s).group(0))
        vb = f"0 0 {nombre(racine.get('width'))} {nombre(racine.get('height'))}"
    vb = " ".join(f"{float(v):g}" for v in vb.replace(",", " ").split())
    _, _, vw, vh = (float(v) for v in vb.split())
    st = _style_sur(racine.get("style", ""), prefixe)
    for k in ("fill", "fill-rule", "stroke"):
        if racine.get(k):
            st = ";".join(s for s in (st, f"{k}:{_url_sure(racine.get(k), prefixe)}") if s)
    for c in (racine.get("class") or "").split():
        st = ";".join(s for s in (st, classes.get(c, "")) if s)
    dedans = "".join(rendre(c) for c in racine)
    dedans = f'<g style="{esc(st, {chr(34): "&quot;"})}">{dedans}</g>' if st else dedans
    for interdit in ("<script", "href=", "<image", "<foreignObject", "javascript:", "<text"):
        assert interdit not in dedans, (prefixe, interdit)
    return vb, vw / vh, dedans


_CACHE: dict = {}


def existe(nid: str) -> bool:
    if nid == "musk":
        return all((ICI / f"{n}.svg").exists() for n in MUSK)
    return nid not in SANS_LOGO and ((ICI / f"{nid}.svg").exists() or (ICI / f"{nid}.png").exists())


def bitmap(nid: str) -> bool:
    """True when the actor's logo is a bitmap (last resort: no reliable SVG exists)."""
    return not (ICI / f"{nid}.svg").exists() and (ICI / f"{nid}.png").exists()


def _logo_bitmap(nid: str) -> tuple[str, float, str]:
    """A PNG logo, embedded as a data URI: the only <image> a logo may carry."""
    import base64
    from PIL import Image
    chemin = ICI / f"{nid}.png"
    w, h = Image.open(chemin).size
    b64 = base64.b64encode(chemin.read_bytes()).decode("ascii")
    return f"0 0 {w} {h}", w / h, f'<image width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'


def logo(nid: str) -> tuple[str, float, str]:
    """(viewBox, width/height, inner markup) of an actor's logo, ids prefixed by the actor."""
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
    """SpaceX's wordmark on top, xAI, X and Tesla below, in one 100-wide box."""
    W = 100.0
    vb, r, d = logo("spacex")
    h1 = min(W / r, 16.0)
    w1 = h1 * r
    # Chaque marque du groupe porte son propre data-marque : le <svg> imbriqué
    # dans celui de « musk » reste reconnu comme un logo par la garde de
    # charte, qui l'ignore (décision de Warith du 2026-11-21 : les logos
    # gardent les couleurs de leur marque, à l'impression comme sur le site).
    parts = [f'<svg data-marque="spacex" x="{(W - w1) / 2:.2f}" y="0" width="{w1:.2f}" height="{h1:.2f}" viewBox="{vb}" '
             f'preserveAspectRatio="xMidYMid meet" overflow="hidden">{d}</svg>']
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
    """The (w, h) of the logo fitted in a box, its proportions kept."""
    _, ratio, _ = logo(nid)
    h = min(hmax, wmax / ratio)
    return h * ratio, h


def pose(nid: str, x: float, y: float, w: float, h: float, aria: str | None = None, classe: str = "") -> str:
    """The logo as a nested <svg> filling the box (x, y, w, h), proportions kept."""
    vb, _, dedans = logo(nid)
    a11y = (f' role="img" aria-label="{esc(aria, {chr(34): "&quot;"})}"' if aria else ' aria-hidden="true"')
    cl = f' class="{classe}"' if classe else ""
    return (f'<svg data-marque="{nid}"{cl} x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'viewBox="{vb}" preserveAspectRatio="xMidYMid meet" overflow="hidden"{a11y}>{dedans}</svg>')


def autonome(nid: str, hauteur: float = 28.0, aria: str | None = None) -> str:
    """A standalone inline <svg> of the logo, for an HTML page (the actor's card)."""
    vb, ratio, dedans = logo(nid)
    a11y = f' role="img" aria-label="{esc(aria, {chr(34): "&quot;"})}"' if aria else ' aria-hidden="true"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" data-marque="{nid}" width="{hauteur * ratio:.1f}" '
            f'height="{hauteur:.1f}" viewBox="{vb}" preserveAspectRatio="xMidYMid meet"{a11y}>{dedans}</svg>')


# --------------------------------------------------------------------------
# Protection des logos contre les passes de palette et d'échelle.
# --------------------------------------------------------------------------


def _bloc_marques(doc: str):
    """Yield (start, end) of every top-level data-marque <svg>, nested <svg> included."""
    i = 0
    while True:
        m = re.search(r'<svg\b[^>]*\bdata-marque="', doc[i:])
        if not m:
            return
        d = i + m.start()
        prof, j = 0, d
        for t in re.finditer(r'<svg\b|</svg>', doc[d:]):
            prof += 1 if t.group(0) == "<svg" else -1
            if prof == 0:
                j = d + t.end()
                break
        yield d, j
        i = j


def protege(doc: str) -> tuple[str, list[str]]:
    """Replace every logo with a placeholder comment; returns (doc, logos)."""
    morceaux, garde, i = [], [], 0
    for d, f in list(_bloc_marques(doc)):
        morceaux.append(doc[i:d])
        morceaux.append(f"<!--MARQUE{len(garde)}-->")
        garde.append(doc[d:f])
        i = f
    morceaux.append(doc[i:])
    return "".join(morceaux), garde


def restaure(doc: str, garde: list[str]) -> str:
    return re.sub(r"<!--MARQUE(\d+)-->", lambda m: garde[int(m.group(1))], doc)


# --------------------------------------------------------------------------
# Nettoyage d'un fichier téléchargé, et cadrage au plus près du dessin.
# --------------------------------------------------------------------------
def cadre_serre(chemin: Path, vb: str) -> str:
    """The viewBox cropped to the drawn pixels (rendered by rsvg-convert)."""
    from PIL import Image
    x0, y0, vw, vh = (float(v) for v in vb.split())
    tmp = chemin.with_suffix(".cadre.png")
    larg_px = 1200
    subprocess.run(["rsvg-convert", "-w", str(larg_px), "-o", str(tmp), str(chemin)], check=True)
    im = Image.open(tmp).convert("RGBA")
    tmp.unlink()
    boite = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if not boite:
        return vb
    kx, ky = vw / im.width, vh / im.height
    a, b, c, d = boite
    m = 0.01 * max(vw, vh)
    nx0, ny0 = x0 + a * kx - m, y0 + b * ky - m
    return f"{nx0:g} {ny0:g} {(c - a) * kx + 2 * m:g} {(d - b) * ky + 2 * m:g}"


def nettoie(brut_chemin: Path, nid: str, viewbox: str | None = None) -> Path:
    """Write figures/logos/<nid>.svg: the safe, cropped, standalone form of a raw SVG."""
    brut = brut_chemin.read_text(encoding="utf-8")
    vb, _, dedans = assainit(brut, "", viewbox)
    sortie = ICI / f"{nid}.svg"
    tete = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">'
    sortie.write_text(tete.format(vb=vb) + dedans + "</svg>\n", encoding="utf-8")
    serre = cadre_serre(sortie, vb)
    sortie.write_text(tete.format(vb=serre) + dedans + "</svg>\n", encoding="utf-8")
    _CACHE.pop(nid, None)
    return sortie


def nettoie_png(brut_chemin: Path, nid: str) -> Path:
    """Write figures/logos/<nid>.png: the bitmap re-encoded by PIL (no metadata), cropped to its drawing."""
    from PIL import Image
    im = Image.open(brut_chemin).convert("RGBA")
    fond = Image.new("RGBA", im.size, (255, 255, 255, 0))
    alpha = im.getchannel("A")
    if alpha.getextrema()[0] == 255:            # pas de transparence : le blanc est le fond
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
    with open(ICI / "SOURCES.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def planche(sortie: Path) -> None:
    """A contact sheet: every logo in a fixed box, its id under it, to eyeball."""
    ids = sorted({p.stem for p in list(ICI.glob("*.svg")) + list(ICI.glob("*.png"))
                  if not p.stem.startswith("planche")}) + ["musk"]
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


if __name__ == "__main__":
    if sys.argv[1:2] == ["nettoie_png"]:
        print(nettoie_png(Path(sys.argv[2]), sys.argv[3]))
    elif sys.argv[1:2] == ["nettoie"]:
        print(nettoie(Path(sys.argv[2]), sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None))
    elif sys.argv[1:2] == ["planche"]:
        dest = Path(sys.argv[2]) if len(sys.argv) > 2 else ICI / "planche.svg"
        planche(dest)
        print(dest)
