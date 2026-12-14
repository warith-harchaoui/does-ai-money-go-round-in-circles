"""The results stay those of the published study: every file of results/ is recomputed and compared with its hash.

``tests/results.sha256`` holds the SHA-256 of every file of ``results/`` as published. The test recomputes them all
(``make all``, ``make cascade``, ``make dependence`` without their figures) and compares. A change of a result that
is meant becomes a new line of that file, written by ``make manifest``; review reads it like any other change.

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
import os
import subprocess
import sys
from pathlib import Path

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


def test_results_unchanged():
    """Recompute every result from data/ and find each file of results/ with its published hash."""
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    for mod in ("csai.measures", "csai.debt", "csai.cascade", "csai.dependence"):
        subprocess.run([sys.executable, "-m", mod], cwd=ROOT, env=env, check=True, capture_output=True)
    want = dict(line.split("  ", 1)[::-1] for line in MANIFEST.read_text().splitlines() if line.strip())
    got = digests()
    changed = sorted(k for k in want if got.get(k) != want[k])
    extra = sorted(set(got) - set(want))
    assert not changed and not extra, f"changed: {changed}; not in the manifest: {extra}"


if __name__ == "__main__":
    # python tests/test_results_unchanged.py writes the manifest from results/ as it stands (make manifest)
    MANIFEST.write_text("".join(f"{h}  {p}\n" for p, h in digests().items()))
    print(f"wrote {MANIFEST.relative_to(ROOT)}")
