"""Nearest Wayback Machine copy of every source cited by the flows and the debt instruments.

Run from the repository root: ``python tools/archive_sources.py``. Reads the ``source_url`` and ``date_source_url``
columns of data/flows_companies.csv, data/flows_states.csv and data/debt/instruments.csv, keeps each distinct
http(s) address once, then asks the Wayback Machine availability API
(``https://archive.org/wayback/available?url=...``) for the closest existing copy. It writes data/archive.csv, one
row per address:

- ``url``: the cited address;
- ``archive_url``: the closest copy in the Wayback Machine, empty when there is none;
- ``archive_timestamp``: its capture time, ``YYYYMMDDhhmmss`` as the Wayback Machine gives it;
- ``status``: ``archived``, ``none`` (no copy) or ``error`` (no answer after the retries);
- ``checked_on``: the day of the check.

The script only reads existing copies: it never asks for a new capture (Save Page Now). It sends one request at a
time with a random pause of 1.5 to 4 s between two requests and an honest User-Agent. On a refusal (429, 503, a
timeout or a connection error) it waits ``uniform(0, min(300, 5 * 2**k))`` seconds, never less than
``Retry-After``, at most five attempts; after five failed attempts on one address it stops and keeps what is done.
Each row is written as soon as it is known, so a second run resumes where the first stopped (rows marked ``error``
are tried again).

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
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [ROOT / "data" / "flows_companies.csv", ROOT / "data" / "flows_states.csv",
           ROOT / "data" / "debt" / "instruments.csv"]
COLUMNS = ("source_url", "date_source_url")
OUT = ROOT / "data" / "archive.csv"
FIELDS = ["url", "archive_url", "archive_timestamp", "status", "checked_on"]
API = "https://archive.org/wayback/available?url="
USER_AGENT = ("does-ai-money-go-round-in-circles/1.0 (research study; source archive check; "
              "contact warithmetics@deraison.ai)")
CHECKED_ON = "2026-12-20"
MAX_ATTEMPTS = 5


def cited_urls() -> list[str]:
    """Distinct http(s) addresses cited by the three tables, in order of first appearance.

    Returns
    -------
    list of str
        Each address once; values that are not http(s) addresses (a note left in a URL column) are dropped.
    """
    seen: dict[str, None] = {}
    for path in SOURCES:
        with path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                for col in COLUMNS:
                    url = (row.get(col) or "").strip()
                    if url.startswith(("http://", "https://")) and " " not in url:
                        seen.setdefault(url, None)
    return list(seen)


def done_rows() -> dict[str, dict[str, str]]:
    """Rows already written by an earlier run, keyed by address.

    Returns
    -------
    dict
        Address to row; empty when data/archive.csv does not exist yet.
    """
    if not OUT.exists():
        return {}
    with OUT.open(newline="", encoding="utf-8") as f:
        return {r["url"]: r for r in csv.DictReader(f)}


def lookup(url: str) -> dict[str, str] | None:
    """Ask the availability API for the closest copy of one address.

    Parameters
    ----------
    url : str
        The cited address.

    Returns
    -------
    dict or None
        The row for data/archive.csv, or None after five refused or failed attempts.
    """
    request = urllib.request.Request(API + urllib.parse.quote(url, safe=""), headers={"User-Agent": USER_AGENT})
    for k in range(MAX_ATTEMPTS):
        retry_after = 0.0
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.load(response)
            closest = (data.get("archived_snapshots") or {}).get("closest") or {}
            if closest.get("available") and closest.get("url"):
                return {"url": url, "archive_url": closest["url"].replace("http://web.archive.org", "https://web.archive.org"),
                        "archive_timestamp": closest.get("timestamp", ""), "status": "archived",
                        "checked_on": CHECKED_ON}
            return {"url": url, "archive_url": "", "archive_timestamp": "", "status": "none",
                    "checked_on": CHECKED_ON}
        except urllib.error.HTTPError as e:
            header = e.headers.get("Retry-After") if e.headers else None
            retry_after = float(header) if header and header.isdigit() else 0.0
            print(f"HTTP {e.code} on {url}", file=sys.stderr, flush=True)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
            print(f"{type(e).__name__} on {url}: {e}", file=sys.stderr, flush=True)
        if k + 1 < MAX_ATTEMPTS:
            wait = max(retry_after, 0.0) + random.uniform(0, min(300, 5 * 2 ** k))
            print(f"  attempt {k + 1} failed, waiting {wait:.0f} s", file=sys.stderr, flush=True)
            time.sleep(wait)
    return None


def main() -> int:
    """Check every cited address not yet archived, write data/archive.csv row by row.

    Returns
    -------
    int
        0 when every address has an answer, 1 when the run stopped after five failed attempts.
    """
    urls = cited_urls()
    rows = done_rows()
    todo = [u for u in urls if u not in rows or rows[u]["status"] == "error"]
    print(f"{len(urls)} addresses, {len(urls) - len(todo)} already checked, {len(todo)} to check", flush=True)
    start = time.monotonic()
    stopped = False
    for i, url in enumerate(todo, 1):
        row = lookup(url)
        if row is None:
            rows[url] = {"url": url, "archive_url": "", "archive_timestamp": "", "status": "error",
                         "checked_on": CHECKED_ON}
            stopped = True
        else:
            rows[url] = row
        ordered = [rows[u] for u in urls if u in rows]
        tmp = OUT.with_suffix(".csv.tmp")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(ordered)
        tmp.replace(OUT)
        if i % 25 == 0 or stopped:
            print(f"{i}/{len(todo)} done, {time.monotonic() - start:.0f} s", flush=True)
        if stopped:
            print("five failed attempts in a row: stopping, run again later to resume", file=sys.stderr)
            return 1
        if i < len(todo):
            time.sleep(random.uniform(1.5, 4.0))
    counts: dict[str, int] = {}
    for r in rows.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"finished in {time.monotonic() - start:.0f} s: {counts}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
