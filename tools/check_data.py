"""Consistency checks on the tables of data/: run ``make check`` (or ``python tools/check_data.py``).

Every flow links known actors, has a source, a valid kind and status, and an amount that parses into the numeric
columns stored beside it. Exits with an error on the first table that fails.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from csai.amounts import parse  # noqa: E402

KINDS = {"purchase", "investment"}
STATUS = {"active", "reduced", "announced", "mentioned", "talks", "past"}
CURRENT = {"active", "reduced", "announced"}
problems: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        problems.append(msg)


def same(a: float, b: float) -> bool:
    if (a is None or (isinstance(a, float) and math.isnan(a))) and (b is None or (isinstance(b, float) and math.isnan(b))):
        return True
    a = 0.0 if a is None or (isinstance(a, float) and math.isnan(a)) else float(a)
    b = 0.0 if b is None or (isinstance(b, float) and math.isnan(b)) else float(b)
    return abs(a - b) < 1e-6


def flows(path: str, actor_cols: tuple[str, ...]) -> None:
    f = pd.read_csv(ROOT / "data" / path)
    nodes = set(pd.read_csv(ROOT / "data" / "nodes.csv").id)
    check(f.flow_id.is_unique, f"{path}: duplicate flow_id")
    for col in actor_cols:
        bad = f[~f[col].isin(nodes)]
        if col == "company":
            bad = bad[~bad[col].isin({"etats_unis", "campus"})]
        check(bad.empty, f"{path}: unknown {col} in {list(bad.flow_id)[:5]}")
    check(f.kind.isin(KINDS).all(), f"{path}: unknown kind")
    check(f.status.isin(STATUS).all(), f"{path}: unknown status")
    check((f.current == f.status.isin(CURRENT)).all(), f"{path}: current does not match status")
    nosrc = f[~f.source_url.astype(str).str.startswith("http")]
    check(nosrc.empty, f"{path}: missing source_url in {list(nosrc.flow_id)[:5]}")
    for r in f.itertuples():
        try:
            a = parse(r.amount_text_en).as_dict()
        except ValueError as e:
            problems.append(f"{path}: {r.flow_id} amount does not parse: {e}")
            continue
        for k in ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid", "yearly_high"):
            check(same(a[k], getattr(r, k)), f"{path}: {r.flow_id} {k} differs from its amount text")
        check(a["proof"] == r.proof, f"{path}: {r.flow_id} proof differs from its amount text")
    print(f"{path}: {len(f)} rows checked")


def debt() -> None:
    d = pd.read_csv(ROOT / "data" / "debt" / "instruments.csv")
    check(d.debt_id.is_unique, "debt/instruments.csv: duplicate debt_id")
    nosrc = d[~d.source_url.astype(str).str.startswith("http")]
    check(nosrc.empty, f"debt/instruments.csv: missing source_url in {list(nosrc.debt_id)[:5]}")
    for r in d.itertuples():
        try:
            parse(r.amount_text)
        except ValueError as e:
            problems.append(f"debt/instruments.csv: {r.debt_id} amount does not parse: {e}")
    print(f"debt/instruments.csv: {len(d)} rows checked")


if __name__ == "__main__":
    n = pd.read_csv(ROOT / "data" / "nodes.csv")
    check(n.id.is_unique, "nodes.csv: duplicate id")
    print(f"nodes.csv: {len(n)} rows checked")
    flows("flows_companies.csv", ("source", "target"))
    flows("flows_states.csv", ("company",))
    debt()
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("all checks passed")
