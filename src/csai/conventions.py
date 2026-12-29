"""Shared dataset conventions used across calculation, validation, and figure modules."""
from __future__ import annotations

import logging
import os

import os_helper as osh

KINDS = {"purchase", "investment"}
STATUS = {"active", "reduced", "announced", "mentioned", "talks", "past"}
CURRENT = {"active", "reduced", "announced"}
DATE_KINDS = {"announced", "signed", "closed", "filed", "reported", "awarded"}

REGIONS = {
    "usa": "USA",
    "canada": "Canada",
    "amerique_latine": "Latin America",
    "europe": "Europe",
    "golfe": "Gulf",
    "inde": "India",
    "chine": "China",
    "taiwan": "Taiwan",
    "coree": "South Korea",
    "japon": "Japan",
    "singapour": "Singapore",
    "asie_sud_est": "Southeast Asia",
    "israel": "Israel",
    "australie": "Australia and New Zealand",
    "russie": "Russia",
    "turquie": "Turkey",
    "asie_sud": "South Asia",
    "moyen_orient": "Middle East and Central Asia",
    "afrique": "Africa",
}

LAYERS = {
    "hardware": "matériel",
    "compute": "calcul",
    "models": "modèles",
    "uses": "usages",
    "finance": "finance",
}

# The date the study is computed at, the only place it is written: the stale values, the cascade (csai.cascade.T0)
# and the captions of the maps and the extra figures read it. CSAI_STUDY_DATE overrides it.
STUDY_DATE = os.environ.get("CSAI_STUDY_DATE", "2026-12-28")
STALE_YEARS = 2


def init_logging() -> None:
    """Send the log lines of os_helper to stdout as bare messages, the way the scripts printed them.

    Every command of the repository (``python -m csai.measures``, ``tools/check_data.py``…) calls it once before its
    work, then reports through ``osh.info``, ``osh.warning`` and ``osh.error``. Those write to the ``os_helper``
    logger; the helpers themselves (``osh.system``, ``osh.make_directory``, ``osh.temporary_folder``…) narrate each
    call on its child loggers (``os_helper.system_utils``…), one line per logo drawn: the children keep their
    warnings and errors only.
    """
    osh.init_logging(log_format="%(message)s", use_colors=False)
    for name in list(logging.root.manager.loggerDict):
        if name.startswith("os_helper."):
            logging.getLogger(name).setLevel(logging.WARNING)
