"""The results stay those of the published study: every file of results/ is recomputed and compared with its hash.

``tests/results.sha256`` holds the SHA-256 of every file of ``results/`` as published. The test recomputes them all
(``make all``, ``make dependence``, ``make cascade`` without their figures) and compares. The Monte Carlo draws,
recomputed, must match the published files to a relative 1e-9 instead of to the byte. A change of a result that is
meant becomes a new line of that file, written by ``make manifest``; review reads it like any other change.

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
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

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
    for p in sorted((ROOT / "results").rglob("*")):
        if p.is_file():
            out[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


# The Monte Carlo draws go through exp and log, whose last bit differs between the libm of macOS and of Linux: even
# written to twelve significant digits, a few of their numbers fall on the other side of a rounding. Recomputed, these
# files must match the published ones to a relative 1e-9 instead of to the byte; the published files keep their hash.
FLOAT_NOISE = re.compile(r"results/tables/montecarlo_H\d_(zero|impute)\.csv")


def same_numbers(published: bytes, recomputed: bytes) -> bool:
    """Return True when two CSV files hold the same columns, the same text and the same numbers to a relative 1e-9.

    Parameters
    ----------
    published, recomputed : bytes
        The two files.

    Returns
    -------
    bool
        True when they match.
    """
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
    disk = (ROOT / path).read_bytes() if (ROOT / path).is_file() else b""
    head = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True).stdout
    return next((b for b in (disk, head) if hashlib.sha256(b).hexdigest() == digest), None)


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
    print(f"wrote {MANIFEST.relative_to(ROOT)}")
