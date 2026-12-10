"""Phone variants of the blog figures (narrow canvas, 360 units wide, text at full size), one module per figure.

Run ``python -m csai.figmobile`` after ``make figures``: writes ``figures/<name>-<lang>-mobile.{svg,pdf,png}``.
The blog serves them under 640 px wide (``<picture><source media="(max-width: 640px)">``).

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

import importlib
import sys

from .. import svg as S
from ..figures import OUT

NAMES = ["boucle", "aller-retour", "promesses", "exposition", "etats", "bulles", "dette", "chaine", "tresorerie", "asml"]


def main(only: list[str] | None = None) -> None:
    only = only or sys.argv[1:] or NAMES
    for name in only:
        mod = importlib.import_module("." + name.replace("-", "_"), __name__)
        for lang in ("fr", "en"):
            S.save(mod.figure(lang), OUT / f"{name}-{lang}-mobile")
            print("wrote", name, lang, "mobile")


if __name__ == "__main__":
    main()
