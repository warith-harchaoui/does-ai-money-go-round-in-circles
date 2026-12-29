"""Download again the XBRL company facts of the SEC that the tools read from data/sec/.

Run from the repository root: ``python tools/fetch_sec.py`` (every filer) or ``python tools/fetch_sec.py nvidia
oracle`` (the files named, without ``.json``). For each filer of ``tools/cascade_finances.py`` (``FILERS``),
``tools/sec_cash.py`` (``CIK``) and ``tools/vendor_survival.py`` (``CIK``), it fetches

    https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json

(the CIK padded to ten digits), writes it to ``data/sec/<name>.json`` and records the download in
``data/sec/SOURCES.csv``: ``local_name``, ``cik``, ``url``, ``accessed`` (UTC date), ``bytes`` and ``sha256``.

The SEC asks every automated client to name itself in its User-Agent and to stay under ten requests a second
(https://www.sec.gov/os/accessing-edgar-data). The script sends one request at a time, with a random pause of 1.5 to
4 s between two requests, and a User-Agent that names the author. On a refusal (403, 429, 503, a timeout or a
connection error) it stops sending, waits ``uniform(0, min(300, 5 * 2**k))`` seconds (never less than
``Retry-After``) and tries the same file again, five attempts at most; after the fifth it stops and keeps what is
done. A file is replaced only once its download is complete and parses as JSON.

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
import hashlib
import importlib.util
import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import os_helper as osh

# Repository root (this file lives in tools/), the folder of the company facts and its record of downloads.
ROOT = Path(__file__).resolve().parents[1]
SEC = ROOT / "data" / "sec"
SOURCES = SEC / "SOURCES.csv"
URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
# The SEC requires a User-Agent that names who sends the request and how to reach them.
USER_AGENT = "Warith Harchaoui warithmetics@deraison.ai"
# Pause between two requests (seconds, drawn uniformly), and the backoff after a refusal: full jitter, base 5 s,
# cap 300 s, five attempts at most.
PAUSE = (1.5, 4.0)
BASE, CAP, ATTEMPTS = 5.0, 300.0, 5
# HTTP statuses read as a refusal or an overload, worth waiting for; any other error stops at once.
RETRY_STATUS = {403, 429, 500, 502, 503, 504}
FIELDS = ["local_name", "cik", "url", "accessed", "bytes", "sha256"]


def _module(name: str):
    """Load one script of ``tools/`` as a module, without running its ``main``."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def filers() -> dict[str, int]:
    """Return every file of ``data/sec/`` the tools read, with its CIK.

    Returns
    -------
    dict of str to int
        File name without ``.json`` (``alphabet`` for Google) to the SEC's company number, merged from the three tools.

    Raises
    ------
    ValueError
        When two tools give one file two different CIKs.
    """
    out: dict[str, int] = {}
    pairs = [(f, c) for f, c in _module("cascade_finances").FILERS.values()]
    pairs += list(_module("sec_cash").CIK.items()) + list(_module("vendor_survival").CIK.items())
    for name, cik in pairs:
        if out.setdefault(name, cik) != cik:
            raise ValueError(f"{name}: CIK {out[name]} and {cik}")
    return dict(sorted(out.items()))


def get(url: str) -> bytes:
    """Fetch one URL, waiting with jitter after a refusal.

    Parameters
    ----------
    url : str
        The address.

    Returns
    -------
    bytes
        The body of the answer.

    Raises
    ------
    RuntimeError
        After ``ATTEMPTS`` refused attempts, or at once on an error that waiting does not cure (a 404).
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
    for k in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS:
                raise RuntimeError(f"{url}: HTTP {e.code}") from e
            floor = float(e.headers.get("Retry-After", 0) or 0) if e.headers.get("Retry-After", "").isdigit() else 0.0
            why = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            floor, why = 0.0, type(e).__name__
        # Full jitter: a uniform wait up to the capped exponential, never shorter than Retry-After.
        wait = max(floor, random.uniform(0, min(CAP, BASE * 2 ** k)))
        osh.warning(f"  refused ({why}), attempt {k + 1}/{ATTEMPTS}; waiting {wait:.0f} s")
        time.sleep(wait)
    raise RuntimeError(f"{url}: refused {ATTEMPTS} times, stopped")


def record(rows: dict[str, dict]) -> None:
    """Write ``data/sec/SOURCES.csv``, one row per file, sorted by name.

    Parameters
    ----------
    rows : dict of str to dict
        File name to its row (the columns of ``FIELDS``).
    """
    with SOURCES.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])


def main(argv: list[str]) -> int:
    """Download the files named on the command line (all of them by default) and record each download.

    Parameters
    ----------
    argv : list of str
        File names without ``.json``; empty for every filer.

    Returns
    -------
    int
        0 when every file was downloaded, 1 when the script stopped early.
    """
    todo = filers()
    unknown = [a for a in argv if a not in todo]
    if unknown:
        osh.error(f"unknown filers {unknown}; known: {list(todo)}")
        return 1
    if argv:
        todo = {k: todo[k] for k in argv}
    osh.make_directory(SEC)
    rows = {}
    if osh.file_exists(SOURCES):
        with SOURCES.open(encoding="utf-8") as f:
            rows = {r["local_name"]: r for r in csv.DictReader(f)}
    for n, (name, cik) in enumerate(todo.items()):
        if n:
            time.sleep(random.uniform(*PAUSE))
        url = URL.format(cik=cik)
        osh.info(f"{name}: {url}")
        try:
            body = get(url)
            json.loads(body)
        except (RuntimeError, ValueError) as e:
            osh.error(f"stopped: {e}")
            record(rows)
            return 1
        # Write to a temporary file, then replace: an interrupted download never leaves half a file.
        tmp = SEC / f".{name}.json.part"
        tmp.write_bytes(body)
        tmp.replace(SEC / f"{name}.json")
        rows[f"{name}.json"] = {"local_name": f"{name}.json", "cik": cik, "url": url,
                                    "accessed": dt.datetime.now(dt.UTC).date().isoformat(),
                                    "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
        record(rows)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    sys.exit(main(sys.argv[1:]))
