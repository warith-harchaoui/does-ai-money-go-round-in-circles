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

By default the script only reads existing copies. ``--save`` asks Save Page Now (``https://web.archive.org/save/...``)
for a new capture of every address marked ``none``, one at a time with a random pause of 8 to 15 s, and writes
nothing to data/: each address captured or refused goes to the journal given by ``--journal`` (default
``archive_save.log`` in the working directory), which a second run reads to resume (an address marked ``failed`` there is skipped). ``--recheck`` then asks the
availability API again for the addresses marked ``none``, with ``--checked-on`` as the day of the check, so the
new captures enter data/archive.csv. Without ``--save`` it sends one request at a time with a random pause of 1.5
to 4 s between two requests and an honest User-Agent. On a refusal (429, 503, a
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

import argparse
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
SAVE = "https://web.archive.org/save/"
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


def save(url: str) -> str | None:
    """Ask Save Page Now for a new capture of one address.

    Parameters
    ----------
    url : str
        The cited address.

    Returns
    -------
    str or None
        ``saved`` when the capture was accepted, ``refused`` when the archive answers that it cannot capture this
        page (HTTP 4xx other than 429), ``failed`` after two HTTP 520 to 530 answers (the archive could not reach the
        page's site), None after five refused or failed attempts.
    """
    request = urllib.request.Request(SAVE + url, headers={"User-Agent": USER_AGENT})
    origin_errors = 0
    for k in range(MAX_ATTEMPTS):
        retry_after = 0.0
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                response.read(1024)
            return "saved"
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code != 429:
                print(f"HTTP {e.code} on {url}: not capturable", file=sys.stderr, flush=True)
                return "refused"
            if 520 <= e.code <= 530:
                origin_errors += 1
                if origin_errors >= 2:
                    print(f"HTTP {e.code} twice on {url}: the archive cannot fetch it", file=sys.stderr, flush=True)
                    return "failed"
            header = e.headers.get("Retry-After") if e.headers else None
            retry_after = float(header) if header and header.isdigit() else 0.0
            print(f"HTTP {e.code} on {url}", file=sys.stderr, flush=True)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"{type(e).__name__} on {url}: {e}", file=sys.stderr, flush=True)
        if k + 1 < MAX_ATTEMPTS:
            wait = max(retry_after, 60.0 if k == 0 else 0.0) + random.uniform(0, min(300, 5 * 2 ** k))
            print(f"  attempt {k + 1} failed, waiting {wait:.0f} s", file=sys.stderr, flush=True)
            time.sleep(wait)
    return None


def save_all(journal: Path) -> int:
    """Ask Save Page Now for every address marked ``none``, resuming from the journal.

    Parameters
    ----------
    journal : Path
        Tab-separated journal (address, outcome); addresses already in it are skipped.

    Returns
    -------
    int
        0 when every address has an outcome, 1 when the run stopped (five failed attempts on one address, or three
        addresses in a row the archive could not fetch, a sign that the trouble is on its side).
    """
    rows = done_rows()
    done = set()
    if journal.exists():
        done = {line.split("\t", 1)[0] for line in journal.read_text(encoding="utf-8").splitlines() if line}
    todo = [u for u, r in rows.items() if r["status"] == "none" and u not in done]
    print(f"{len(todo)} addresses to capture, {len(done)} already in the journal", flush=True)
    start = time.monotonic()
    failed_in_a_row = 0
    for i, url in enumerate(todo, 1):
        outcome = save(url)
        if outcome is None:
            print("five failed attempts in a row: stopping, run again later to resume", file=sys.stderr)
            return 1
        failed_in_a_row = failed_in_a_row + 1 if outcome == "failed" else 0
        if failed_in_a_row >= 3:
            print("three addresses in a row could not be fetched: stopping, run again later", file=sys.stderr)
            return 1
        with journal.open("a", encoding="utf-8") as f:
            f.write(f"{url}\t{outcome}\n")
        if i % 10 == 0:
            print(f"{i}/{len(todo)} done, {time.monotonic() - start:.0f} s", flush=True)
        if i < len(todo):
            time.sleep(random.uniform(8.0, 15.0))
    print(f"finished in {time.monotonic() - start:.0f} s", flush=True)
    return 0


def main(recheck: bool = False) -> int:
    """Check every cited address not yet archived, write data/archive.csv row by row.

    Parameters
    ----------
    recheck : bool
        Also check again the addresses marked ``none`` (after a ``--save`` run).

    Returns
    -------
    int
        0 when every address has an answer, 1 when the run stopped after five failed attempts.
    """
    urls = cited_urls()
    rows = done_rows()
    todo = [u for u in urls if u not in rows or rows[u]["status"] == "error"
            or (recheck and rows[u]["status"] == "none")]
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
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--save", action="store_true", help="ask Save Page Now for the addresses marked none")
    parser.add_argument("--journal", default="archive_save.log", help="journal of --save (resumable)")
    parser.add_argument("--recheck", action="store_true", help="check the addresses marked none again")
    parser.add_argument("--checked-on", default=CHECKED_ON, help="day of the check written to data/archive.csv")
    args = parser.parse_args()
    CHECKED_ON = args.checked_on
    sys.exit(save_all(Path(args.journal)) if args.save else main(recheck=args.recheck))
