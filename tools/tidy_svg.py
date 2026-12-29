"""Tidy the SVG written by csai.figures: drop the drawing's private attributes and comments, indent, and head each
file with its title, the tables its numbers come from and its license. Run by ``make figures``.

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
import glob
import re
import sys
from pathlib import Path
from xml.dom import minidom

import os_helper as osh

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from csai.conventions import init_logging

# Where the numbers of each figure come from, keyed by the figure's base name (the file name without its
# language and its "-mobile" suffix). The text lands in the comment at the top of every SVG, so a reader who opens
# the file knows which tables to check. A figure missing from this table stops the script with a KeyError.
SRC = {"boucle": "results/tables/layers_purchase_H1_mid.csv, layers_investment_H1_mid.csv, data/external_anchors.csv",
       "aller-retour": "results/tables/roundtrip_pairs.csv", "robustesse": "results/measures.json (Monte Carlo)",
       "promesses": "results/measures.json, data/external_anchors.csv", "exposition": "results/tables/exposure_sellers_H1.csv",
       "etats": "data/flows_states.csv, results/tables/states_by_type_layer.csv", "bulles": "text only, no table",
       "dette": "results/tables/debt_by_borrower.csv, debt_by_lender.csv, data/debt/",
       "chaine": "results/tables/lab_chain_H1.csv, results/debt/instruments.csv, data/external_anchors.csv",
       "tresorerie": "data/hyperscaler_cash.csv (tools/sec_cash.py, from data/sec/)",
       "asml": "data/flows_companies.csv, data/nodes.csv"}
# Paths are relative: the script runs from the repository root (``make figures`` calls it there).
init_logging()
# the top level of figures/ only (glob, not osh.recursive_glob): its subfolders hold other figures, named otherwise
SVGS = sorted(glob.glob("figures/*.svg"))
for p in SVGS:
    s = Path(p).read_text()
    # Drop the drawing's private data-* attributes (data-marque, for one): they only serve the build passes.
    s = re.sub(r'\s+data-[a-z-]+="[^"]*"', "", s)
    # Drop every comment, the header of an earlier run included, so a rerun never stacks two headers.
    s = re.sub(r"<!--.*?-->", "", s, flags=re.DOTALL)
    # Remove the blanks left before ">" and "/>" by the removed attributes.
    s = re.sub(r"\s+>", ">", s); s = re.sub(r"\s+/>", "/>", s)
    # File names follow <base>-<fr|en>[-mobile].svg; a name outside that pattern makes ``name`` None and the next
    # line fails.
    name = re.match(r"figures/(.+?)-(fr|en)(-mobile)?\.svg", p)
    base, lang, mob = name.group(1), name.group(2), bool(name.group(3))
    # Every figure carries a <title>, reused as the first line of the header comment.
    title = re.search(r"<title>(.*?)</title>", s).group(1)
    # Re-indent the whole document two spaces per level, then drop the empty lines minidom leaves behind.
    doc = minidom.parseString(s.encode())
    xml = doc.documentElement.toprettyxml(indent="  ")
    xml = "\n".join(l for l in xml.split("\n") if l.strip())
    # The header comment, in the figure's language: title, phone note when it applies, sources, credit and license.
    if lang == "fr":
        head = f"<!--\n  {title}\n  {'Version téléphone, 360 de large. ' if mob else ''}Nombres : {SRC[base]}.\n  « L'argent de l'IA tourne-t-il en rond ? », Warith Harchaoui, 2026. Licence CC BY 4.0.\n-->"
    else:
        head = f"<!--\n  {title}\n  {'Phone version, 360 wide. ' if mob else ''}Numbers: {SRC[base]}.\n  \"Does AI money go round in circles?\", Warith Harchaoui, 2026. License CC BY 4.0.\n-->"
    # Overwrite the file in place; the XML declaration is gone (documentElement only), the header comes first.
    Path(p).write_text(head + "\n" + xml + "\n")
osh.info(f"tidied {len(SVGS)} SVG")
