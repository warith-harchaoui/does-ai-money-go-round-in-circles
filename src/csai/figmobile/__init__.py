"""Phone variants of the figures (narrow canvas, 360 units wide, text at full size), one module per figure.

Run ``python -m csai.figmobile`` after ``make figures``: writes ``figures/<name>-<lang>-mobile.{svg,pdf,png}``.
A web page serves them under 640 px wide (``<picture><source media="(max-width: 640px)">``).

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

import importlib
import logging
import sys

from .. import svg as S
from ..conventions import init_logging
from ..figures import OUT

logger = logging.getLogger(__name__)

# The figures that have a phone variant, in the order they are written. A dash in a name becomes an
# underscore in its module's name (aller-retour -> aller_retour.py).
NAMES = ["boucle", "aller-retour", "promesses", "exposition", "etats", "bulles", "dette", "chaine", "tresorerie", "asml"]


def main(only: list[str] | None = None) -> None:
    """Write the phone variant of each requested figure, in French and in English.

    Each name is turned into its module (``aller-retour`` becomes ``aller_retour``), whose ``figure(lang)`` builds
    the drawing; ``csai.svg.save`` then writes ``<name>-<lang>-mobile`` (SVG, PDF and PNG) into the figures folder
    and a line ``wrote <name> <lang> mobile`` is printed.

    Parameters
    ----------
    only : list of str or None, optional
        Names of the figures to write, as in ``NAMES``. Default is None, which falls back to the command-line
        arguments, then to every name in ``NAMES`` when there are none.
    """
    # An explicit list wins, then the command-line arguments, then every figure.
    only = only or sys.argv[1:] or NAMES
    for name in only:
        # Import the figure's module only when it is asked for, relative to this package.
        mod = importlib.import_module("." + name.replace("-", "_"), __name__)
        for lang in ("fr", "en"):
            # One set of files per language: figures/<name>-<lang>-mobile.svg, .pdf and .png.
            S.save(mod.figure(lang), OUT / f"{name}-{lang}-mobile")
            logger.info(f"wrote {name} {lang} mobile")


if __name__ == "__main__":
    init_logging()
    main()
