"""Rewrite the counts of rows written in the Markdown documents, from the tables on disk.

Run ``python tools/doc_counts.py FILE.md ...`` to rewrite the marked numbers in place, or with ``--check`` to list the
numbers that differ from the disk and exit with status 1 without writing anything (``make test`` runs the check on
every Markdown file at the root of the repository).

A count is marked with two HTML comments, invisible once the Markdown is rendered::

    <!-- n:nodes -->732<!-- /n --> companies
    <!-- n:data/debt/lenders.csv -->78<!-- /n --> lenders

The key is a name of ``COUNTS`` (a count that needs a filter, such as the current flows), a name of ``COUNTS`` with
an argument after a colon (``nodes_in:usa``, ``proof_pct:reported``), a path, relative to the repository root, of a
CSV file whose data rows are counted, or a value of a result file followed by a format::

    <!-- n:results/measures.json:deterministic.H1_mid.total_purchases|int -->3,693<!-- /n --> billion
    <!-- n:results/measures.json:deterministic.H1_mid.roundtrip_share_of_purchases|pct -->5.6<!-- /n -->%

The formats are ``int`` (rounded to a whole number), ``pct`` (a share written as a percentage with one decimal) and
``pct0`` (a whole percentage); ``int,fr`` or ``pct,fr`` writes one number the French way inside an English
document. French documents (``FRENCH``) group thousands with a narrow no-break space (U+202F) and
write a decimal comma, English ones group with a comma and write a decimal point.

A table is marked the same way, on lines of its own; ``TABLES`` names the tables the script rebuilds::

    <!-- table:zones -->
    | study zone | flows | ...
    <!-- /table -->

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

import argparse
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

import os_helper as osh
import pandas as pd

# Repository root (this file lives in tools/).
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
# Markdown files written in French: their thousands are grouped with a narrow no-break space.
FRENCH = {"DICTIONNAIRE.md", "LISEZMOI.md", "METHODE.md", "REGLES.md"}
# A marked number: the key, then the number as written, up to the closing comment.
MARK = re.compile(r"<!-- n:([^ ]+) -->(.*?)<!-- /n -->")
# A marked table: its name, then the lines of the table, up to the closing comment.
TABLE = re.compile(r"(<!-- table:([a-z_]+) -->\n)(.*?)(<!-- /table -->)", re.DOTALL)
# Sources filed with a market regulator or a stock exchange, read in the domain of a flow's source_url.
FILING = re.compile(r"sec\.gov|cninfo\.com\.cn|hkexnews\.hk|edinet-fsa\.go\.jp|kind\.krx\.co\.kr|dart\.fss\.or\.kr|"
                    r"twse\.com\.tw|saudiexchange\.sa|tase\.co\.il|szse\.cn|sse\.com\.cn|sgx\.com|asx\.com\.au|"
                    r"nseindia\.com|bseindia\.com|sedarplus\.ca")


def _csv(name: str) -> pd.DataFrame:
    """Read one table of ``data/``."""
    return pd.read_csv(DATA / name)


def _named(flows: pd.DataFrame) -> set:
    """Return the companies named by at least one flow between companies, as payer or payee."""
    return set(flows.source) | set(flows.target)


# Counts that need more than the number of rows of one file, by key.
COUNTS: dict[str, Callable[[], int]] = {
    "nodes": lambda: len(_csv("nodes.csv")),
    "flows_companies": lambda: len(_csv("flows_companies.csv")),
    "flows_companies_current": lambda: int(_csv("flows_companies.csv").current.sum()),
    "flows_states": lambda: len(_csv("flows_states.csv")),
    "flows_states_current": lambda: int(_csv("flows_states.csv").current.sum()),
    "flows_states_last_id": lambda: int(_csv("flows_states.csv").flow_id.str[1:].astype(int).max()),
    "external_anchors": lambda: len(_csv("external_anchors.csv")),
    "hyperscaler_cash": lambda: len(_csv("hyperscaler_cash.csv")),
    "debt_instruments": lambda: len(_csv("debt/instruments.csv")),
    "debt_lenders": lambda: len(_csv("debt/lenders.csv")),
    "debt_tranches": lambda: len(_csv("debt/tranches.csv")),
    # companies of nodes.csv that no flow between companies names
    "nodes_without_flows": lambda: len(set(_csv("nodes.csv").id) - _named(_csv("flows_companies.csv"))),
    "countries": lambda: _csv("nodes.csv").country.nunique(),
    "zones": lambda: _csv("nodes.csv").region.nunique(),
    # flows between companies whose source is an SEC filing
    "flows_sec": lambda: int(_csv("flows_companies.csv").source_url.fillna("").str.contains(r"sec\.gov").sum()),
}

# Counts that take an argument after a colon, by key: the companies of one study zone, the share (in %) of the flows
# between companies with one proof status (reported, estimated, undisclosed).
COUNTS_OF: dict[str, Callable[[str], float]] = {
    "nodes_in": lambda zone: int((_csv("nodes.csv").region == zone).sum()),
    "proof_pct": lambda proof: 100 * (_csv("flows_companies.csv").proof == proof).mean(),
}

# Rows of the table of study zones, in the order of the documents: the regions of nodes.csv each row gathers, then its
# label in English and in French. A row without any flow is left out.
ZONES = [
    (("usa",), "United States", "États-Unis"),
    (("chine",), "China", "Chine"),
    (("europe",), "Europe", "Europe"),
    (("japon",), "Japan", "Japon"),
    (("taiwan",), "Taiwan", "Taïwan"),
    (("coree",), "South Korea", "Corée du Sud"),
    (("inde",), "India", "Inde"),
    (("israel",), "Israel", "Israël"),
    (("canada",), "Canada", "Canada"),
    (("golfe",), "Gulf", "Golfe"),
    (("singapour",), "Singapore", "Singapour"),
    (("asie_sud_est",), "Southeast Asia", "Asie du Sud-Est"),
    (("australie",), "Australia and New Zealand", "Australie et Nouvelle-Zélande"),
    (("amerique_latine",), "Latin America", "Amérique latine"),
    (("russie", "turquie"), "Russia, Turkey", "Russie, Turquie"),
    (("asie_sud",), "South Asia", "Asie du Sud"),
    (("moyen_orient",), "Middle East and Central Asia", "Moyen-Orient et Asie centrale"),
    (("afrique",), "Africa", "Afrique"),
]


def _result(ref: str) -> float:
    """Read one value of a result file, such as ``results/measures.json:deterministic.H1_mid.total_purchases``."""
    path, _, dotted = ref.partition(":")
    value = json.loads((ROOT / path).read_text(encoding="utf-8"))
    for part in dotted.split("."):
        value = value[part]
    return float(value)


def count(key: str) -> float:
    """Return the number a key stands for.

    Parameters
    ----------
    key : str
        A name of ``COUNTS``, a name of ``COUNTS_OF`` with its argument (``nodes_in:usa``), a CSV path relative to the
        repository root (``data/debt/lenders.csv``) or a JSON path followed by the keys of a value
        (``results/debt.json:totals.ai_debt.mid``), without the format.

    Returns
    -------
    float
        The number; for a CSV path, the number of data rows of the file.

    Raises
    ------
    KeyError
        When the key names no count, no CSV file and no value of a JSON file.
    """
    if key in COUNTS:
        return COUNTS[key]()
    name, _, arg = key.partition(":")
    if name in COUNTS_OF and arg:
        return COUNTS_OF[name](arg)
    path = ROOT / name
    if path.suffix == ".csv" and osh.file_exists(path):
        return len(pd.read_csv(path))
    if path.suffix == ".json" and osh.file_exists(path) and arg:
        return _result(key)
    raise KeyError(f"unknown count key {key!r}")


def fmt(n: float, french: bool, kind: str = "int") -> str:
    """Write a number with its thousands grouped, the way a format asks.

    Parameters
    ----------
    n : float
        The number; a share (between 0 and 1) for the formats ``pct`` and ``pct0``.
    french : bool
        True for a narrow no-break space (U+202F) between groups and a decimal comma, False for a comma and a point.
    kind : str
        ``int`` rounds to a whole number, ``pct`` writes a share in % with one decimal, ``pct0`` a whole percentage.

    Returns
    -------
    str
        For instance ``1 503`` (French) or ``1,503`` (English); ``5,6`` or ``5.6`` for a share of 0.056 under
        ``pct``.
    """
    if kind == "pct":
        text = f"{100 * n:,.1f}"
    elif kind == "pct0":
        text = f"{round(100 * n):,}"
    else:
        text = f"{round(n):,}"
    if not french:
        return text
    return text.replace(",", "\u202f").replace(".", ",")


def zones_table(french: bool) -> str:
    """Build the table of study zones: per zone, its flows and their shares by proof status and by filed source.

    A flow between companies counts in the zone of its payer and in that of its payee, read in ``nodes.csv``; a flow
    inside one zone counts once. Shares are of numbers of flows. The last row covers every flow once.

    Parameters
    ----------
    french : bool
        True for the French headers, labels and number format.

    Returns
    -------
    str
        The Markdown table, one line per row, ending with a newline.
    """
    flows, region = _csv("flows_companies.csv"), _csv("nodes.csv").set_index("id").region
    flows["filed"] = flows.source_url.fillna("").str.contains(FILING)
    pct = "\u00a0%" if french else "%"

    def row(label: str, sub: pd.DataFrame, bold: bool = False) -> str:
        shares = [(sub.proof == p).mean() for p in ("reported", "estimated", "undisclosed")] + [sub.filed.mean()]
        cells = [fmt(len(sub), french)] + [fmt(x, french, "pct0") + pct for x in shares]
        if bold:
            label, cells = f"**{label}**", [f"**{c}**" for c in cells]
        return "| " + " | ".join([label, *cells]) + " |"

    head = (["| zone d'étude | flux | publié | estimé | non communiqué | source déposée |"] if french else
            ["| study zone | flows | published | estimated | not disclosed | source is a filing |"])
    lines = [*head, "|---|---|---|---|---|---|"]
    for regions, en, fr in ZONES:
        sub = flows[flows.source.map(region).isin(regions) | flows.target.map(region).isin(regions)]
        if len(sub):
            lines.append(row(fr if french else en, sub))
    lines.append(row("tous les flux" if french else "all flows", flows, bold=True))
    return "\n".join(lines) + "\n"


# Tables rebuilt from the disk, by name.
TABLES: dict[str, Callable[[bool], str]] = {"zones": zones_table}


def rewrite(text: str, french: bool) -> tuple[str, list[tuple[str, str, str]]]:
    """Replace every marked number of a text by the count on disk.

    Parameters
    ----------
    text : str
        The Markdown.
    french : bool
        Whether the thousands are grouped the French way.

    Returns
    -------
    text : str
        The Markdown with every marked number up to date.
    changes : list of tuple of str
        One ``(key, written, on_disk)`` triple per marked number that differed.
    """
    changes = []
    cache: dict[str, str] = {}

    def sub(m: re.Match) -> str:
        key, written = m.group(1), m.group(2)
        if key not in cache:
            name, _, kind = key.partition("|")
            # a format ending in ",fr" writes the French way inside an English document (its French summary)
            kind, _, lang = kind.partition(",")
            cache[key] = fmt(count(name), french or lang == "fr", kind or "int")
        if written != cache[key]:
            changes.append((key, written, cache[key]))
        return f"<!-- n:{key} -->{cache[key]}<!-- /n -->"

    def table(m: re.Match) -> str:
        name, written = m.group(2), m.group(3)
        now = TABLES[name](french)
        if written != now:
            changes.append((f"table:{name}", f"{written.count(chr(10))} lines", f"{now.count(chr(10))} lines"))
        return m.group(1) + now + m.group(4)

    return TABLE.sub(table, MARK.sub(sub, text)), changes


def is_french(path: Path) -> bool:
    """Tell whether a Markdown file is written in French (its name is in ``FRENCH``)."""
    return path.name in FRENCH


def main(argv: list[str] | None = None) -> int:
    """Rewrite or check the marked numbers of the files given on the command line.

    Parameters
    ----------
    argv : list of str or None
        The arguments; None reads ``sys.argv``.

    Returns
    -------
    int
        0 when every number was already right or has been rewritten; 1 under ``--check`` when one differs.
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", type=Path, help="Markdown files to update")
    ap.add_argument("--check", action="store_true", help="list the numbers that differ, write nothing")
    args = ap.parse_args(argv)
    status = 0
    for path in args.files:
        text = path.read_text(encoding="utf-8")
        new, changes = rewrite(text, is_french(path))
        for key, old, now in changes:
            osh.info(f"{path.name}: {key} {old} -> {now}")
        if changes and args.check:
            status = 1
        elif changes:
            path.write_text(new, encoding="utf-8")
    return status


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    sys.exit(main())
