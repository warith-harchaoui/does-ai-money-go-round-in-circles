"""Tidy the SVG written by csai.figures: drop the drawing's private attributes and comments, indent, and head each
file with its title, the tables its numbers come from and its licence. Run by ``make figures``."""
import re, sys, glob
from xml.dom import minidom
SRC = {"boucle": "results/tables/layers_purchase_H1_mid.csv, layers_investment_H1_mid.csv, data/external_anchors.csv",
       "aller-retour": "results/tables/roundtrip_pairs.csv", "robustesse": "results/measures.json (Monte Carlo)",
       "promesses": "results/measures.json, data/external_anchors.csv", "exposition": "results/tables/exposure_sellers_H1.csv",
       "etats": "data/flows_states.csv, results/tables/states_by_type_layer.csv", "bulles": "report/fr/08-bezos.tex (text only)",
       "dette": "results/tables/debt_by_borrower.csv, debt_by_lender.csv, data/debt/",
       "chaine": "results/tables/lab_chain_H1.csv, results/debt/instruments.csv, data/external_anchors.csv",
       "tresorerie": "data/hyperscaler_cash.csv (tools/sec_cash.py, from data/sec/)",
       "asml": "data/flows_companies.csv, data/nodes.csv"}
for p in sorted(glob.glob("figures/*.svg")):
    s = open(p).read()
    s = re.sub(r'\s+data-[a-z-]+="[^"]*"', "", s)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\s+>", ">", s); s = re.sub(r"\s+/>", "/>", s)
    name = re.match(r"figures/(.+?)-(fr|en)(-mobile)?\.svg", p)
    base, lang, mob = name.group(1), name.group(2), bool(name.group(3))
    title = re.search(r"<title>(.*?)</title>", s).group(1)
    doc = minidom.parseString(s.encode())
    xml = doc.documentElement.toprettyxml(indent="  ")
    xml = "\n".join(l for l in xml.split("\n") if l.strip())
    if lang == "fr":
        head = f"<!--\n  {title}\n  {'Version téléphone, 360 de large. ' if mob else ''}Nombres : {SRC[base]}.\n  « L'argent de l'IA tourne-t-il en rond ? », Warith Harchaoui, 2026. Licence CC BY 4.0.\n-->"
    else:
        head = f"<!--\n  {title}\n  {'Phone version, 360 wide. ' if mob else ''}Numbers: {SRC[base]}.\n  \"Does AI money go round in circles?\", Warith Harchaoui, 2026. License CC BY 4.0.\n-->"
    open(p, "w").write(head + "\n" + xml + "\n")
print("tidied", len(glob.glob("figures/*.svg")), "SVG")
