"""Evidence tables of the census: why each company is in, who stayed out, how each flow was checked, what was corrected.

Run from the repository root: ``python tools/evidence_tables.py``. Writes four tables of data/:

- ``inclusion.csv``: one row per company of ``nodes.csv``, the threshold rule it passes (``inclusion_rule``), the
  figure that passes it and where it comes from (``inclusion_evidence_en``, ``inclusion_evidence_fr``), whether the
  figure is an estimate (decision 59 of the census) and the source of that figure;
- ``excluded.csv``: one row per company examined and left out, with the threshold it misses, the figure found or
  estimated, the sources searched, the reason, the date of the last examination and its status (``out``, or
  ``to_reopen`` when the last search says the case must be taken up again);
- ``flows_evidence.csv``: one row per flow of ``flows_companies.csv`` and ``flows_states.csv``, with the kind of its
  source, the sentence of the source when a check quotes it, what that sentence proves (``quote_of``: the amount,
  the link between the two parties, or the input of an estimate), the last verdict of the line-by-line check and its
  date;
- ``errata.csv``: one row per substantive cell (amount, status, date, source, direction, counterparty, layer, value)
  that the checking batches changed on a row already published, with the old and the new value.

Private inputs
--------------
The script reads the working files of the census, kept in ``.private/recensement/`` and absent from the public
repository. It therefore runs only from the private repository. Its inputs are:

- ``consolide/*.csv``: the census of 14 December 2026, column ``inclusion_reason`` and the keep or drop verdict;
- ``enrichissement/<batch>/``: ``nodes_new.csv`` and ``nodes_new_notes.csv`` (companies added by a batch),
  ``reexamen.csv`` (cases reopened on 19 and 20 December), ``verification.csv`` (line-by-line check against the
  primary source), ``edits.csv`` (cells changed by a batch) and ``rapport.md`` (the batch report);
- ``enrichissement/ecartes_recensement.csv`` (companies dropped by the census), ``controle_croise.csv`` (second
  reading of a sample), ``ordre_des_lots.txt`` (batch order, the later batch wins) and ``renumbering.csv``
  (provisional ids ``E-…``, ``ES-…``, ``ED-…`` of the batches and the final ids they received);
- ``enrichissement/preuves/inclusion.csv`` and ``enrichissement/preuves/excluded.csv``: the evidence and the reasons
  written by hand in both languages from the files above, which take precedence over the rules of this script;
- ``enrichissement/preuves/excluded_ignore.txt``: ids that a batch wrote in its ``reexamen.csv`` as a note (a logo, a
  flow already written), left out of ``excluded.csv``;
- the git history of ``data/`` since commit ``54226cc`` (the census merge), for the old value of each correction.

Rules
-----
Without a hand-written row, a company's rule is read from its texts by keyword (``rule_from_text``). The kind of a
flow's source comes from its ``proof`` (``estimated`` gives ``estimate``) and from the domain of ``source_url``
(``source_type``): a securities regulator or stock exchange gives ``filing``; a government, a public agency or a
procurement journal gives ``official_text``; the website of a company of the dataset, an investor-relations host or a
newswire gives ``company_release``; an encyclopedia or a deal database gives ``other``; any other site gives
``press``. A correction is listed only when the history of ``data/`` holds the row with another value before the
checking batch: a batch row corrected before its first publication is not an erratum.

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

import csv
import datetime as dt
import io
import json
import os
import re
import shlex
import sys
from pathlib import Path
from urllib.parse import urlparse

import os_helper as osh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from csai.conventions import init_logging

# the merge dry run points CSAI_EVIDENCE_DATA at its staged copy of data/, to check the tables it would rebuild
DATA = Path(os.environ.get("CSAI_EVIDENCE_DATA", ROOT / "data"))
PRIV = ROOT / ".private" / "recensement"
ENR = PRIV / "enrichissement"
CURATED = ENR / "preuves"
# The census merge: every batch of the enrichment applies to data/ as it stood at this commit.
BASE = "54226cc"
# The study as it stood before the census (80 companies chosen before the thresholds were written).
LEGACY = "5b63d32"
CENSUS_DATE = "2026-12-14"
# Batches run on 20 December 2026; every other batch ran on 19 December.
DAY_20 = {"reg_sans_cle", "rx2_chine", "rx2_coree_du_sud", "rx2_taiwan", "rx2_occident_japon", "rx2_usages"}

RULES = ("legacy_80", "models_release", "models_raise", "compute_mw", "compute_funding", "compute_tenant",
         "compute_telecom",
         "hardware_share", "hardware_value", "hardware_exposure", "uses_buyer", "uses_seller", "uses_own_model",
         "finance_commitment", "unknown")

VERDICTS = {
    "confirme_primaire": "confirmed_filing",
    "source_amelioree": "source_upgraded",
    "corrige": "corrected",
    "absent_des_depots": "not_in_filings",
    "source_inaccessible": "filing_unreachable",
    "toujours_non_publie": "still_undisclosed",
    "mis_a_jour": "updated",
    "montant_trouve": "amount_found",
    "valeur_trouvee": "value_found",
    "juste": "confirmed_second_reader",
    "a_corriger": "corrected",
}

# What the quotation of a check proves (column ``citation_porte_sur`` of verification.csv): the amount of the flow,
# the link between its two parties, or the input of an estimate (a price, a volume, a share of revenue).
QUOTE_SCOPES = {"montant": "amount", "lien": "link", "donnee_entree": "input"}

# Substantive columns of each published table, grouped by what they say; a reworded note is not an erratum.
TABLES = {
    "flows_companies.csv": ("flows_companies.csv", "flow_id", ("source", "target")),
    "flows_states.csv": ("flows_states.csv", "flow_id", ("company", "vehicle")),
    "instruments.csv": ("debt/instruments.csv", "debt_id", ("final_borrower", "lender_id")),
    "nodes.csv": ("nodes.csv", "id", ("label",)),
    "lenders.csv": ("debt/lenders.csv", "lender_id", ("label",)),
}
GROUPS = {
    "amount": {"amount_text_en", "amount_text"},
    "status": {"status"},
    "debt_layer": {"layer@instruments.csv"},
    "date": {"date", "year", "issue_date", "value_date", "maturity", "as_of"},
    "source": {"source_url", "value_source_url"},
    "parties": {"source", "target", "company", "vehicle", "country", "final_borrower", "lender_id"},
    "direction": {"direction", "kind", "instrument"},
    "value": {"value_bn_usd", "value_measure"},
    "layer": {"layer", "region"},
}
WHAT = {
    "amount": ("Amount", "du montant"),
    "status": ("Status", "du statut"),
    "debt_layer": ("Debt layer", "de la couche de dette"),
    "date": ("Date", "de la date"),
    "source": ("Source", "de la source"),
    "parties": ("Counterparty", "de la contrepartie"),
    "direction": ("Direction or kind of payment", "du sens ou de la nature du paiement"),
    "value": ("Company value", "de la valeur de l'entreprise"),
    "layer": ("Layer or region", "de la couche ou de la région"),
}
WHY = {
    "corrige": ("the primary source reads otherwise", "la source première dit autre chose"),
    "a_corriger": ("a second reader found the source reads otherwise", "un second lecteur a lu autre chose dans la source"),
    "source_amelioree": ("the press article gives way to the primary source",
                         "l'article de presse cède la place à la source première"),
    "confirme_primaire": ("the primary source confirms the row and settles this detail",
                          "la source première confirme la ligne et règle ce détail"),
    "absent_des_depots": ("no filing mentions the row, the best public source settles it",
                          "aucun dépôt ne mentionne la ligne, la meilleure source publique tranche"),
    "source_inaccessible": ("the filing stayed out of reach, another public source settles it",
                            "le dépôt est resté hors d'atteinte, une autre source publique tranche"),
    "mis_a_jour": ("a newer filing gives the new value", "un dépôt plus récent donne la nouvelle valeur"),
    "montant_trouve": ("a published figure fills the gap", "un chiffre publié comble le manque"),
    "valeur_trouvee": ("a published figure fills the gap", "un chiffre publié comble le manque"),
    "toujours_non_publie": ("no figure is published, the row is set right",
                            "aucun chiffre n'est publié, la ligne est remise en ordre"),
    "": ("a second reading of the batch settled it", "une seconde lecture du lot a tranché"),
}

FILING_HOSTS = ("sec.gov", "cninfo.com.cn", "edinet-fsa.go.jp", "kind.krx.co.kr", "dart.fss.or.kr", "hkexnews.hk",
                "mops.twse.com.tw", "twse.com.tw", "tpex.org.tw", "saudiexchange.sa", "tase.co.il", "sseinfo.com",
                "szse.cn", "bseindia.com", "nseindia.com", "find-and-update.company-information.service.gov.uk",
                "companieshouse.gov.uk", "amf-france.org", "londonstockexchange.com", "sedarplus.ca", "asx.com.au",
                "sgx.com", "live.euronext.com", "bmfbovespa", "b3.com.br", "jpx.co.jp", "release.tdnet.info",
                "adx.ae", "dfm.ae", "qe.com.qa", "unternehmensregister.de", "bundesanzeiger.de", "neeq.com.cn",
                "bse.cn", "irasia.com", "kap.org.tr", "infomoney", "cvm.gov.br", "rad.cvm.gov.br", "msx.om")
OFFICIAL_HOSTS = (".gov", ".gov.uk", ".gov.in", ".gov.cn", ".go.jp", ".go.kr", ".gov.sg", ".gov.au", ".gc.ca",
                  ".mil", "europa.eu", ".gouv.fr", ".bund.de", ".admin.ch", ".gov.tw", ".gob.", ".gov.br", "nic.in",
                  ".gov.sa", ".gov.ae", ".gov.qa", "pib.gov.in", "meti.go.jp", "cabinet", "parliament",
                  "bundesregierung.de", "bmwk.de", "economie.gouv.fr", "elysee.fr", "government", "ministry",
                  "kdb.co.kr", "jbic.go.jp", "eib.org", "bpifrance", "kfw.de", "bndes.gov.br", "nsfc.gov.cn",
                  "mediaoffice.ae", "wam.ae", "caissedesdepots.fr", "genci.fr", "nib.int", "qia.qa", "pif.gov.sa")
WIRE_HOSTS = ("businesswire.com", "prnewswire.com", "globenewswire.com", "accesswire.com", "newsfilecorp.com",
              "q4cdn.com", "q4ir.com", "gcs-web.com")
# Hosts whose first label marks a company's own investor, press or blog pages.
OWN_PREFIXES = ("ir.", "investor.", "investors.", "newsroom.", "press.", "blogs.")
# Company websites whose domain does not spell the company's name.
OWN_HOSTS = ("intc.com", "telekom.com", "se.com", "gs.com", "aboutamazon.com", "abc.xyz", "group.softbank", "x.ai",
             "1x.tech", "aramco.com", "adani.com", "adanienterprises.com", "infratil.com", "greenmountain.no",
             "nttdata.com", "generalatlantic.com", "milbank.com", "lw.com", "cahill.com", "mynewsdesk.com",
             "news.cision.com", "sttinfo.fi", "macquarie.com")
# What may follow a company's name in its own domain (nvidianews, intelcapital, samsungsem).
OWN_SUFFIXES = ("news", "group", "capital", "labs", "ai", "sem", "ir", "investors", "presse", "global")
# Words of company names too common to recognise a company's website by.
STOP_WORDS = {"group", "holdings", "electric", "electronics", "technology", "technologies", "systems", "industries",
              "capital", "cloud", "computing", "networks", "energy", "global", "international", "digital", "power",
              "research", "intelligence", "materials", "solutions", "semiconductor", "china", "japan", "korea",
              "national", "general", "advanced", "united", "first", "infrastructure", "partners", "robotics",
              "tech", "fortune", "design", "silicon", "asia", "finance", "news", "open", "data"}
OTHER_HOSTS = ("wikipedia.org", "dealroom.co", "crunchbase.com", "pitchbook.com", "tracxn.com", "sacra.com",
               "baxtel.com", "cbinsights.com", "stockanalysis.com", "companiesmarketcap.com", "github.com",
               "huggingface.co", "arxiv.org", "multinationales.org", "ground.news", "opencompute.org", "crefc.org")


def read(path: Path | str) -> list[dict]:
    """Read a CSV file as a list of dicts, an absent file as an empty list.

    Parameters
    ----------
    path : Path or str
        The file.

    Returns
    -------
    list of dict
        Its rows, every cell a string.
    """
    p = Path(path)
    if not osh.file_exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(name: str, header: list[str], rows: list[dict]) -> None:
    """Write one table of data/ with the csv module, UTF-8.

    Parameters
    ----------
    name : str
        File name inside data/.
    header : list of str
        Columns, in order.
    rows : list of dict
        The rows; missing keys are written empty.
    """
    with open(DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in header})
    osh.info(f"data/{name}: {len(rows)} rows")


def git(*args: str) -> str:
    """Run a git command in the repository and return what it prints.

    Parameters
    ----------
    *args : str
        The git subcommand and its arguments.

    Returns
    -------
    str
        The standard output.

    Raises
    ------
    AssertionError
        When git exits with a non-zero code (``osh.system`` checks it).
    """
    return osh.system(shlex.join(["git", "-C", str(ROOT), *args]))["out"]


def git_csv(rev: str, rel: str) -> list[dict] | None:
    """Read a table of data/ as it stood at one commit.

    Parameters
    ----------
    rev : str
        A git revision.
    rel : str
        Path inside data/.

    Returns
    -------
    list of dict or None
        The rows, or None when the file is absent at that commit.
    """
    try:
        out = git("show", f"{rev}:data/{rel}")
    except AssertionError:          # osh.system's verdict on a non-zero exit: no such file at that commit
        return None
    return list(csv.DictReader(io.StringIO(out)))


def lot_order() -> list[str]:
    """Batches in the order they apply; a later batch wins over an earlier one.

    Returns
    -------
    list of str
        Batch directory names of ``enrichissement/``.
    """
    return [x.strip() for x in open(ENR / "ordre_des_lots.txt", encoding="utf-8") if x.strip()]


def lot_date(lot: str) -> str:
    """Date on which a batch ran.

    Parameters
    ----------
    lot : str
        Batch name; ``census`` for the census of December 14.

    Returns
    -------
    str
        ISO date.
    """
    if lot == "census":
        return CENSUS_DATE
    # the zz2 and zz3 batches ran on 20 December, the zz4 to zz9 batches on 21 December
    if lot in DAY_20 or lot.startswith(("zz2_", "zz3_")):
        return "2026-12-20"
    if lot.startswith(("zz4_", "zz5_", "zz6_", "zz7_", "zz8_", "zz9_")):
        return "2026-12-21"
    return "2026-12-19"


def renumbering() -> dict[str, str]:
    """Final id of every provisional batch id (``E-…``, ``ES-…``, ``ED-…``).

    Returns
    -------
    dict
        Provisional id to final id.
    """
    return {r["ancien"]: r["nouveau"] for r in read(ENR / "renumbering.csv")}


def clean(text: str, lang: str = "en") -> str:
    """Bring a cell to the writing charters: no comma before « et » / "and", at most one colon, one line.

    « Corée du Sud » / "South Korea" is checked on the hand-written files, not rewritten here: titles such as the
    Korea Times or Korea Circuit keep their name.

    Parameters
    ----------
    text : str
        The cell.
    lang : str
        ``en`` or ``fr``.

    Returns
    -------
    str
        The cell, rewritten only where a rule breaks; quotations in « » or “ ” are left alone.
    """
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if not t:
        return t
    t = re.sub(r",\s+(et|and)\s", r" \1 ", t)
    t = re.sub(r"(^|[.;!?]\s+)(Et|And)\s+(\w)", lambda m: m.group(1) + m.group(3).upper(), t)
    # colons that punctuate (not those of URLs or times): keep the first, turn the others into semicolons
    pat = r"\s:\s" if lang == "fr" else r"(?<![\d/])(?<!https)(?<!http):\s"
    seen = 0

    def one(m: re.Match) -> str:
        nonlocal seen
        seen += 1
        return m.group(0) if seen == 1 else " ; " if lang == "fr" else "; "
    return re.sub(pat, one, t)


def host(url: str) -> str:
    """Lower-case host of a URL without ``www.``."""
    return urlparse((url or "").strip()).netloc.lower().removeprefix("www.")


def first_url(*texts: str) -> str:
    """First http(s) URL found in some texts, else an empty string."""
    for t in texts:
        m = re.search(r"https?://[^\s,;)\]»\"']+", t or "")
        if m:
            return m.group(0).rstrip(".")
    return ""


# --- inclusion ---------------------------------------------------------------------------------------------------


def census_rows() -> dict[str, dict]:
    """Rows of the consolidated census (``consolide/*.csv``), by company id."""
    out = {}
    for p in sorted(map(Path, osh.recursive_glob(PRIV / "consolide", "*.csv"))):
        if p.name == "journal.csv":
            continue
        for r in read(p):
            r["_file"] = p.name
            out.setdefault(r["id"], r)
    return out


# Elements of the reexaminations that name several companies, another id of the same company, or no company.
SPLIT = {"samca_box2bit_ingenostrum": ["samca", "box2bit", "ingenostrum"], "k2_zibido": ["k2_strategic"],
         "twelve_labs": ["twelvelabs"], "eni_khazna": [], "pays_restes_vides": [],
         "forbes_ai50_2026": [], "cbinsights_ai100_2026": []}


def reexamined() -> list[dict]:
    """Every row of every ``reexamen.csv``, in batch order, one row per company named in ``element``.

    Returns
    -------
    list of dict
        Rows with ``_lot``, ``_rank`` and ``_id`` (the company id the element names, empty for a flow, whether
        published (A, C, S ids) or provisional (E-, ES-, ED- ids)).
    """
    order = lot_order()
    out = []
    for lot in order:
        for r in read(ENR / lot / "reexamen.csv"):
            # the arithmetic reviews (zz11_calculs_*) keep another layout, one row per flow checked: not a reexamination
            if "element" not in r:
                continue
            el = r["element"].strip()
            if re.match(r"^(?:[ACS]\d+\b|E[SD]?-)", el) or "→" in el or " : " in el or el.startswith("flux "):
                ids = [""]
            else:
                el = re.sub(r"\s*\([^)]*\)", "", el)
                ids = [x.strip() for x in re.split(r"\s*[;,]\s*", el) if x.strip()]
                ids = [y for x in ids for y in SPLIT.get(x, [x])]
            # a batch may leave out a column of the common format (zz9_cit_sec has no motif_origine): empty then
            base = {k: "" for k in ("motif_origine", "verdict", "sources", "estimation", "explication")}
            for i in ids:
                out.append({**base, **r, "_lot": lot, "_rank": order.index(lot), "_id": i})
    return out


def report_lines(lot: str, cid: str) -> str:
    """Lines of a batch report that name a company id (table rows or bullets).

    Parameters
    ----------
    lot : str
        Batch name.
    cid : str
        Company id.

    Returns
    -------
    str
        The lines, pipes removed, joined by a space.
    """
    p = ENR / lot / "rapport.md"
    if not osh.file_exists(p):
        return ""
    keep = [ln for ln in p.read_text(encoding="utf-8").splitlines()
            if f"`{cid}`" in ln or re.match(rf"^\|\s*{re.escape(cid)}\s*\|", ln)]
    return " ".join(re.sub(r"\s*\|\s*", " | ", ln).strip(" |") for ln in keep)


def new_nodes() -> dict[str, dict]:
    """Companies added by the batches (``nodes_new.csv``) with their notes, by id; the first batch wins."""
    out = {}
    for lot in lot_order():
        notes = {r["id"]: r for r in read(ENR / lot / "nodes_new_notes.csv")}
        for r in read(ENR / lot / "nodes_new.csv"):
            if r["id"] not in out:
                n = notes.get(r["id"], {})
                out[r["id"]] = {"lot": lot, "layer_note": r.get("layer_note", ""),
                                "notes_en": n.get("notes_en", n.get("notes", "")), "notes_fr": n.get("notes_fr", ""),
                                "report": report_lines(lot, r["id"])}
    return out


def rule_from_text(layer: str, text: str) -> str:
    """Threshold rule a company passes, read from its texts by keyword.

    Parameters
    ----------
    layer : str
        Its layer in nodes.csv.
    text : str
        Its inclusion reason, notes and report lines, in any language.

    Returns
    -------
    str
        One of ``RULES``.
    """
    t = text.lower()
    if layer == "models":
        if re.search(r"releas|publi|open[- ]?(weight|source)|hugging|launched|lanc", t):
            return "models_release"
        if re.search(r"rais|lev|round|tour|series|valuation", t):
            return "models_raise"
        return "models_release" if "model" in t or "modèle" in t else "unknown"
    if layer == "compute":
        if re.search(r"\d\s*(mw|gw)\b", t):
            return "compute_mw"
        if re.search(r"tenant|locataire|colocation", t):
            return "compute_tenant"
        if re.search(r"usd|\$|financ|rais|lev|md|bn|loan|prêt|debt|dette", t):
            return "compute_funding"
        return "unknown"
    if layer == "hardware":
        if re.search(r"\d\s*%|20 %|règle des 20|share|part", t):
            return "hardware_share"
        if re.search(r"1 md\$|1 bn usd test|milliard|≥ 1 md|ai revenue", t):
            return "hardware_value"
        if re.search(r"market cap|capitalisation|valuation|value|valeur", t):
            return "hardware_exposure"
        return "unknown"
    if layer == "uses":
        if re.search(r"décision 65|decision 65|buys? on source|achète sur source", t):
            return "uses_buyer"
        if re.search(r"own|propre|trains|entraîn|règle de meta|meta rule", t):
            return "uses_own_model"
    if layer == "finance":
        # decision 81: a fund enters on at least 1 bn USD committed to tracked companies, equity or debt, on source
        return "finance_commitment"
    return "unknown"


def inclusion_dossiers() -> list[dict]:
    """Everything the private files say about why each company of nodes.csv is in.

    Returns
    -------
    list of dict
        One dossier per company, in the order of nodes.csv.
    """
    nodes = read(DATA / "nodes.csv")
    legacy = {r["id"] for r in git_csv(LEGACY, "nodes.csv") or []}
    cen, new = census_rows(), new_nodes()
    rx = {}
    for r in reexamined():
        if r["_id"]:
            rx.setdefault(r["_id"], []).append(r)
    ec = {r["id"]: r for r in read(ENR / "ecartes_recensement.csv")}
    out = []
    for n in nodes:
        i = n["id"]
        c = cen.get(i, {})
        d = {"id": i, "label": n["label"], "layer": n["layer"], "country": n["country"], "legacy": i in legacy,
             "entered_by": "legacy" if i in legacy else new[i]["lot"] if i in new else "census",
             "layer_note": n["layer_note"], "value": f'{n["value_measure"]} {n["value_bn_usd"]} ({n["value_date"]})',
             "value_source_url": n["value_source_url"]}
        if c:
            d["census"] = {k: c.get(k, "") for k in ("inclusion_reason", "statut", "statut_motif", "notes",
                                                     "ai_capacity_mw", "financing_bn_usd", "total_raised_bn_usd",
                                                     "provenance") if c.get(k)}
        if i in new:
            d["batch"] = {k: v for k, v in new[i].items() if v}
        if i in ec:
            d["dropped_by_census"] = {"reason_fr": ec[i]["statut_motif"], "notes": ec[i]["notes"]}
        if i in rx:
            d["reexamined"] = [{k: r[k] for k in ("_lot", "motif_origine", "verdict", "sources", "estimation",
                                                  "explication")} for r in rx[i]]
        out.append(d)
    return out


def inclusion() -> list[dict]:
    """Rows of data/inclusion.csv: the hand-written evidence when there is one, else the rules of this script."""
    hand = {r["id"]: r for r in read(CURATED / "inclusion.csv")}
    rows = []
    for d in inclusion_dossiers():
        h = hand.get(d["id"])
        if h:
            rule = h["inclusion_rule"] if h["inclusion_rule"] in RULES else "unknown"
            if d["legacy"]:
                rule = "legacy_80"
            rows.append({"id": d["id"], "inclusion_rule": rule,
                         "inclusion_evidence_en": clean(h["inclusion_evidence_en"], "en"),
                         "inclusion_evidence_fr": clean(h["inclusion_evidence_fr"], "fr"),
                         "estimated": "True" if h["estimated"] in ("True", "true", "1") else "False",
                         "source_url": h["source_url"].strip()})
            continue
        c, b = d.get("census", {}), d.get("batch", {})
        rx = d.get("reexamined", [])
        text_en = " ".join(x for x in (c.get("inclusion_reason", ""), b.get("notes_en", ""), d["layer_note"]) if x)
        text_fr = " ".join(x for x in (c.get("statut_motif", ""), b.get("notes_fr", ""), b.get("report", ""),
                                       " ".join(r["estimation"] for r in rx)) if x)
        rule = "legacy_80" if d["legacy"] else rule_from_text(d["layer"], text_en + " " + text_fr)
        est = any(r["verdict"] == "entre_sur_estimation" for r in rx) or bool(
            re.search(r"decision 59|décision 59|estimat", text_en + text_fr, re.IGNORECASE))
        rows.append({"id": d["id"], "inclusion_rule": rule, "inclusion_evidence_en": clean(text_en, "en"),
                     "inclusion_evidence_fr": clean(text_fr, "fr"), "estimated": str(est),
                     "source_url": first_url(c.get("notes", ""), text_en, text_fr) or d["value_source_url"]})
    return rows


# --- excluded ----------------------------------------------------------------------------------------------------


FLOW_OR_DEBT_ID = re.compile(r"^(?:[CDSA]\d+|E[SD]?-)")


def excluded_dossiers() -> list[dict]:
    """Every company examined and left out, with each decision taken on it, the last one last.

    The census drops (``ecartes_recensement.csv``, plus its public bodies and subsidiaries noted under a tracked
    company), the companies refused at review (``controle/nodes_retires.txt``) and the reexaminations of the batches
    are read in that order; a company of nodes.csv is never listed.

    Returns
    -------
    list of dict
        One dossier per company id.
    """
    nodes = {r["id"] for r in read(DATA / "nodes.csv")}
    cen = census_rows()
    dos: dict[str, dict] = {}

    def add(i: str, step: dict, **info: str) -> None:
        d = dos.setdefault(i, {"id": i, "decisions": []})
        for k, v in info.items():
            if v and not d.get(k):
                d[k] = v
        d["decisions"].append(step)

    for r in read(ENR / "ecartes_recensement.csv"):
        add(r["id"], {"lot": "census", "date": CENSUS_DATE, "verdict": "out", "reason_fr": r["statut_motif"],
                      "notes_en": r["notes"], "value_bn_usd": r["value_bn_usd"]},
            name=r["label"], country=r["country"], layer=r["layer"])
    for i, r in cen.items():
        if r["statut"] == "public" or r["statut"].startswith("note_sous:"):
            add(i, {"lot": "census", "date": CENSUS_DATE, "verdict": r["statut"], "reason_fr": r["statut_motif"],
                    "notes_en": r["notes"], "inclusion_reason": r["inclusion_reason"]},
                name=r["label"], country=r["country"], layer=r["layer"])
    rp = ENR / "controle" / "nodes_retires.txt"
    for i in (x.strip() for x in (rp.read_text().splitlines() if osh.file_exists(rp) else []) if x.strip()):
        add(i, {"lot": "controle", "date": "2026-12-19", "verdict": "refused_at_review"})
    for r in reexamined():
        # a batch also reopens flows and debt lines (C…, S…, A…, D…, E-…) in its reexamen.csv: not companies
        # a lender's note written from the debt table (motif "lenders.csv, …") is not a company left out either
        if r["motif_origine"].startswith("lenders.csv"):
            continue
        # a country marked as examined (verdict pays_examine, session q-5) is not a company left out
        if r["verdict"] == "pays_examine":
            continue
        # a note on a data cell ("cascade/finances.csv:…", "dependence/…") or a free label is not a company id either
        if re.search(r"[:/ ]", r["_id"]):
            continue
        if r["_id"] and not FLOW_OR_DEBT_ID.match(r["_id"]):
            add(r["_id"], {"lot": r["_lot"], "date": lot_date(r["_lot"]), "verdict": r["verdict"] or "reste_dehors",
                           "motif_origine": r["motif_origine"], "sources": r["sources"],
                           "estimation": r["estimation"], "explication": r["explication"]})
    for i, d in dos.items():
        c = cen.get(i)
        if c:
            for k, ck in (("name", "label"), ("country", "country"), ("layer", "layer")):
                d.setdefault(k, c[ck])
    # a company refused at review stays out whatever its batch said (Aolani, 28/12/2026: the batch let it in, the
    # review refused it); a refused company that enters later leaves nodes_retires.txt first
    refused = {x.strip() for x in (rp.read_text().splitlines() if osh.file_exists(rp) else []) if x.strip()}
    return [d for i, d in dos.items() if i not in nodes and (i in refused or d["decisions"][-1]["verdict"] not in
            ("entre", "entre_sur_estimation"))]


REOPEN = re.compile(r"à reprendre|à rouvrir|reste à reprendre|budget (de recherche )?(s'est )?épuisé|"
                    r"budget épuisé|plafond de recherche|recherche bloquée|aucune recherche possible", re.IGNORECASE)


def excluded() -> list[dict]:
    """Rows of data/excluded.csv: the hand-written reason when there is one, else the texts of the last decision."""
    hand = {r["id"]: r for r in read(CURATED / "excluded.csv")}
    # ids a batch wrote in its reexamen.csv as a note (a logo, a flow already written), not a company left out
    ip = CURATED / "excluded_ignore.txt"
    ignore = {x.strip() for x in (ip.read_text().splitlines() if osh.file_exists(ip) else []) if x.strip() and not x.startswith("#")}
    iso = {}
    for r in census_rows().values():
        iso[r["country"]] = r["pays"]
    rows = []
    for d in excluded_dossiers():
        if d["id"] in ignore:
            continue
        last = d["decisions"][-1]
        text = " ".join(last.get(k, "") for k in ("reason_fr", "estimation", "explication"))
        status = "to_reopen" if REOPEN.search(text) else "out"
        h = hand.get(d["id"], {})
        row = {"id": d["id"], "name": h.get("name") or d.get("name") or d["id"].replace("_", " ").title(),
               "country": h.get("country") or iso.get(d.get("country", ""), d.get("country", "")),
               "layer": h.get("layer") or d.get("layer", ""),
               "threshold_missed": h.get("threshold_missed", ""),
               "value_found": clean(h.get("value_found") or last.get("estimation", ""), "en"),
               "sources_searched": clean(h.get("sources_searched") or last.get("sources", ""), "en"),
               "reason_en": clean(h.get("reason_en") or last.get("notes_en", ""), "en"),
               "reason_fr": clean(h.get("reason_fr") or last.get("explication") or last.get("reason_fr", ""), "fr"),
               "examined_on": last["date"], "status": h.get("status") or status}
        rows.append(row)
    return sorted(rows, key=lambda r: (r["country"], r["id"]))


# --- flows evidence ----------------------------------------------------------------------------------------------


def verifications() -> dict[str, list[dict]]:
    """Every check of a flow, by final flow id, in batch order (the last one is the latest verdict).

    Returns
    -------
    dict
        Final flow id to its checks (``lot``, ``verdict``, ``citation``, ``scope``: ``citation_porte_sur`` of the
        check when the batch writes it, ``url``, ``date``: the ``checked_on`` of the check when the batch writes it,
        else the day of the batch).
    """
    order = lot_order()
    ren = renumbering()
    out: dict[str, list[dict]] = {}
    rank = {lot: k for k, lot in enumerate(order)}
    checks = []
    for lot in order:
        for r in read(ENR / lot / "verification.csv"):
            if r["fichier"] in ("flows_companies.csv", "flows_states.csv"):
                checks.append((rank[lot], lot, r["id"], r["verdict"], r["citation"],
                               (r.get("citation_porte_sur") or "").strip(), r["source_premiere_url"],
                               r.get("checked_on", "").strip() or lot_date(lot)))
    # the second reading of a sample (controle_croise.csv) came before the checks against the filings
    for r in read(ENR / "controle_croise.csv"):
        if r["_fichier"].endswith(("flows_companies.csv", "flows_states.csv")):
            checks.append((-1, "controle", r["flow_id"], r["verdict"], "", "", r["source_verifiee"],
                           lot_date("controle")))
    for _, lot, i, v, cit, scope, url, day in sorted(checks, key=lambda x: x[0]):
        out.setdefault(ren.get(i, i), []).append({"lot": lot, "verdict": v, "citation": cit, "scope": scope,
                                                  "url": url, "date": day})
    return out


def node_keys() -> set[str]:
    """Lower-case names of the companies of nodes.csv, for spotting a company's own website."""
    keys = set()
    for r in read(DATA / "nodes.csv"):
        first = re.sub(r"[^a-z0-9]", "", (r["label"].split() or [""])[0].lower())
        for k in (r["id"], r["id"].replace("_", ""), re.sub(r"[^a-z0-9]", "", r["label"].lower()), first,
                  r["id"].split("_")[0]):
            if len(k) >= 3 and k not in STOP_WORDS:
                keys.add(k)
    return keys


def source_type(url: str, proof: str, keys: set[str]) -> str:
    """Kind of a flow's source, from its proof status and the domain of its URL (rules in the module docstring)."""
    if proof == "estimated":
        return "estimate"
    h = host(url)
    if not h:
        return "other"
    if any(x in h for x in FILING_HOSTS):
        return "filing"
    if any(x in h for x in OTHER_HOSTS):
        return "other"
    if any(h.endswith(x.lstrip(".")) or x in h for x in OFFICIAL_HOSTS):
        return "official_text"
    parts = h.split(".")
    sld = parts[-3] if len(parts) >= 3 and parts[-2] in ("co", "com", "ne", "or") else parts[-2] if len(parts) > 1 else h
    names = {sld, sld.split("-")[0], sld.replace("-", "")}
    if names & keys or any(len(k) >= 4 and sld.startswith(k) and sld[len(k):] in OWN_SUFFIXES for k in keys):
        return "company_release"
    if any(x in h for x in WIRE_HOSTS) or h.startswith(OWN_PREFIXES) or any(h == x or h.endswith("." + x) for x in OWN_HOSTS):
        return "company_release"
    return "press"


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")
QUOTE = re.compile(r"“([^”]{12,})”|\"([^\"]{12,})\"|«\s*([^»]{12,}?)\s*»")


def quote_of(row: dict, checks: list[dict]) -> tuple[str, str]:
    """The sentence of the source and what it proves.

    Parameters
    ----------
    row : dict
        A row of ``flows_companies.csv`` or ``flows_states.csv``.
    checks : list of dict
        Its checks, from ``verifications``, oldest first.

    Returns
    -------
    tuple of str
        The latest check's quotation with its scope (``amount``, ``link`` or ``input`` from ``QUOTE_SCOPES``, empty
        when the check does not say), else the longest quotation of the calculation with an empty scope.
    """
    for c in reversed(checks):
        if c["citation"].strip():
            return re.sub(r"\s+", " ", c["citation"]).strip(), QUOTE_SCOPES.get(c.get("scope", ""), "")
    best = ""
    for col in ("calculation_en", "note_en", "calculation_fr", "note_fr"):
        for m in QUOTE.finditer(row.get(col, "")):
            q = next(g for g in m.groups() if g)
            # six words, or ten characters of a script written without spaces (Chinese, Japanese, Korean hanja)
            if (len(q.split()) >= 6 or len(CJK.findall(q)) >= 10) and len(q) > len(best):
                best = q
        if best:
            break
    return re.sub(r"\s+", " ", best).strip(), ""


def portee() -> dict:
    """What a quotation proves, written by a batch when no check gives it (``portee.csv``: flow_id, quote_of).

    Returns
    -------
    dict
        ``flow_id`` -> ``amount``, ``link`` or ``input``, the batches read in the order of ``ordre_des_lots.txt``, a later
        one winning.
    """
    out = {}
    for lot in lot_order():
        for r in read(ENR / lot / "portee.csv"):
            if r.get("quote_of", "") in ("amount", "link", "input"):
                out[r["flow_id"]] = r["quote_of"]
    return out


def flows_evidence() -> list[dict]:
    """Rows of data/flows_evidence.csv, company flows first, then public-money flows."""
    ver, keys, scopes = verifications(), node_keys(), portee()
    rows = []
    for name in ("flows_companies.csv", "flows_states.csv"):
        for r in read(DATA / name):
            ch = ver.get(r["flow_id"], [])
            last = ch[-1] if ch else None
            quote, scope = quote_of(r, ch)
            # a quotation whose check gives no scope takes the one a batch wrote in portee.csv
            if quote and not scope:
                scope = scopes.get(r["flow_id"], "")
            rows.append({"flow_id": r["flow_id"], "source_type": source_type(r["source_url"], r["proof"], keys),
                         "quote": quote, "quote_of": scope,
                         "verification": VERDICTS.get(last["verdict"], last["verdict"]) if last else "not_checked",
                         "checked_on": last["date"] if last else ""})
    return rows


# --- errata ------------------------------------------------------------------------------------------------------


def group_of(column: str, name: str) -> str | None:
    """Group of a substantive column (see ``GROUPS``), None for a note or a reworded text."""
    if f"{column}@{name}" in GROUPS["debt_layer"]:
        return "debt_layer"
    for g, cols in GROUPS.items():
        if column in cols:
            return g
    return None


def history(rel: str) -> list[tuple[str, str, dict]]:
    """Snapshots of a table of data/ since the census merge: commit, date, rows by id; the working tree last.

    Parameters
    ----------
    rel : str
        Path inside data/.

    Returns
    -------
    list of tuple
        (revision, ISO date, {id: row}).
    """
    col = next(c for r_, c, _ in TABLES.values() if r_ == rel)
    revs = git("rev-list", "--reverse", f"{BASE}^..HEAD", "--", f"data/{rel}").split()
    if BASE not in [r[:7] for r in revs]:
        revs = [BASE] + revs
    out = []
    for rev in revs:
        rows = git_csv(rev, rel)
        if rows is None:
            continue
        day = git("show", "-s", "--format=%ad", "--date=short", rev).strip()
        out.append((rev, day, {r[col]: r for r in rows}))
    # a change not yet committed is dated the day the tables are rebuilt
    out.append(("worktree", dt.datetime.now(dt.UTC).astimezone().date().isoformat(), {r[col]: r for r in read(DATA / rel)}))
    return out


def errata() -> list[dict]:
    """Rows of data/errata.csv: each substantive cell a checking batch changed on a published row."""
    order = lot_order()
    lots = [lot for lot in order if osh.file_exists(ENR / lot / "verification.csv")] + ["controle"]
    ren = renumbering()
    lender_source: dict[str, str] = {}
    for r in read(DATA / "debt" / "instruments.csv"):
        if r.get("lender_id") and r.get("source_url"):
            lender_source.setdefault(r["lender_id"], r["source_url"])
    verdict = {}
    for lot in lots:
        for r in read(ENR / lot / "verification.csv"):
            verdict[(lot, ren.get(r["id"], r["id"]))] = (r["verdict"], r["source_premiere_url"])
    for r in read(ENR / "controle_croise.csv"):
        verdict[("controle", ren.get(r["flow_id"], r["flow_id"]))] = (r["verdict"], r["source_verifiee"])
    hist = {rel: history(rel) for rel, _, _ in TABLES.values()}
    rows, seen = [], set()
    for lot in lots:
        for e in read(ENR / lot / "edits.csv"):
            if e["file"] not in TABLES:
                continue
            rel, _, ident = TABLES[e["file"]]
            g = "row" if e["column"] == "_supprimer" else group_of(e["column"], e["file"])
            if not g:
                continue
            i = ren.get(e["id"], e["id"])
            snaps = hist[rel]
            k_new = None
            for k, (_, _, rows_k) in enumerate(snaps):
                r = rows_k.get(i)
                if g == "row" and r is None and k and snaps[k - 1][2].get(i) is not None:
                    k_new = k
                    break
                if g != "row" and r is not None and r.get(e["column"], "").strip() == e["value"].strip():
                    k_new = k
                    break
            if not k_new:
                continue
            old = snaps[k_new - 1][2].get(i)
            if old is None:
                continue
            new = snaps[k_new][2].get(i)
            # the id must still name the same row (same parties) on both sides of the change
            if new is not None and e["column"] not in ident and any(old.get(c) != new.get(c) for c in ident):
                continue
            v, vurl = verdict.get((lot, i), ("", ""))
            if g == "row":
                what = " ".join(old.get(c, "") for c in ident) + " " + old.get("amount_text_en", old.get("amount_text", ""))
                key = (rel, i, "row")
                why_en, why_fr = WHY.get(v, WHY[""])
                reason_en, reason_fr = f"Row removed: {why_en}.", f"Ligne retirée : {why_fr}."
                ov, nv, column = re.sub(r"\s+", " ", what).strip(), "", "row"
            else:
                key = (rel, i, e["column"], e["value"].strip())
                why_en, why_fr = WHY.get(v, WHY[""])
                en, fr = WHAT[g]
                reason_en, reason_fr = f"{en} changed: {why_en}.", f"Changement {fr} : {why_fr}."
                ov, nv, column = old.get(e["column"], ""), e["value"], e["column"]
            if key in seen or ov.strip() == nv.strip():
                continue
            seen.add(key)
            # lenders.csv has no source: a lender's change rests on the source of its first instrument
            src = (new or {}).get("source_url") or (new or {}).get("value_source_url") or vurl or old.get(
                "source_url", "") or old.get("value_source_url", "") or (
                lender_source.get(i, "") if rel == "debt/lenders.csv" else "")
            rows.append({"table": rel, "row_id": i, "column": column, "old_value": ov, "new_value": nv,
                         "reason_en": clean(reason_en, "en"), "reason_fr": clean(reason_fr, "fr"),
                         "source_url": src, "date": snaps[k_new][1]})
    # controle/errata_raisons.csv (table, row_id, column, reason_en, reason_fr): a reason written by hand replaces the
    # generic one of the verdict
    own = {(r["table"], r["row_id"], r["column"]): r for r in read(ENR / "controle" / "errata_raisons.csv")}
    for r in rows:
        o = own.get((r["table"], r["row_id"], r["column"]))
        if o:
            r["reason_en"], r["reason_fr"] = o["reason_en"], o["reason_fr"]
    return sorted(rows, key=lambda r: (r["date"], r["table"], r["row_id"], r["column"]))


def main() -> None:
    """Write the four tables, or with ``--dossiers DIR`` the raw private material for writing the evidence by hand."""
    if "--dossiers" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--dossiers") + 1])
        osh.make_directory(out)
        for name, items in (("inclusion", inclusion_dossiers()), ("excluded", excluded_dossiers())):
            with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
                f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in items)
            osh.info(f"{out}/{name}.jsonl: {len(items)} dossiers")
        return
    write("inclusion.csv", ["id", "inclusion_rule", "inclusion_evidence_en", "inclusion_evidence_fr", "estimated",
                            "source_url"], inclusion())
    write("excluded.csv", ["id", "name", "country", "layer", "threshold_missed", "value_found", "sources_searched",
                           "reason_en", "reason_fr", "examined_on", "status"], excluded())
    write("flows_evidence.csv", ["flow_id", "source_type", "quote", "quote_of", "verification",
                                    "checked_on"], flows_evidence())
    write("errata.csv", ["table", "row_id", "column", "old_value", "new_value", "reason_en", "reason_fr", "source_url",
                         "date"], errata())


if __name__ == "__main__":
    init_logging()
    main()
