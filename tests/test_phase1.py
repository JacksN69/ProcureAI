import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import duckdb
import pytest

from procureai.ingestion import fingerprint, ingest
from procureai.reporting import write_reports
from procureai.validation import validate


RAW = Path(__file__).resolve().parents[1] / "data/raw/ocel2-p2p.sqlite"


@pytest.fixture
def small(tmp_path):
    source = tmp_path / "fixture.sqlite"
    with sqlite3.connect(source) as db:
        db.executescript("""
        create table event(ocel_id TEXT,ocel_type TEXT);
        create table object(ocel_id TEXT,ocel_type TEXT);
        create table event_map_type(ocel_type TEXT,ocel_type_map TEXT);
        create table object_map_type(ocel_type TEXT,ocel_type_map TEXT);
        create table event_object(ocel_event_id TEXT,ocel_object_id TEXT,ocel_qualifier TEXT);
        create table object_object(ocel_source_id TEXT,ocel_target_id TEXT,ocel_qualifier TEXT);
        create table event_Create(ocel_id TEXT,ocel_time TIMESTAMP);
        create table object_PO(ocel_id TEXT,ocel_time TIMESTAMP, vendor TEXT,ocel_changed_field TEXT);
        insert into event values ('e01','Create');
        insert into object values ('001','PO');
        insert into event_map_type values ('Create','Create');
        insert into object_map_type values ('PO','PO');
        insert into event_Create values ('e01','2024-01-02T01:00:00+01:00');
        insert into object_PO values ('001','1970-01-01T00:00:00Z','A',NULL),
        ('001','2024-01-02T00:00:00Z','','vendor');
        insert into event_object values ('e01','001','buyer');
        insert into object_object values ('001','missing','references');
        """)
    return source


def test_rebuild_and_failures(small, tmp_path):
    dbpath = tmp_path / "test.duckdb"
    first = ingest(small, dbpath)
    second = ingest(small, dbpath)
    assert first["status"] == "validated with warnings"
    assert first["tables"] == second["tables"]
    with duckdb.connect(str(dbpath), read_only=True) as db:
        assert db.execute("SELECT ocel_id FROM objects").fetchone() == ("001",)
        assert db.execute("SELECT epoch(event_time) FROM events").fetchone() == (1704153600,)
        assert db.execute("SELECT vendor FROM object_attribute_history WHERE ocel_changed_field='vendor'").fetchone() == ("",)
        assert validate(db) == second
    saved = fingerprint(dbpath)
    with sqlite3.connect(small) as db:
        db.execute("UPDATE event_Create SET ocel_time='bad'")
        db.execute("UPDATE event_object SET ocel_object_id='absent'")
    failed = ingest(small, dbpath)
    assert failed["status"] == "error"
    assert failed["structural_errors"]["invalid event times"] == 1
    assert failed["structural_errors"]["broken event-object rows"] == 1
    assert fingerprint(dbpath) == saved
    with duckdb.connect(str(dbpath)) as db:
        db.execute("UPDATE raw.event_object SET ocel_qualifier='altered'")
        assert validate(db)["status"] == "error"


def test_invalid_input(small, tmp_path):
    with pytest.raises(ValueError):
        ingest(small, small)
    with sqlite3.connect(small) as db:
        db.execute("DROP TABLE event_object")
    with pytest.raises(ValueError, match="Missing required"):
        ingest(small, tmp_path/"invalid.duckdb")
    result = subprocess.run([sys.executable,"-m","procureai","validate","--db",str(tmp_path/"absent")],
                            capture_output=True,text=True)
    assert result.returncode == 1 and "failed" in result.stderr


@pytest.mark.skipif(not RAW.is_file(), reason="Local Zenodo SQLite dataset is unavailable")
@pytest.mark.real_data
def test_published_dataset(tmp_path):
    before = fingerprint(RAW)
    report = ingest(RAW, tmp_path/"real.duckdb")
    assert fingerprint(RAW) == before
    assert report["status"] == "validated with warnings"
    assert all(t["exact_match"] for t in report["tables"].values())
    for name, total in [("event",14671), ("object",9543), ("event_object",35927), ("object_object",20402)]:
        assert report["tables"][name]["imported"] == total
    assert report["metrics"] == dict(resolved_object_links=18374,unresolved_object_links=2028,
        missing_target_ids=1014,missing_invoice_ids=1014,purchase_orders=1598,payment_events=1166,
        payment_objects=927,payment_po_links=1992,valid_po_pairs=1598)
    assert report["indirect_only_by_type"] == {"material":489}
    assert len(report["distributions"]["event"]) == 10
    assert len(report["distributions"]["object"]) == 7
    assert report["pm4py"]["status"] in ("exact","differences"), report["pm4py"]
    assert report["pm4py"]["checks"]["events"]["missing"] == 0
    assert report["pm4py"]["unresolved_retained"] == 0
    assert report["pm4py"]["omitted_objects_equal_indirect_only"]
    assert report["pm4py"]["resolved_edges_omitted"] == 1617
    assert report["pm4py"]["checks"]["attribute_changes"]["missing"] == 0
    write_reports(report,tmp_path)
    assert json.loads((tmp_path/"data_quality.json").read_text(encoding="utf-8")) == report
    assert "2028" in (tmp_path/"data_quality.md").read_text(encoding="utf-8")
