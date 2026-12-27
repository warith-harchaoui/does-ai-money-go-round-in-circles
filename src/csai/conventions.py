"""Shared dataset conventions used across calculation, validation, and figure modules."""
from __future__ import annotations

import os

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
STUDY_DATE = os.environ.get("CSAI_STUDY_DATE", "2026-12-27")
STALE_YEARS = 2
