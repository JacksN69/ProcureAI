"""Interactive dashboard checks on a synthetic order and the optional published snapshot."""
import json
from pathlib import Path
import sqlite3

import pytest
from streamlit.testing.v1 import AppTest

from procureai.dashboard.data import process_svg, snapshot, source
from procureai.dashboard.ui import PAGES
from procureai.ingestion import fingerprint, ingest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/processed/procureai.duckdb"


def app():
    return AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=90).run()


def page(view, name):
    view.sidebar.radio[0].set_value(name).run()
    assert not view.exception and not view.error


def test_missing_database(monkeypatch, tmp_path):
    monkeypatch.setenv("PROCUREAI_DB", str(tmp_path / "absent"))
    view = app()
    assert not view.exception and "missing" in view.warning[0].value
    assert "ingest" in view.code[0].value
    broken = tmp_path / "absent"
    broken.write_bytes(b"invalid database")
    assert app().error


def test_synthetic_dashboard(small, tmp_path, monkeypatch):
    with sqlite3.connect(small) as db:
        db.execute("ALTER TABLE event_Create ADD COLUMN lifecycle TEXT")
        db.execute("ALTER TABLE event_Create ADD COLUMN resource TEXT")
        db.execute("UPDATE object SET ocel_type='purchase_order'")
        db.execute("UPDATE object_map_type SET ocel_type='purchase_order'")
        db.execute("UPDATE event SET ocel_type='Create Purchase Order'")
        db.execute("UPDATE event_map_type SET ocel_type='Create Purchase Order'")
        for i, (activity, stamp) in enumerate(
            [
                ("Approve Purchase Order", "2024-01-04T12:00:00Z"),
                ("Create Goods Receipt", "2024-01-05T00:00:00Z"),
                ("Execute Payment", "2024-01-06T06:00:00Z"),
            ],
            1,
        ):
            db.execute(f"CREATE TABLE event_Test{i}(ocel_id TEXT, ocel_time TIMESTAMP)")
            db.execute("INSERT INTO event_map_type VALUES (?, ?)", (activity, f"Test{i}"))
            db.execute("INSERT INTO event VALUES (?, ?)", (f"x{i}", activity))
            db.execute(f"INSERT INTO event_Test{i} VALUES (?, ?)", (f"x{i}", stamp))
            db.execute("INSERT INTO event_object VALUES (?, '001', 'buyer')", (f"x{i}",))

    local = tmp_path / "synthetic.duckdb"
    ingest(small, local)
    monkeypatch.setenv("PROCUREAI_DB", str(local))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    before = fingerprint(local)
    original_key = source()
    snapshot(original_key)

    view = app()
    assert not view.exception and [x.value for x in view.metric][:2] == ["1", "60.00 h"]

    page(view, PAGES[1])
    assert "001" in view.selectbox(key="case_pick").options

    page(view, PAGES[3])
    assert next(w for w in view.radio if w.label == "Explanation mode").options == ["Local deterministic"]
    view.button[0].click().run()
    assert "60" in view.text[0].value

    import openai

    def unavailable(**kwargs):
        raise RuntimeError("synthetic provider failure")

    monkeypatch.setattr(openai, "OpenAI", unavailable)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-secret")
    monkeypatch.setenv("PROCUREAI_LLM_MODEL", "test-model")
    view.run()
    next(w for w in view.radio if w.label == "Explanation mode").set_value("LLM assisted").run()
    view.button[0].click().run()
    assert "Local fallback" in view.text[0].value and "synthetic-secret" not in view.text[0].value

    page(view, PAGES[4])
    for name, expected in [("expedite_approval", 48), ("accelerate_payments", 24)]:
        view.selectbox[0].set_value(name).run()
        assert not view.exception and view.dataframe[0].value.iloc[0, 2] == expected
    assert fingerprint(local) == before

    with sqlite3.connect(small) as db:
        db.execute("UPDATE event_Test1 SET ocel_time='2024-01-04T00:00:00Z'")
    ingest(small, local)
    assert source().database_hash != original_key.database_hash
    assert snapshot(source())["baseline"].metrics["approval_median_hours"] == 48

    key = source()
    rules_path = tmp_path / "rules.toml"
    rules_path.write_bytes(key.config.read_bytes() + b"\n# new registry version\n")
    monkeypatch.setenv("PROCUREAI_RULES", str(rules_path))
    assert source().config_hash != key.config_hash
    rules_path.write_text("invalid", encoding="utf-8")
    assert app().error


@pytest.mark.real_data
@pytest.mark.skipif(not DB.exists(), reason="Local validated snapshot unavailable")
def test_published_dashboard(monkeypatch, tmp_path):
    monkeypatch.setenv("PROCUREAI_DB", str(DB))
    key = source()
    data = snapshot(key)
    assert len(data["log"]) == 9230 and data["log"].event_id.nunique() == 8404
    assert process_svg(data, tmp_path, False)[1].startswith("Report missing")

    graph = tmp_path / "process_mining"
    graph.mkdir()
    svg = process_svg(data, tmp_path, False)[0]
    (graph / "purchase_order_dfg.svg").write_text(svg, encoding="utf-8")
    manifest = {
        "sha256": data["quality"]["sha256"],
        "ingested_utc": data["quality"]["ingested_utc"],
        "approval_threshold_hours": data["threshold"],
    }
    (graph / "process_kpis.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert process_svg(data, tmp_path, False)[1] == "Verified report"
    (graph / "purchase_order_dfg.svg").write_text("<svg/>")
    assert process_svg(data, tmp_path, False)[1].startswith("Stale")

    view = app()
    assert [m.value for m in view.metric] == ["1,598", "68.02 h", "187.53 h", "752", "40", "1,022"]

    page(view, PAGES[1])
    next(widget for widget in view.radio if widget.label == "Graph measure").set_value("Elapsed time").run()
    view.selectbox(key="case_pick").set_value("purchase_order:1037").run()
    timeline = view.dataframe[1].value
    assert list(timeline.event_id) == list(data["log"].query("case_id == 'purchase_order:1037'").event_id)

    page(view, PAGES[2])
    assert [m.value for m in view.metric] == ["15,068", "1,381", "1,022"]
    view.text_input[0].set_value("purchase_order:1037").run()
    assert view.json
    view.text_input[0].set_value("nonexistent subject").run()
    assert any("No evaluations" in x.value for x in view.info)

    page(view, PAGES[5])
    assert [m.value for m in view.metric] == ["14,671", "9,543", "35,927", "20,402"]

    page(view, PAGES[4])
    view.selectbox[0].set_value("accelerate_payments").run()
    df = view.dataframe[0].value
    assert round(df.iloc[0, 1], 2) == 99.42 and df.iloc[0, 2] == 24
    assert df.iloc[2, 2] == 494
    assert fingerprint(DB) == key.database_hash
