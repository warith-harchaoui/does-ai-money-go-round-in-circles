"""Entry point of ``python -m csai.figmobile``: draw the phone versions of the figures.

Author
------
Warith Harchaoui <warithmetics@deraison.ai>

License
-------
BSD 3-Clause (see LICENSE). Data, results and figures: CC BY 4.0 (see LICENSE-DATA.md).
"""

__author__ = "Warith Harchaoui"
__email__ = "warithmetics@deraison.ai"
__license__ = "BSD-3-Clause"
# ``python -m csai.figmobile [names...]`` runs main(), which reads the figure names from the
# command line (every figure when there is none).
from ..conventions import init_logging
from . import main

init_logging()
main()
