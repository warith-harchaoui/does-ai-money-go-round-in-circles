"""Planche de la carte hors texte : qui s'engage envers qui dans l'IA, à l'échelle du monde.

Critique de Warith du 14 décembre 2026 : sur la planche du livre, les disques montrent les valorisations, si bien que
les plus grandes capitalisations attirent l'œil au détriment des deux laboratoires et des intermédiaires fragiles ;
onze petits loueurs de calcul, dont Lambda et TensorWave, restaient hors de la page. Cette planche reprend le
générateur du livre (~/ai_dangers/figures/graphe_flux_monde/make.py, fonction dessine) sans rien écrire dans le
livre, avec un autre encodage, tout entier lu dans le dépôt does-ai-money-go-round-in-circles :

- l'aire d'un disque suit les engagements d'achat en cours dont l'entreprise est partie, signés ou reçus
  (stock_mid + yearly_mid de chaque achat en cours, compté à la source et à la cible) ;
- le remplissage suit la dépendance aux deux laboratoires, la mesure de la figure 4 de l'étude : engagements d'achat
  en cours reçus d'OpenAI et d'Anthropic, divisés par la valeur de marché des fonds propres (1 ou plus, rouge ;
  de 0,5 à 1, rouge clair ; moins de 0,5, gris) ; les deux laboratoires, qui signent, en bleu clair bordé de bleu.

Usage : python3 scripts/carte_engagements.py            (graine GRAINE, sinon la graine retenue)
        python3 scripts/carte_engagements.py cherche A B (essaie les graines de A à B-1, en parallèle)
"""
import sys

sys.dont_write_bytecode = True   # aucun __pycache__ écrit sous ~/ai_dangers en important le générateur du livre

import csv
import importlib.util
import io
import math
import os
import re
from html import escape
from pathlib import Path

import os_helper as osh

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from depot import DEPOT, FLUX, flux, fr
from pins import source
from svg import BLUE, BLUE_L, RED, RED_L

# le livre au commit figé de pins.py ; LIVRE désigne un autre arbre, pour développer
LIVRE = Path(os.environ["LIVRE"]) if os.environ.get("LIVRE") else source("ai_dangers")
MONDE_MAKE = LIVRE / "figures" / "graphe_flux_monde" / "make.py"
SORTIE = DEPOT / "figures" / "grand_continent" / "carte-engagements-planche.svg"
LABOS = ("openai", "anthropic")
# Recherche du 14/12/2026 (« cherche », défauts du générateur plus disques jointifs) : avec les onze loueurs sur la
# page, aucune graine de 0 à 165 ne place tous les libellés ; avec dix (sans Together AI), aucune propre de 0 à 200 ;
# avec neuf, une seule sur 420 (48), où Broadcom recouvre Amazon ; avec huit, aucune sur 300. Avec six (Lambda,
# TensorWave, Core Scientific, IREN, Hut 8, TeraWulf), les graines 60 et 69 ne laissent aucun défaut ; la 60 met
# les deux laboratoires au centre du haut de la zone USA.
GRAINE = 60
# les loueurs laissés hors de la page : les cinq aux plus petits engagements d'achat en cours
HORS_PAGE = {"together", "vultr", "cipher", "galaxy", "applied_digital"}
SEUILS = (1.0, 0.5)
REFS_AIRE = (100, 500)           # cercles de référence de la clé des aires, en Md$, ceux de la planche du livre

# --- les deux mesures, lues dans le dépôt -----------------------------------------------------------------------
NOEUDS = {r["id"]: r for r in csv.DictReader(io.StringIO((DEPOT / "data" / "nodes.csv").read_text(encoding="utf-8")))}
ACHATS = [(r["source"], r["target"], flux(i)) for i, r in FLUX.items()
          if r["kind"] == "purchase" and r["current"] == "True"]


def engagements():
    """Engagements d'achat en cours dont chaque entreprise est partie, signés ou reçus, en Md$ (0 si aucun)."""
    e = {i: 0.0 for i in NOEUDS}
    for s, c, m in ACHATS:
        e[s] += m
        e[c] += m
    return e


def dependance():
    """Engagements reçus des deux laboratoires ÷ valeur de marché des fonds propres ; None sans valeur publiée."""
    recu = {i: 0.0 for i in NOEUDS}
    for s, c, m in ACHATS:
        if s in LABOS:
            recu[c] += m
    out = {}
    for i, r in NOEUDS.items():
        v = r["value_bn_usd"].strip()
        out[i] = recu[i] / float(v) if v and float(v) > 0 else None
    return out


def classe(i, dep):
    """Classe de remplissage : labo, rouge (≥ 1), rouge clair (0,5 à 1), gris (sous 0,5 ou sans valeur)."""
    if i in LABOS:
        return "labo"
    d = dep[i]
    if d is None:
        return "sans"
    return "rouge" if d >= SEUILS[0] else "rose" if d >= SEUILS[1] else "gris"


# --- le générateur du livre, chargé sans rien écrire dans le livre -------------------------------------------------
def charge_generateur():
    sys.path.insert(0, str(MONDE_MAKE.parent.parent / "graphe_flux_us"))
    spec = importlib.util.spec_from_file_location("carte_monde_engagements", MONDE_MAKE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Les flux du livre renumérotés ou retirés du dépôt depuis (C390, C446 au 19/12/2026) n'ont plus de nature :
    # leur flèche garde le style neutre (parts None), comme une flèche sans identifiant de flux.
    _parts, _F = mod.rz.nm.parts, mod.rz.nm.flux()
    mod.rz.nm.parts = lambda ids, *a, **kw: (
        _parts(ids, *a, **kw) if all(i in _F for i in (ids.split(";") if isinstance(ids, str) else ids) if i) else None)
    eng = engagements()
    # plus aucun carré « sans valorisation » : chaque entreprise a une mesure, 0 garde le rayon minimal du générateur
    mod.rz.lire_valorisations = lambda _chemin: {i: {"id": i, "nom": NOEUDS[i]["label"], "v": eng[i]} for i in NOEUDS}
    # La clé du livre pose ses cercles de référence dans une bande de trois rangées : avec les engagements pour mesure,
    # le cercle de 500 Md$ n'y tient plus (« cercle de référence trop grand »). Le générateur ne dessine donc que le
    # libellé des aires ; post_traite pose les cercles dans la bande agrandie, à l'échelle k_aire du générateur.
    _cle = mod.rz.cle
    mod.rz.cle = lambda lang, x0, y0, W, k_aire, _refs, *a, **kw: _cle(lang, x0, y0, W, k_aire, (), *a, **kw)
    # Tous les logos à poids visuel égal : même plafond que la taille de référence, même dans les grands disques.
    _spec_logo = mod.rz.spec_logo
    mod.rz.spec_logo = lambda *a, **kw: _spec_logo(
        *a, **{**kw, "h_pref": 10.5, "w_pref": 32.0, "h_max": 10.5, "w_max": 32.0})
    return mod


def essai(mod, graine, hors_page=()):
    """Une planche : (svg, défauts, journal, nombre de flèches, scène), ou une exception si un libellé est impossible."""
    if hasattr(mod, "HORS_PAGE"):
        mod.HORS_PAGE.clear()
        mod.HORS_PAGE.update(hors_page)
    journal = []
    svg, defauts, n, _vals, _ids, scene = mod.dessine("fr", journal, graine, "achete:chiffre")
    # un contrôle que le générateur ne fait pas : deux disques qui se touchent (Broadcom sur Amazon, graine 48)
    pos, r = scene["pos"], scene["rayon"]
    ids = list(pos)
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            i, k = ids[a], ids[b]
            if math.dist(pos[i], pos[k]) < r[i] + r[k] + 1.0:
                journal.append(("disques jointifs", i, k))
    return svg, defauts, journal, n, scene


def _cherche(arg):
    graine, hors = arg
    mod = charge_generateur()
    try:
        _svg, d, j, _n, _s = essai(mod, graine, hors)
        return graine, len(d) + len(j), [str(x) for x in d + j][:3]
    except AssertionError as e:
        return graine, None, [str(e)]


# --- post-traitement : remplissage, clés, description --------------------------------------------------------------
TXT = {
    "aire": "Aire : engagements d’achat en cours, signés ou reçus",
    "bloc": "Remplissage :",
    "regle": "engagements reçus des deux laboratoires ÷ valeur de marché des fonds propres",
    "rouge": f"{fr(SEUILS[0], 0)} ou plus", "rose": f"de {fr(SEUILS[1])} à {fr(SEUILS[0], 0)}",
    "gris": f"moins de {fr(SEUILS[1])}",
    "sans": "sans valeur de marché publiée",
    "labo": "signent les engagements : OpenAI, Anthropic",
}
FOND = {"rouge": (RED, RED), "rose": (RED_L, RED), "labo": (BLUE_L, BLUE)}


def post_traite(mod, svg, scene, dep, n):
    rz = mod.rz
    ids = list(scene["pos"])
    cl = {i: classe(i, dep) for i in ids}
    # le rendu du livre pour le site (palette stricte, signes tracés, rôles de police), comme rz.ecrit, sans écrire
    svg = rz.ac.approx_trace(rz.roles_flux.appliquer(rz.tm._palette_stricte(rz.ac._encre_texte(svg))))
    for i in ids:
        if cl[i] not in FOND:
            continue
        x, y = scene["pos"][i]
        fond, bord = FOND[cl[i]]
        motif = re.compile(rf'<circle cx="{x:.2f}" cy="{y:.2f}" r="{scene["rayon"][i]:.2f}" fill="[^"]*" '
                           rf'stroke="[^"]*" stroke-width="[^"]*"/>')
        svg, k = motif.subn(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{scene["rayon"][i]:.2f}" fill="{fond}" '
                            f'stroke="{bord}" stroke-width="{1.0 if cl[i] == "labo" else 0.6}"/>', svg)
        assert k == 1, (i, k)
        if cl[i] == "rouge" and scene["dedans"][i]:
            # le nom écrit dans un disque rouge passe en blanc, avec un halo rouge qui remplace le halo blanc du cadre
            cx, by = scene["etq"][i]["texte"]
            svg, k = re.subn(rf'<text ([^>]*x="{cx:.2f}" y="{by:.2f}"[^>]*) fill="[^"]*"', rf'<text \1 fill="#FFFFFF" '
                             rf'paint-order="stroke" stroke="{RED}" stroke-width="1.6" stroke-linejoin="round"', svg)
            assert k == 1, (i, "nom", k)
    # la clé des aires : le libellé suit la nouvelle mesure ; plus de carré de taille fixe
    svg, k = re.subn(r">Aire : valeur de l’acteur<", f">{TXT['aire']}<", svg)
    assert k == 1
    svg, k = re.subn(r'<rect [^>]*stroke-dasharray="2 1\.2"/>\s*<text [^>]*>taille fixe : sans valorisation</text>', "", svg)
    assert k == 1 and "dasharray=\"2 1.2\"" not in svg
    # la bande de la clé, agrandie : à gauche, sous les flèches, le remplissage ; à droite, les cercles des aires
    m = re.search(r'<svg [^>]*height="([\d.]+)" viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    W, H = float(m.group(2)), float(m.group(3))
    ma = re.search(r'<text [^>]*x="([\d.]+)" y="([\d.]+)"[^>]*>' + re.escape(TXT["aire"]) + "<", svg)
    xa, ya = float(ma.group(1)), float(ma.group(2))
    police = re.search(r'font-family="[^"]*"', ma.group(0)).group(0)   # la police des clés, posée par roles_flux
    texte = lambda *a, **kw: rz.texte(*a, **kw).replace("<text ", f"<text {police} ", 1)
    t = rz.CLE["fr"]
    x0 = 2.0
    x_items = x0 + max(rz.larg(t["bloc_couleur"], rz.ETI, "b"), rz.larg(t["bloc_trait"], rz.ETI, "b"),
                       rz.larg(t["ep"], rz.ETI, "b"), rz.larg(TXT["bloc"], rz.ETI, "b")) + 6
    cle = []
    # les cercles de référence, posés sur une même ligne de base sous le libellé des aires
    k_aire = scene["k_aire"]
    rmax = math.sqrt(max(REFS_AIRE) * k_aire / math.pi)
    # les montants des cercles partagent la ligne de base de la rangée des classes du remplissage
    y_cls = max(H + 6 + 15, ya + 5 + 2 * rmax - 1)
    base = y_cls + 1
    xc = xa
    for v in REFS_AIRE:
        r = math.sqrt(v * k_aire / math.pi)
        cle.append(f'<circle cx="{xc + r:.2f}" cy="{base - r:.2f}" r="{r:.2f}" fill="{rz.FOND_NOEUD}" '
                   f'stroke="{rz.MUET}" stroke-width="0.6"/>')
        mot = rz.valeur_txt(v, "fr")
        cle.append(texte(xc + 2 * r + 3, y_cls, mot))
        xc += 2 * r + 10 + rz.larg(mot, rz.ETI)
    assert xc - 10 <= W, ("cercles de référence trop larges", xc, W)
    # le remplissage : la règle, puis les classes présentes sur la page, puis les deux laboratoires
    y = y_cls - 15
    cle += [texte(x0, y, TXT["bloc"], gras=True), texte(x_items, y, TXT["regle"] + " :")]
    r = 4.2

    def pastille(xx, y, c):
        fond, bord = FOND.get(c, (rz.FOND_NOEUD, rz.MUET))
        cle.append(f'<circle cx="{xx + r:.2f}" cy="{y - 3:.2f}" r="{r:.2f}" fill="{fond}" stroke="{bord}" '
                   f'stroke-width="{1.0 if c == "labo" else 0.6}"/>')
        cle.append(texte(xx + 2 * r + 3, y, TXT[c]))
        return xx + 2 * r + 3 + rz.larg(TXT[c], rz.ETI) + 11

    y += 15
    xx = x_items
    for c in ("rouge", "rose", "gris", "sans"):
        if c in cl.values():
            xx = pastille(xx, y, c)
    assert xx - 11 <= xa - 8, ("clé du remplissage trop large", xx, xa)
    y += 15
    pastille(x_items, y, "labo")
    H2 = max(y + 5, base + 4)
    svg = svg.replace(m.group(0), m.group(0).replace(f'height="{m.group(1)}"', f'height="{H2:.1f}"')
                      .replace(f'viewBox="0 0 {m.group(2)} {m.group(3)}"', f'viewBox="0 0 {W:.1f} {H2:.1f}"'), 1)
    svg = re.sub(r'(<rect x="0" y="0" width="[\d.]+" )height="[\d.]+"', rf'\1height="{H2:.1f}"', svg, count=1)
    svg = svg[:svg.rindex("</svg>")] + "\n".join(cle) + "\n</svg>\n"
    # titre et description accessibles, propres à cette planche
    eng = engagements()
    gros = sorted(ids, key=lambda i: -eng[i])[:5]
    rouges = sorted((i for i in ids if cl[i] == "rouge"), key=lambda i: -dep[i])
    titre = "Qui s’engage envers qui dans l’IA, à l’échelle du monde : la planche"
    desc = (f"Graphe orienté de {len(ids)} entreprises rangées en {len(scene['rects'])} zones ; {n} flèches bleues, "
            "de qui achète vers qui vend, au montant publié ou estimé. L’aire de chaque disque suit les engagements "
            "d’achat en cours dont l’entreprise est partie, signés ou reçus ; les plus gros sont "
            + ", ".join(f"{NOEUDS[i]['label']} ({fr(eng[i], 0)} Md$)" for i in gros) + ". "
            "Le remplissage suit les engagements reçus d’OpenAI et d’Anthropic divisés par la valeur de marché "
            "des fonds propres ; les disques rouges, où ce rapport atteint " + TXT["rouge"] + ", sont "
            + ", ".join(f"{NOEUDS[i]['label']} ({fr(dep[i], 1)})" for i in rouges) + ".")
    svg = re.sub(r"<title id=\"t\">.*?</title>", f'<title id="t">{escape(titre)}</title>', svg, count=1, flags=re.DOTALL)
    svg = re.sub(r"<desc id=\"d\">.*?</desc>", f'<desc id="d">{escape(desc)}</desc>', svg, count=1, flags=re.DOTALL)
    return svg, cl


# La planche publiée, figée dans le dépôt : le générateur du livre lit des tables d'ai_dangers que son dépôt ne
# garde pas toutes au même commit, si bien qu'aucun commit d'ai_dangers ne la redessine à l'identique. Sans
# CSAI_GC_REDRAW=1, main la recopie ; avec, il la redessine depuis LIVRE (un autre dessin, à figer ensuite ici).
FIGEE = ICI / "figee"


def recopie_figee(sortie: Path) -> None:
    """Copie la planche figée et la liste de ses entreprises à côté de ``sortie``."""
    osh.make_directory(sortie.parent)
    sortie.write_bytes((FIGEE / "carte-engagements-planche.svg").read_bytes())
    ids = "carte-engagements-ids.json"
    sortie.with_name(ids).write_bytes((FIGEE / ids).read_bytes())
    osh.info(f"planche figée recopiée dans {sortie} (CSAI_GC_REDRAW=1 pour la redessiner)")


def main():
    if not os.environ.get("CSAI_GC_REDRAW") and not (len(sys.argv) > 1 and sys.argv[1] == "cherche"):
        recopie_figee(Path(sys.argv[1]) if len(sys.argv) > 1 else SORTIE)
        return
    mod = charge_generateur()
    hors = set(filter(None, os.environ["HORS_PAGE"].split(","))) if "HORS_PAGE" in os.environ else HORS_PAGE
    if len(sys.argv) > 1 and sys.argv[1] == "cherche":
        from multiprocessing import Pool
        a, b = int(sys.argv[2]), int(sys.argv[3])
        with Pool(osh.get_nb_workers(int(os.environ.get("PROCS", "6")))) as p:
            for g, nd, msg in p.imap_unordered(_cherche, [(g, hors) for g in range(a, b)]):
                osh.info(f"{g} {'impossible' if nd is None else nd} {msg[:2]}")
        return
    graine = int(os.environ.get("GRAINE", GRAINE))
    svg, defauts, journal, n, scene = essai(mod, graine, hors)
    for d in journal + defauts:
        osh.warning(f"DÉFAUT : {d}")
    sortie = Path(sys.argv[1]) if len(sys.argv) > 1 else SORTIE
    osh.make_directory(sortie.parent)
    dep = dependance()
    svg, cl = post_traite(mod, svg, scene, dep, n)
    sortie.write_text(svg, encoding="utf-8")
    import json
    sortie.with_name("carte-engagements-ids.json").write_text(json.dumps(sorted(scene["pos"])), encoding="utf-8")
    r = osh.system([str(mod.rz.OUTIL), "check", str(sortie)], check_exitcode=False)
    osh.info(f"graine {graine} ; {len(scene['pos'])} entreprises, {n} flèches ; hors page : {sorted(hors) or 'aucune'}")
    for c in ("labo", "rouge", "rose", "sans"):
        osh.info(f"{c} : " + ", ".join(f"{NOEUDS[i]['label']} {dep[i] if dep[i] is None else round(dep[i], 3)}"
                                       for i in scene["pos"] if cl[i] == c))
    osh.info(f"check : {(r['out'] + r['err']).strip().splitlines()[-1:]}")


if __name__ == "__main__":
    main()
