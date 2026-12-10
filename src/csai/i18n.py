"""The French and English texts of the figures, read from one file, ``src/csai/i18n.yaml``.

Every word a figure prints (titles, descriptions, legends, column heads, notes, layer names) lives in that YAML
file, one entry per text with one child per language. The drawing code never holds a translated literal: it asks
for a text by its dotted key and its language, and passes the computed parts (amounts, names, counts) as named
fields of a ``str.format`` template.

Examples
--------
>>> tr("boucle.among", "en")
'among themselves:'
>>> tr("boucle.count", "fr", n=12)
'12 entreprises, dont'
>>> tr("etats.kind.subsidy", "en")
['Subsidy']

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

from functools import lru_cache
from pathlib import Path

import yaml

# The catalogue sits next to this module, so it ships inside the package (see package-data in pyproject.toml).
CATALOGUE = Path(__file__).with_name("i18n.yaml")


@lru_cache(maxsize=1)
def catalogue() -> dict:
    """Load the text catalogue once and keep it for every later call.

    Returns
    -------
    dict
        The parsed YAML: nested sections down to the entries, each entry a mapping from a language code
        (``"fr"``, ``"en"``) to a string or a list of strings.
    """
    # safe_load builds plain dicts, lists and strings, and keeps every character of a double-quoted string,
    # no-break spaces included
    with CATALOGUE.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _entry(key: str) -> dict:
    """Walk the dotted key down the catalogue and return the entry it names.

    Parameters
    ----------
    key : str
        Dotted path of the entry, such as ``"boucle.title"`` or ``"common.layer.hardware"``.

    Returns
    -------
    dict
        The entry: one value per language.

    Raises
    ------
    KeyError
        When a part of the key is missing, or when the key stops at a section instead of an entry.
    """
    node = catalogue()
    walked = []                         # the parts already found, for the error message
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            where = ".".join(walked) or "the top level"
            raise KeyError(f"i18n: no text '{key}' in {CATALOGUE.name} ('{part}' is missing under {where})")
        node = node[part]
        walked.append(part)
    # an entry holds only languages; anything else means the key named a section
    if not isinstance(node, dict) or any(isinstance(v, dict) for v in node.values()):
        raise KeyError(f"i18n: '{key}' is a section of {CATALOGUE.name}, not a text")
    return node


def has(key: str) -> bool:
    """Say whether the catalogue holds a text under this dotted key.

    Used where a text is optional, such as a printed name that overrides the label of ``data/nodes.csv``.

    Parameters
    ----------
    key : str
        Dotted path of the entry, such as ``"common.names.musk"``.

    Returns
    -------
    bool
        True when the key names a text entry, False otherwise.
    """
    try:
        _entry(key)
    except KeyError:
        return False
    return True


def tr(key: str, lang: str, **fields) -> str | list[str]:
    """Return the text of a figure in one language, its named fields filled in.

    Every value goes through ``str.format(**fields)``, so a literal brace would have to be doubled in the YAML;
    a template whose field is not passed raises KeyError rather than printing ``{name}`` in a figure.

    Parameters
    ----------
    key : str
        Dotted path of the entry, such as ``"boucle.title"``.
    lang : str
        Language code, ``"fr"`` or ``"en"``.
    **fields
        Values of the template's named fields, such as ``n=12`` for ``"{n} entreprises, dont"``. They are
        usually strings already formatted by ``csai.svg.fmt`` or ``csai.figures.money``.

    Returns
    -------
    str or list of str
        The text; a list when the entry is a list (lines of a heading, rows of a table), each line filled in.

    Raises
    ------
    KeyError
        When the key is missing, names a section, lacks the language, or the template needs a field not passed.
    """
    entry = _entry(key)
    if lang not in entry:
        raise KeyError(f"i18n: text '{key}' has no '{lang}' version in {CATALOGUE.name} "
                       f"(languages: {', '.join(entry)})")
    value = entry[lang]
    try:
        if isinstance(value, list):
            # a list of lines: fill each one with the same fields
            return [line.format(**fields) for line in value]
        return value.format(**fields)
    except KeyError as e:
        # str.format names only the missing field; say which text needed it
        raise KeyError(f"i18n: text '{key}' ({lang}) needs the field {e}, not passed to tr()") from None
