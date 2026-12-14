"""Who pays whom in AI: the measures and the debt layer of the study, computed from the tables of data/.

The package holds three modules:

- ``csai.amounts`` parses the amount strings of the dataset into numbers with bounds and a proof status;
- ``csai.nature`` says what kind of money each amount is (paid, committed or announced), its periodicity and the
  horizon of a commitment, and writes ``results/tables/flows_nature.csv``;
- ``csai.measures`` computes every measure of the study and writes ``results/measures.json`` and
  ``results/tables/``;
- ``csai.debt`` computes the debt layer and writes ``results/debt.json``, ``results/debt/`` and
  ``results/tables/debt_*.csv``.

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
