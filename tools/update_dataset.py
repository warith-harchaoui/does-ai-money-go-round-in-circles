"""Incremental updater for adding new nodes, flows, edits, evidence, and logos over time.

Usage:
    python3 tools/update_dataset.py updates/2027-01          # dry-run (reads only, prints summary)
    python3 tools/update_dataset.py updates/2027-01 --apply  # writes to data/ and runs check_data.py

When ``check_data.py`` fails after ``--apply`` on ``data/``, the tables written are put back as they were and the
script exits with the status of the check.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

import os_helper as osh
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from csai.amounts import parse
from csai.conventions import CURRENT, LAYERS, REGIONS, init_logging

NUM_COLS = ("stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid", "yearly_high",
            "disclosed", "proof", "bound", "partial")


def _read_csv(path: Path) -> pd.DataFrame:
    if not osh.file_exists(path):
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _next_id(series: pd.Series, prefix: str) -> int:
    nums = [int(m.group(1)) for s in series.astype(str) if (m := re.fullmatch(rf"{prefix}(\d+)", s))]
    return max(nums, default=0) + 1


def _fmt_num(v: object) -> str:
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return "True" if v else "False"
    return str(v)


def _recompute_amounts(df: pd.DataFrame, mask: pd.Series | None = None) -> None:
    if df.empty or "amount_text_en" not in df.columns:
        return
    idx = df.index if mask is None else df.index[mask]
    for i in idx:
        parsed = parse(df.at[i, "amount_text_en"])
        for col in NUM_COLS:
            if col in df.columns:
                df.at[i, col] = _fmt_num(getattr(parsed, col, ""))


def _sync_flow_metadata(fc: pd.DataFrame, nodes: pd.DataFrame) -> None:
    if fc.empty or nodes.empty:
        return
    nd = nodes.set_index("id")
    for i in fc.index:
        src, tgt = fc.at[i, "source"], fc.at[i, "target"]
        if src in nd.index:
            fc.at[i, "source_region"] = nd.at[src, "region"]
            fc.at[i, "source_layer"] = nd.at[src, "layer"]
        if tgt in nd.index:
            fc.at[i, "target_region"] = nd.at[tgt, "region"]
            fc.at[i, "target_layer"] = nd.at[tgt, "layer"]
        if src in nd.index and tgt in nd.index and not str(fc.at[i, "cross_border"]).strip():
            # a flow crosses a border when its two companies sit in different study zones, the rule check_data
            # applies; a flag the batch writes is kept, since it sometimes follows the entity that signs
            fc.at[i, "cross_border"] = "True" if nd.at[src, "region"] != nd.at[tgt, "region"] else "False"
        fc.at[i, "current"] = "True" if fc.at[i, "status"] in CURRENT else "False"


def apply_update(batch_dir: Path, data_dir: Path, *, apply: bool = False) -> dict[str, int]:
    """Apply an incremental update folder to ``data_dir`` (or simulate when ``apply=False``)."""
    summary: dict[str, int] = {}

    nodes_p = data_dir / "nodes.csv"
    fc_p = data_dir / "flows_companies.csv"
    fs_p = data_dir / "flows_states.csv"
    inc_p = data_dir / "inclusion.csv"
    exc_p = data_dir / "excluded.csv"
    ev_p = data_dir / "flows_evidence.csv"
    st_p = data_dir / "dependence" / "stages.csv"

    nodes = _read_csv(nodes_p)
    fc = _read_csv(fc_p)
    fs = _read_csv(fs_p)
    inc = _read_csv(inc_p)
    exc = _read_csv(exc_p)
    ev = _read_csv(ev_p)
    stages = _read_csv(st_p)

    # 1. New nodes
    new_nodes = _read_csv(batch_dir / "nodes_new.csv")
    added_node_ids: set[str] = set()
    if not new_nodes.empty:
        new_nodes = new_nodes.reindex(columns=nodes.columns, fill_value="")
        for i in new_nodes.index:
            if not new_nodes.at[i, "region_en"]:
                new_nodes.at[i, "region_en"] = REGIONS.get(new_nodes.at[i, "region"], "")
            if not new_nodes.at[i, "layer_fr"]:
                new_nodes.at[i, "layer_fr"] = LAYERS.get(new_nodes.at[i, "layer"], "")
        existing_ids = set(nodes["id"])
        fresh = new_nodes[~new_nodes["id"].isin(existing_ids)]
        added_node_ids = set(fresh["id"])
        nodes = pd.concat([nodes, fresh], ignore_index=True)
        summary["nodes_added"] = len(fresh)

    # 2. New dependence stages
    new_stages = _read_csv(batch_dir / "stages_new.csv")
    if not new_stages.empty and not stages.empty:
        existing_st = set(stages["node"])
        new_stages = new_stages.reindex(columns=stages.columns, fill_value="")
        fresh_st = new_stages[~new_stages["node"].isin(existing_st)]
        stages = pd.concat([stages, fresh_st], ignore_index=True)
        summary["stages_added"] = len(fresh_st)

    # 3. Inclusion / Exclusion updates
    new_inc = _read_csv(batch_dir / "inclusion.csv")
    if not new_inc.empty and len(inc.columns) > 0:
        new_inc = new_inc.reindex(columns=inc.columns, fill_value="")
        inc = pd.concat([inc[~inc["id"].isin(set(new_inc["id"]))], new_inc], ignore_index=True)
        summary["inclusion_upserted"] = len(new_inc)

    new_exc = _read_csv(batch_dir / "excluded.csv")
    if not new_exc.empty and len(exc.columns) > 0:
        new_exc = new_exc.reindex(columns=exc.columns, fill_value="")
        exc = pd.concat([exc[~exc["id"].isin(set(new_exc["id"]))], new_exc], ignore_index=True)
        summary["excluded_upserted"] = len(new_exc)
    if added_node_ids and not exc.empty:
        exc = exc[~exc["id"].isin(added_node_ids)].reset_index(drop=True)

    # 4. New company flows (assign permanent C<n> IDs if provisional)
    id_map: dict[str, str] = {}
    new_fc = _read_csv(batch_dir / "flows_companies.csv")
    if not new_fc.empty:
        nxt = _next_id(fc["flow_id"], "C")
        new_fc = new_fc.reindex(columns=fc.columns, fill_value="")
        existing_c = set(fc["flow_id"])
        for i in new_fc.index:
            fid = new_fc.at[i, "flow_id"]
            if not re.fullmatch(r"C\d+", fid) or fid in existing_c:
                assigned = f"C{nxt}"
                nxt += 1
                id_map[fid] = assigned
                new_fc.at[i, "flow_id"] = assigned
        _recompute_amounts(new_fc)
        _sync_flow_metadata(new_fc, nodes)
        fc = pd.concat([fc, new_fc], ignore_index=True)
        summary["flows_companies_added"] = len(new_fc)

    # 5. New state flows (assign permanent S<n> IDs if provisional)
    new_fs = _read_csv(batch_dir / "flows_states.csv")
    if not new_fs.empty:
        nxt_s = _next_id(fs["flow_id"], "S")
        new_fs = new_fs.reindex(columns=fs.columns, fill_value="")
        existing_s = set(fs["flow_id"])
        for i in new_fs.index:
            fid = new_fs.at[i, "flow_id"]
            if not re.fullmatch(r"S\d+", fid) or fid in existing_s:
                assigned = f"S{nxt_s}"
                nxt_s += 1
                id_map[fid] = assigned
                new_fs.at[i, "flow_id"] = assigned
        _recompute_amounts(new_fs)
        for i in new_fs.index:
            new_fs.at[i, "current"] = "True" if new_fs.at[i, "status"] in CURRENT else "False"
        fs = pd.concat([fs, new_fs], ignore_index=True)
        summary["flows_states_added"] = len(new_fs)

    # 6. Targeted edits
    edits = _read_csv(batch_dir / "edits.csv")
    if not edits.empty:
        tables = {
            "nodes.csv": (nodes, "id"),
            "flows_companies.csv": (fc, "flow_id"),
            "flows_states.csv": (fs, "flow_id"),
            "inclusion.csv": (inc, "id"),
            "excluded.csv": (exc, "id"),
            "flows_evidence.csv": (ev, "flow_id"),
        }
        applied_edits = 0
        amt_touched_fc: set[str] = set()
        amt_touched_fs: set[str] = set()
        for _, e in edits.iterrows():
            fname = e["file"]
            if fname not in tables:
                continue
            df, key_col = tables[fname]
            eid = id_map.get(e["id"], e["id"])
            if e["column"] == "_supprimer":
                df.drop(df[df[key_col] == eid].index, inplace=True)
                df.reset_index(drop=True, inplace=True)
                applied_edits += 1
                continue
            if e["column"] in df.columns:
                mask = df[key_col] == eid
                if mask.any():
                    df.loc[mask, e["column"]] = e["value"]
                    applied_edits += 1
                    if e["column"] == "amount_text_en":
                        if fname == "flows_companies.csv":
                            amt_touched_fc.add(eid)
                        elif fname == "flows_states.csv":
                            amt_touched_fs.add(eid)
                    if e["column"] == "status" and "current" in df.columns:
                        df.loc[mask, "current"] = "True" if e["value"] in CURRENT else "False"
        # an edit of a company's layer or study zone reaches the flows that already name it
        moved = set(edits.loc[(edits["file"] == "nodes.csv") & edits["column"].isin(["region", "layer"]), "id"])
        if moved:
            nd = nodes.set_index("id")
            for side in ("source", "target"):
                rows = fc[side].isin(moved)
                fc.loc[rows, f"{side}_region"] = fc.loc[rows, side].map(nd["region"])
                fc.loc[rows, f"{side}_layer"] = fc.loc[rows, side].map(nd["layer"])
        if amt_touched_fc:
            _recompute_amounts(fc, fc["flow_id"].isin(amt_touched_fc))
        if amt_touched_fs:
            _recompute_amounts(fs, fs["flow_id"].isin(amt_touched_fs))
        summary["edits_applied"] = applied_edits

    # 7. Evidence rows
    new_ev = _read_csv(batch_dir / "flows_evidence.csv")
    if not new_ev.empty and len(ev.columns) > 0:
        new_ev = new_ev.reindex(columns=ev.columns, fill_value="")
        new_ev["flow_id"] = new_ev["flow_id"].map(lambda x: id_map.get(x, x))
        ev = pd.concat([ev[~ev["flow_id"].isin(set(new_ev["flow_id"]))], new_ev], ignore_index=True)
        summary["evidence_upserted"] = len(new_ev)

    if not apply:
        return summary

    # Write updated tables
    nodes.to_csv(nodes_p, index=False)
    fc.to_csv(fc_p, index=False)
    fs.to_csv(fs_p, index=False)
    inc.to_csv(inc_p, index=False)
    exc.to_csv(exc_p, index=False)
    ev.to_csv(ev_p, index=False)
    if not stages.empty:
        stages.to_csv(st_p, index=False)

    logos_dir = batch_dir / "logos"
    if osh.dir_exists(logos_dir):
        dst_logos = data_dir / "logos"
        osh.make_directory(dst_logos)
        copied = 0
        for p in logos_dir.iterdir():
            if osh.file_exists(p) and p.suffix.lower() in {".svg", ".png"}:
                osh.copyfile(str(p), str(dst_logos / p.name))
                copied += 1
        summary["logos_copied"] = copied

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply an incremental dataset update batch.")
    parser.add_argument("batch_dir", type=Path, help="Directory containing update CSVs (nodes_new.csv, etc.)")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data", help="Target data directory (default: data/)")
    parser.add_argument("--apply", action="store_true", help="Write changes to disk (default is dry-run)")
    args = parser.parse_args()

    checked = args.apply and args.data_dir.resolve() == (ROOT / "data").resolve()
    with osh.temporary_folder() as tmp:
        # a copy of data/ before writing, put back when the check fails (os_helper copies files, not trees)
        backup = Path(tmp) / "data"
        if checked:
            shutil.copytree(args.data_dir, backup)
        summary = apply_update(args.batch_dir, args.data_dir, apply=args.apply)
        mode = "APPLIED" if args.apply else "DRY-RUN"
        osh.info(f"[{mode}] {args.batch_dir}: {summary}")
        if checked:
            # subprocess, not osh.system: the check's report shows as it runs, failure included, which osh.system
            # keeps to itself when the exit code is not 0
            res = subprocess.run([sys.executable, str(ROOT / "tools" / "check_data.py")], cwd=ROOT, check=False)
            if res.returncode:
                osh.remove_directory(str(args.data_dir))
                shutil.copytree(backup, args.data_dir)
                osh.error("check_data.py failed: data/ is back as it was before the update")
                sys.exit(res.returncode)


if __name__ == "__main__":
    init_logging()
    main()
