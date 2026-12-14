"""Tests for purchase-order discovery, KPIs, and bottleneck ranking."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

import duckdb
import pandas as pd
import pytest

from procureai.__main__ import main
from procureai.bottlenecks import analyze
from procureai.process_discovery import discover, transitions
from procureai.process_kpis import APPROVE, CREATE, case_metrics, summarize


def test_shared_events_ties_variants_and_eligibility():
    records = [
        ("B", "03", APPROVE, 4),
        ("A", "02", APPROVE, 1),
        ("A", "01", CREATE, 1),
        ("B", "01", CREATE, 1),
        ("C", "04", CREATE, 0),
        ("D", "05", APPROVE, 0),
        ("D", "06", CREATE, 1),
        ("E", "07", CREATE, 1),
        ("E", "08", CREATE, 2),
        ("E", "09", APPROVE, 3),
    ]
    log = pd.DataFrame(records, columns=["case_id", "event_id", "activity", "timestamp"])
    log.timestamp = pd.to_datetime(log.timestamp, unit="h", utc=True)
    cases = case_metrics(log)
    result = summarize(log, cases, 1)
    assert result["unique_events"] == 9 and result["associations"] == 10
    assert result["eligible"] == 2 and result["excluded"] == 3
    assert result["above_percent"] == 50
    assert cases.loc["A", "approval_hours"] == 0
    assert cases.loc["B", "approval_hours"] == 3
    assert result["approval_hours"]["median"] == 1.5
    assert result["approval_hours"]["p90"] == pytest.approx(2.7)
    pairs = transitions(log)
    pd.testing.assert_frame_equal(pairs, transitions(log.iloc[::-1]))
    variants, assignment, starts, ends = discover(log, cases, pairs)
    assert assignment["A"] == assignment["B"]
    assert len(variants) == 4
    assert sum(starts.values()) == sum(ends.values()) == 5
    edges, tail = analyze(pairs, len(cases), 0.5)
    release = edges[(edges.activity == CREATE) & (edges.next_activity == APPROVE)].iloc[0]
    assert release.frequency == 3 and release.median_hours == 1
    assert list(tail.case_id) == ["B"]
    assert tail.hours.iloc[0] == 3


DB = Path(__file__).resolve().parents[1] / "data/processed/procureai.duckdb"


@pytest.mark.skipif(not DB.is_file(), reason="Validated local DuckDB snapshot unavailable")
@pytest.mark.real_data
def test_process_commands_reproducible(tmp_path, monkeypatch):
    def hashes():
        return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in tmp_path.iterdir()}

    before = hashlib.sha256(DB.read_bytes()).digest()
    for attempt in range(2):
        for command in ["discover", "kpis", "bottlenecks"]:
            monkeypatch.setattr(sys, "argv", ["procureai", command, "--db", str(DB), "--reports", str(tmp_path)])
            assert main() == 0
        if attempt == 0:
            first = hashes()
        else:
            assert hashes() == first
    assert hashlib.sha256(DB.read_bytes()).digest() == before

    info = json.loads((tmp_path / "process_kpis.json").read_text())
    assert info["eligible"] == info["cases"] == 1598 and info["excluded"] == 0
    assert (info["unique_events"], info["associations"], info["variants"]) == (8404, 9230, 40)

    exported = pd.read_csv(tmp_path / "purchase_order_projection.csv")
    with duckdb.connect(str(DB), read_only=True) as db:
        expected = db.execute(
            """SELECT o.ocel_id, e.ocel_id, e.ocel_time, r.ocel_qualifier
            FROM event_object_relations r
            JOIN events e ON r.ocel_event_id = e.ocel_id
            JOIN objects o ON r.ocel_object_id = o.ocel_id
            WHERE o.ocel_type = 'purchase_order'
            ORDER BY o.ocel_id, e.event_time, e.ocel_id"""
        ).fetchall()
        assert db.execute("SELECT count(*) FROM unresolved_object_links").fetchone() == (2028,)
    assert (
        list(exported[["case_id", "event_id", "source_timestamp", "qualifier"]].itertuples(index=False, name=None))
        == expected
    )

    cases = pd.read_csv(tmp_path / "purchase_order_cases.csv")
    assert (cases.create_count.eq(1) & cases.approve_count.eq(1) & cases.approval_hours.ge(0)).all()
    assert pd.read_csv(tmp_path / "directly_follows.csv").frequency.sum() == len(expected) - 1598
    assert pd.read_csv(tmp_path / "process_variants.csv").cases.sum() == 1598
    for path in tmp_path.glob("*.svg"):
        assert ElementTree.parse(path).getroot().tag.endswith("svg")
