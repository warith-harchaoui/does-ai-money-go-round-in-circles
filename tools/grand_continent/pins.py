"""Les générateurs extérieurs des figures du papier 2, figés sur un commit.

La planche de la figure 3 reprend le générateur du livre (~/ai_dangers, figures/graphe_flux_monde/make.py et ses
voisins), la figure 3 encadrée lit web/sync_figures.py du même dépôt, les cartes 1 et 2 appellent sprezzature-maps,
qui s'appuie sur sprezzature-figures. Ces trois dépôts avancent sans le papier : lus vivants, ils redessinent autre
chose (366 flèches au lieu de 373 sur la planche le 31/12/2026). Chacun est donc lu au commit noté dans PINS, extrait
une fois par ``git archive`` dans ~/.cache/csai-gc/<nom>-<commit>/, sans rien écrire dans le dépôt d'origine.

Les commits notés sont les derniers avant la construction des figures publiées (28/12/2026 vers 17 h 15) : ai_dangers
aaf6f6a0b (28/12, 14 h 35), sprezzature-maps bc95128 (version 1.8.0, 28/12, 14 h 12), sprezzature-figures 0ce0c42
(28/12, 14 h 12). ``CSAI_GC_LIVE=1`` lit les dépôts vivants, pour développer ; une figure publiée ne s'en sert jamais.

Author
------
Warith Harchaoui <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

__author__ = "Warith Harchaoui"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"

CACHE = Path(os.environ.get("CSAI_GC_CACHE", Path.home() / ".cache" / "csai-gc"))
# nom -> dépôt d'origine, commit, dossiers extraits, extensions gardées (None : toutes)
PINS = {
    "ai_dangers": {"repo": Path.home() / "ai_dangers", "commit": "aaf6f6a0b5b9d84915376bfcbf96886ffc4d910f",
                   # le code et les tables des générateurs, sans les figures rendues (1,4 Go)
                   "paths": ["figures", "web"], "exts": (".py", ".csv", ".json", ".yaml", ".yml", ".txt", ".ttf", ".otf")},
    "sprezzature-maps": {"repo": Path.home() / "sprezzature-maps",
                         "commit": "bc95128e5c2b1db23bc76a61a93a479bca8e367b", "paths": ["sprezzature_maps", "assets", "scripts"],
                         "exts": None},
    "sprezzature-figures": {"repo": Path.home() / "sprezzature-figures",
                            "commit": "0ce0c429c72414f45b3dd80844551664e3fe35f1", "paths": ["sprezzature_figures", "assets", "scripts"],
                            "exts": None},
}


def source(name: str) -> Path:
    """Give the folder that holds ``name`` at its pinned commit, extracting it on first use.

    Parameters
    ----------
    name : str
        A key of ``PINS``.

    Returns
    -------
    pathlib.Path
        The extracted tree, or the live repository when ``CSAI_GC_LIVE`` is set.

    Raises
    ------
    RuntimeError
        When the origin repository does not hold the pinned commit.
    """
    pin = PINS[name]
    if os.environ.get("CSAI_GC_LIVE"):
        return pin["repo"]
    out = CACHE / f"{name}-{pin['commit'][:12]}"
    done = out / ".extracted"
    if done.exists():
        return out
    have = subprocess.run(["git", "-C", str(pin["repo"]), "cat-file", "-e", f"{pin['commit']}^{{commit}}"],
                          capture_output=True, check=False)
    if have.returncode:
        raise RuntimeError(f"{pin['repo']} does not hold the pinned commit {pin['commit']} of {name}")
    out.mkdir(parents=True, exist_ok=True)
    names = subprocess.run(["git", "-C", str(pin["repo"]), "ls-tree", "-r", "--name-only", "-z", pin["commit"], "--",
                            *pin["paths"]], capture_output=True, check=True).stdout.decode().split("\0")
    names = [n for n in names if n and (pin["exts"] is None or n.endswith(pin["exts"]))]
    archive = subprocess.run(["git", "-C", str(pin["repo"]), "archive", pin["commit"], "--", *names],
                             capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(out)], input=archive, check=True)
    done.write_text(pin["commit"] + "\n", encoding="utf-8")
    return out


def use_maps() -> Path:
    """Put the pinned sprezzature-maps and sprezzature-figures first on ``sys.path``; return the maps folder."""
    figs, maps = source("sprezzature-figures"), source("sprezzature-maps")
    for p in (figs, maps):
        sys.path.insert(0, str(p))
    for mod in [m for m in sys.modules if m.split(".")[0] in ("sprezzature_maps", "sprezzature_figures")]:
        del sys.modules[mod]
    return maps
