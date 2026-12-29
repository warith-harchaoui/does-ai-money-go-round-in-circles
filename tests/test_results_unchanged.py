"""The results stay those of the published study: every file of results/ is recomputed and compared with its hash.

``tests/results.sha256`` holds the SHA-256 of every file of ``results/`` as published. The test recomputes them all
(``make all``, ``make dependence``, ``make cascade`` without their figures) and compares. The Monte Carlo draws,
recomputed, must match the published files to a relative 1e-9 instead of to the byte; ``results/debt.json``, which
rounds numbers read from them, to one unit of each number's last decimal. The test is marked slow: ``make test`` runs
it, ``make test-fast`` (the CI of every push) leaves it to the daily CI. A change of a result that is
meant becomes a new line of that file, written by ``make manifest``; review reads it like any other change.
Every table of ``src/csai`` is written at twelve significant digits: at full precision the last bit of a sum
differs between macOS and Linux.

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

import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np
import os_helper as osh
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests" / "results.sha256"


def digests() -> dict[str, str]:
    """Return the SHA-256 of every file under ``results/``, keyed by its path relative to the repository.

    Returns
    -------
    dict[str, str]
        Path to hexadecimal digest, sorted by path.
    """
    out = {}
    # sorted as paths, not strings ("a/b" before "a-b"), the order the manifest was written in
    for p in sorted(map(Path, osh.recursive_glob(ROOT / "results", "*"))):
        if osh.file_exists(p):
            out[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


# The Monte Carlo draws go through exp and log, whose last bit differs between the libm of macOS and of Linux: even
# written to twelve significant digits, a few of their numbers fall on the other side of a rounding. Recomputed, these
# files must match the published ones to a relative 1e-9 instead of to the byte; the published files keep their hash.
# results/debt.json rounds shares read from these draws, so a rounding can flip there too (same_json).
FLOAT_NOISE = re.compile(r"results/tables/montecarlo_H\d_(zero|impute)\.csv|results/debt\.json")


def same_json(published: bytes, recomputed: bytes) -> bool:
    """Return True when two JSON files hold the same keys and text, their numbers apart by a rounding at most.

    ``results/debt.json`` rounds shares read from the Monte Carlo exposures (``exposure_sellers_H1.csv``), whose last
    bit differs between macOS and Linux: a number can fall on the other side of its rounding. Each recomputed number
    must then lie within one unit of the last decimal the published number writes, or to a relative 1e-9.

    Parameters
    ----------
    published, recomputed : bytes
        The two files.

    Returns
    -------
    bool
        True when they match.
    """
    def same(a, b) -> bool:
        if isinstance(a, dict):
            return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
        if isinstance(a, list):
            return isinstance(b, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        if isinstance(a, Decimal) and isinstance(b, (Decimal, int)) and not isinstance(b, bool):
            ulp = Decimal(1).scaleb(min(a.as_tuple().exponent, 0))
            return abs(a - b) <= ulp or math.isclose(a, b, rel_tol=1e-9)
        if isinstance(a, int) and isinstance(b, Decimal) and not isinstance(a, bool):
            return same(b, a)
        if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
            return True
        return a == b and type(a) is type(b)
    return same(json.loads(published, parse_float=Decimal), json.loads(recomputed, parse_float=Decimal))


def same_numbers(published: bytes, recomputed: bytes) -> bool:
    """Return True when two CSV files (JSON files through :func:`same_json`) hold the same columns, the same text and the same numbers to a relative 1e-9.

    Parameters
    ----------
    published, recomputed : bytes
        The two files.

    Returns
    -------
    bool
        True when they match.
    """
    if published.lstrip()[:1] in (b"{", b"["):
        return same_json(published, recomputed)
    a, b = pd.read_csv(io.BytesIO(published)), pd.read_csv(io.BytesIO(recomputed))
    if list(a.columns) != list(b.columns) or a.shape != b.shape:
        return False
    num = a.select_dtypes("number").columns
    if not a.drop(columns=num).equals(b.drop(columns=num)):
        return False
    return bool(np.allclose(a[num].to_numpy(float), b[num].to_numpy(float), rtol=1e-9, atol=0.0, equal_nan=True))


def published_bytes(path: str, digest: str) -> bytes | None:
    """Return the published content of a file of results/: the file on disk, or its committed version in git.

    ``make all`` run before the test rewrites the Monte Carlo draws, so the file on disk no longer holds the
    published bytes on Linux; the committed version still does.

    Parameters
    ----------
    path : str
        The path relative to the repository.
    digest : str
        Its SHA-256 in the manifest.

    Returns
    -------
    bytes or None
        The first of the two whose hash is ``digest``, or None when neither is.
    """
    disk = (ROOT / path).read_bytes() if osh.file_exists(ROOT / path) else b""
    head = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, check=False).stdout
    return next((b for b in (disk, head) if hashlib.sha256(b).hexdigest() == digest), None)


@pytest.mark.slow
def test_results_unchanged():
    """Recompute every result from data/ and find each file of results/ with its published hash."""
    want = dict(line.split("  ", 1)[::-1] for line in MANIFEST.read_text().splitlines() if line.strip())
    published = {p: published_bytes(p, want[p]) for p in want if FLOAT_NOISE.fullmatch(p)}
    stale = sorted(p for p, b in published.items() if b is None)
    assert not stale, f"differs from the manifest before recomputing: {stale}"
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    # csai.cascade reads the stress test that csai.dependence writes, so the dependence runs first
    for mod in ("csai.measures", "csai.debt", "csai.dependence", "csai.cascade"):
        subprocess.run([sys.executable, "-m", mod], cwd=ROOT, env=env, check=True, capture_output=True)
    got = digests()
    changed = sorted(k for k in want if got.get(k) != want[k]
                     and not (k in published and same_numbers(published[k], (ROOT / k).read_bytes())))
    extra = sorted(set(got) - set(want))
    assert not changed and not extra, f"changed: {changed}; not in the manifest: {extra}"

if __name__ == "__main__":
    # python tests/test_results_unchanged.py writes the manifest from results/ as it stands (make manifest)
    MANIFEST.write_text("".join(f"{h}  {p}\n" for p, h in digests().items()))
    sys.path.insert(0, str(ROOT / "src"))
    from csai.conventions import init_logging
    init_logging()
    osh.info(f"wrote {MANIFEST.relative_to(ROOT)}")


def test_every_table_is_written_at_twelve_digits():
    """A table written at full precision differs in its last bit between macOS and Linux and fails the daily hash."""
    bare = []
    for p in sorted((ROOT / "src" / "csai").glob("*.py")):
        s = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\.to_csv\(", s):
            depth, k = 1, m.end()
            while depth:
                depth += {"(": 1, ")": -1}.get(s[k], 0)
                k += 1
            if 'float_format="%.12g"' not in s[m.end():k]:
                bare.append(f"{p.name}:{s.count(chr(10), 0, m.start()) + 1}")
    assert not bare, f"to_csv without float_format=\"%.12g\": {bare}"


def test_every_written_number_has_at_most_twelve_digits():
    """pandas skips float_format on a column of dtype object, so the written tables are read back as well."""
    number = re.compile(r"(?<![\w.])-?\d+\.\d+(?:e[-+]?\d+)?(?![\w.])")
    long = []
    for p in sorted(map(Path, osh.recursive_glob(ROOT / "results", "*.csv"))):
        for line in p.read_text(encoding="utf-8").splitlines()[1:]:
            for t in number.findall(line):
                digits = t.lstrip("-").split("e")[0].replace(".", "").lstrip("0")
                if len(digits) > 12:
                    long.append(f"{p.relative_to(ROOT)}: {t}")
    assert not long, f"{len(long)} numbers written past twelve digits, first {long[:3]}"
