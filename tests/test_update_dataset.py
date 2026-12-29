"""Tests for incremental dataset updates over time (tools/update_dataset.py)."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import os_helper as osh
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import update_dataset


def _seed_data(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    osh.make_directory(d / "dependence")
    pd.DataFrame([{
        "id": "nvidia", "label": "Nvidia", "role_en": "GPU maker", "region": "usa",
        "role_fr": "fabricant", "region_en": "USA", "layer": "hardware", "layer_note": "",
        "layer_fr": "matériel", "value_measure": "market cap", "value_bn_usd": "3000",
        "value_date": "2026-12-20", "value_source_url": "https://example.com", "country": "usa", "country_en": "USA",
    }]).to_csv(d / "nodes.csv", index=False)
    pd.DataFrame([{
        "flow_id": "C001", "source": "nvidia", "target": "nvidia", "kind": "purchase",
        "amount_text_en": "n.d.", "amount_text_fr": "n.d.", "year": "2026", "date": "2026-01-01",
        "date_kind": "announced", "date_source_url": "https://example.com", "status": "active",
        "confidence": "high", "cross_border": "False", "source_url": "https://example.com",
        "calculation_en": "", "calculation_fr": "", "stock_low": "", "stock_mid": "", "stock_high": "",
        "yearly_low": "", "yearly_mid": "", "yearly_high": "", "disclosed": "False",
        "proof": "undisclosed", "bound": "exact", "partial": "False",
        "source_region": "usa", "source_layer": "hardware", "target_region": "usa",
        "target_layer": "hardware", "current": "True",
    }]).to_csv(d / "flows_companies.csv", index=False)
    pd.DataFrame(columns=[
        "flow_id", "country", "country_en", "country_fr", "vehicle", "vehicle_en", "vehicle_fr",
        "company", "direction", "kind", "nature_en", "nature_fr", "amount_text_en", "amount_text_fr",
        "year", "date", "date_kind", "date_source_url", "status", "confidence", "source_url",
        "note_en", "note_fr", "stock_low", "stock_mid", "stock_high", "yearly_low", "yearly_mid",
        "yearly_high", "disclosed", "proof", "bound", "partial", "money_type", "current",
    ]).to_csv(d / "flows_states.csv", index=False)
    pd.DataFrame(columns=["id", "inclusion_rule", "inclusion_evidence_en", "inclusion_evidence_fr",
                          "estimated", "source_url"]).to_csv(d / "inclusion.csv", index=False)
    pd.DataFrame([{
        "id": "acme", "name": "Acme AI", "country": "france", "layer": "uses",
        "threshold_missed": "uses_buyer", "value_found": "1.2", "sources_searched": "x",
        "reason_en": "old", "reason_fr": "ancien", "examined_on": "2026-12-20", "status": "to_reopen",
    }]).to_csv(d / "excluded.csv", index=False)
    pd.DataFrame(columns=["flow_id", "source_type", "quote", "quote_of", "verification",
                          "checked_on"]).to_csv(d / "flows_evidence.csv", index=False)
    pd.DataFrame(columns=["node", "stage", "note_en", "note_fr"]).to_csv(d / "dependence" / "stages.csv", index=False)
    return d


def test_incremental_update_dry_run_and_apply(tmp_path):
    data_dir = _seed_data(tmp_path)
    batch = tmp_path / "updates_2027_01"
    osh.make_directory(batch)

    pd.DataFrame([{
        "id": "acme", "label": "Acme AI", "role_en": "AI app", "region": "europe",
        "role_fr": "appli IA", "layer": "uses", "value_measure": "valuation",
        "value_bn_usd": "1.5", "value_date": "2027-01-10", "value_source_url": "https://acme.example",
        "country": "france", "country_en": "France",
    }]).to_csv(batch / "nodes_new.csv", index=False)
    pd.DataFrame([{
        "node": "acme", "stage": "application", "note_en": "AI app", "note_fr": "appli IA",
    }]).to_csv(batch / "stages_new.csv", index=False)
    pd.DataFrame([{
        "flow_id": "TMP_1", "source": "acme", "target": "nvidia", "kind": "purchase",
        "amount_text_en": "≈ 0.5–1.5/yr", "amount_text_fr": "≈ 0,5–1,5/an",
        "year": "2027", "date": "2027-01-15", "date_kind": "announced",
        "date_source_url": "https://acme.example/pr", "status": "active",
        "confidence": "high", "source_url": "https://acme.example/pr",
    }]).to_csv(batch / "flows_companies.csv", index=False)
    pd.DataFrame([{
        "flow_id": "TMP_1", "source_type": "press_release", "quote": "Acme buys GPUs.",
        "quote_of": "link", "verification": "confirmed_filing", "checked_on": "2027-01-15",
    }]).to_csv(batch / "flows_evidence.csv", index=False)
    pd.DataFrame([{
        "file": "flows_companies.csv", "id": "C001", "column": "amount_text_en", "value": "2.0",
    }]).to_csv(batch / "edits.csv", index=False)

    # Dry-run leaves data_dir untouched
    update_dataset.apply_update(batch, data_dir, apply=False)
    assert len(pd.read_csv(data_dir / "nodes.csv")) == 1
    assert len(pd.read_csv(data_dir / "excluded.csv")) == 1

    # Apply writes changes, assigns C2, recomputes amounts, and removes acme from excluded.csv
    res = update_dataset.apply_update(batch, data_dir, apply=True)
    assert res["nodes_added"] == 1
    assert res["flows_companies_added"] == 1

    nodes = pd.read_csv(data_dir / "nodes.csv")
    assert set(nodes["id"]) == {"nvidia", "acme"}
    assert nodes.loc[nodes["id"] == "acme", "region_en"].iloc[0] == "Europe"
    assert len(pd.read_csv(data_dir / "excluded.csv")) == 0

    fc = pd.read_csv(data_dir / "flows_companies.csv").set_index("flow_id")
    assert "C2" in fc.index
    assert str(fc.loc["C2", "disclosed"]) == "True"
    assert str(fc.loc["C2", "cross_border"]) == "True"
    assert str(fc.loc["C2", "proof"]) == "estimated"
    assert str(fc.loc["C001", "disclosed"]) == "True"
    assert float(fc.loc["C001", "stock_mid"]) == 2.0

    ev = pd.read_csv(data_dir / "flows_evidence.csv")
    assert list(ev["flow_id"]) == ["C2"]
    osh.remove_directory(str(batch))


def test_study_date_env_override(monkeypatch):
    import csai.conventions as conv
    monkeypatch.setenv("CSAI_STUDY_DATE", "2027-02-01")
    importlib.reload(conv)
    assert conv.STUDY_DATE == "2027-02-01"
    monkeypatch.delenv("CSAI_STUDY_DATE", raising=False)
    importlib.reload(conv)
    assert conv.STUDY_DATE == "2026-12-28"


def test_cross_border_follows_the_study_zones(tmp_path):
    """A new flow between two countries of one study zone does not cross a border; a flag the batch writes is kept."""
    data_dir = _seed_data(tmp_path)
    batch = tmp_path / "updates_zone"
    osh.make_directory(batch)
    pd.DataFrame([{
        "id": "cerebras_ca", "label": "Cerebras CA", "role_en": "chips", "region": "usa", "role_fr": "puces",
        "layer": "hardware", "value_measure": "valuation", "value_bn_usd": "8", "value_date": "2027-01-10",
        "value_source_url": "https://example.com", "country": "canada", "country_en": "Canada",
    }]).to_csv(batch / "nodes_new.csv", index=False)
    row = {"source": "cerebras_ca", "target": "nvidia", "kind": "purchase", "amount_text_en": "1",
           "amount_text_fr": "1", "year": "2027", "date": "2027-01-15", "date_kind": "announced",
           "date_source_url": "https://example.com", "status": "active", "confidence": "high",
           "source_url": "https://example.com"}
    pd.DataFrame([{**row, "flow_id": "TMP_1"}, {**row, "flow_id": "TMP_2", "cross_border": "True"}]).to_csv(
        batch / "flows_companies.csv", index=False)
    update_dataset.apply_update(batch, data_dir, apply=True)
    fc = pd.read_csv(data_dir / "flows_companies.csv").set_index("flow_id")
    assert list(fc.loc[["C2", "C3"], "cross_border"].astype(str)) == ["False", "True"]


def test_node_edit_reaches_existing_flows(tmp_path):
    """An edit of a company's layer in nodes.csv rewrites the layer the flows that name it carry."""
    data_dir = _seed_data(tmp_path)
    batch = tmp_path / "updates_layer"
    osh.make_directory(batch)
    pd.DataFrame([{"file": "nodes.csv", "id": "nvidia", "column": "layer", "value": "compute"}]).to_csv(
        batch / "edits.csv", index=False)
    update_dataset.apply_update(batch, data_dir, apply=True)
    fc = pd.read_csv(data_dir / "flows_companies.csv").set_index("flow_id")
    assert (fc.loc["C001", "source_layer"], fc.loc["C001", "target_layer"]) == ("compute", "compute")
