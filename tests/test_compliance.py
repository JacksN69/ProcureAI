"""Tests for compliance rules, screening engine, and anomaly reporting."""
import hashlib
import json
from pathlib import Path
import sys

import duckdb
import pandas as pd
import pytest

from procureai.__main__ import main
from procureai.compliance_engine import PAY, RECEIPT, po_results
from procureai.compliance_reporting import coverage
from procureai.compliance_rules import (
    DEFAULT,
    DELAY,
    INVOICE,
    MILESTONE,
    OUTLIER,
    PAY_FIRST,
    RECEIPT_AFTER,
    RECEIPT_FIRST,
    REPEAT,
    registry,
)
from procureai.process_kpis import APPROVE, CREATE


def screen(records, registered, links=None):
    log = pd.DataFrame(records, columns=["case_id", "event_id", "activity", "timestamp"])
    log.timestamp = pd.to_datetime(log.timestamp, utc=True, unit="h")
    log["qualifier"] = "purchase_order"
    log["link_rowid"] = range(len(log))
    rules = registry()
    rules[OUTLIER]["quantile"] = 0.5
    return {(r["rule_id"], r["object_id"]): r for r in po_results(log, registered, rules, links or {})}


def test_milestones_threshold_and_unknown():
    records = [
        ("A", "a", CREATE, 0),
        ("A", "b", APPROVE, 72),
        ("B", "c", CREATE, 0),
        ("B", "d", APPROVE, 73),
        ("C", "e", CREATE, 0),
        ("C", "f", RECEIPT, 2),
        ("D", "g", CREATE, 0),
        ("D", "h", APPROVE, 1),
        ("D", "i", APPROVE, 2),
        ("E", "j", CREATE, 2),
        ("E", "k", APPROVE, 1),
        ("F", "l", CREATE, 1),
        ("F", "m", APPROVE, None),
    ]
    results = screen(records, list("ABCDEFG"))
    assert results[DELAY, "A"]["status"] == "PASS"
    assert results[DELAY, "B"]["status"] == "FLAG"
    assert results[OUTLIER, "B"]["comparison"] == 72.5
    assert results[OUTLIER, "B"]["status"] == "FLAG"
    for case in "CDEG":
        assert results[MILESTONE, case]["status"] == "FLAG"
        assert results[DELAY, case]["status"] == "UNKNOWN"
    assert results[MILESTONE, "F"]["status"] == "UNKNOWN"
    assert results[RECEIPT_FIRST, "C"]["status"] == "UNKNOWN"
    assert results[PAY_FIRST, "C"]["status"] == "NOT_APPLICABLE"
    counts = coverage([r for (key, _), r in results.items() if key == DELAY])
    assert (counts["eligible"], counts["evaluable"], counts["UNKNOWN"], counts["flag_rate_pct"]) == (7, 2, 5, 50)
    assert counts["evidence_coverage_pct"] == pytest.approx(200 / 7)
    assert results[DELAY, "A"]["finding_id"] == screen(records[::-1], list("ABCDEFG"))[DELAY, "A"]["finding_id"]


def test_shared_events_and_ordering():
    links = {k: [{"payment_id": "p1", "qualifier": "payment", "link_rowid": i}] for i, k in enumerate(["p", "q"])}
    rows = [
        ("A", "a", APPROVE, 3),
        ("B", "b", APPROVE, 4),
        ("A", "p", PAY, 2),
        ("B", "p", PAY, 2),
        ("A", "q", PAY, 5),
        ("A", "x", RECEIPT, 1),
        ("A", "y", RECEIPT, 2),
        ("A", "z", RECEIPT, 6),
        ("C", "c", APPROVE, 2),
        ("C", "p", PAY, 2),
        ("D", "u", PAY, 1),
    ]
    results = screen(rows, list("ABCD"), links)
    assert results[RECEIPT_FIRST, "A"]["status"] == "FLAG"
    assert results[PAY_FIRST, "C"]["status"] == "UNKNOWN"
    counts = coverage([v for (key, _), v in results.items() if key == PAY_FIRST])
    assert counts["affected_orders"] == 2 and counts["distinct_payment_events_in_flag_evidence"] == 1
    assert results[RECEIPT_AFTER, "A"]["observed"] == 1
    assert results[REPEAT, "A"]["status"] == "FLAG"
    assert results[REPEAT, "B"]["status"] == "PASS"
    assert results[REPEAT, "D"]["status"] == "UNKNOWN"


@pytest.mark.parametrize(
    "old,new",
    [
        ("threshold_hours = 72", "threshold_hours = -1"),
        ("quantile = 0.95", "quantile = 1"),
        ("hypothetical business policy", "verified external policy"),
        ("PO_MILESTONE_INTEGRITY", "PO_APPROVAL_DELAY"),
    ],
)
def test_registry_errors(tmp_path, old, new):
    cfg = tmp_path / "rules.toml"
    cfg.write_text(DEFAULT.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError):
        registry(cfg)


def test_missing_db(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["procureai", "compliance", "--db", str(tmp_path / "missing")])
    assert main() == 1


ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/processed/procureai.duckdb"
RAW = ROOT / "data/raw/ocel2-p2p.sqlite"


@pytest.mark.skipif(not (DB.exists() and RAW.exists()), reason="Local SQLite and validated DuckDB are required")
@pytest.mark.real_data
def test_real_screen(tmp_path, monkeypatch):
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    sources = [digest(p) for p in (DB, RAW)]
    for i, command in enumerate(["compliance", "anomalies"]):
        monkeypatch.setattr(sys, "argv", ["procureai", command, "--db", str(DB), "--reports", str(tmp_path)])
        assert main() == 0
        output = {p.name: digest(p) for p in tmp_path.iterdir()}
        if i == 0:
            first = output
        else:
            assert output == first
    assert sources == [digest(p) for p in (DB, RAW)]

    report = json.loads((tmp_path / "compliance_summary.json").read_text(encoding="utf-8"))
    stats = report["coverage"]
    assert (
        report["snapshot"]["events"],
        report["snapshot"]["associations"],
        report["snapshot"]["adjacent_pairs"],
    ) == (8404, 9230, 7632)

    with duckdb.connect(str(DB), read_only=True) as db:
        count, median = db.execute(
            """WITH pairs AS (
                SELECT r.ocel_object_id,
                    epoch(max(e.event_time) FILTER (WHERE e.ocel_type = 'Approve Purchase Order')) -
                    epoch(min(e.event_time) FILTER (WHERE e.ocel_type = 'Create Purchase Order')) AS seconds
                FROM event_object_relations r
                JOIN events e ON e.ocel_id = r.ocel_event_id
                JOIN objects o ON o.ocel_id = r.ocel_object_id
                WHERE o.ocel_type = 'purchase_order'
                GROUP BY 1
            )
            SELECT count(*) FILTER (WHERE seconds > 72 * 3600), median(seconds / 3600) FROM pairs"""
        ).fetchone()
    assert round(median, 2) == 68.02
    assert stats[DELAY]["FLAG"] == count == 752
    assert stats[MILESTONE]["PASS"] == 1598
    assert [stats[k]["FLAG"] for k in [RECEIPT_FIRST, PAY_FIRST, RECEIPT_AFTER, OUTLIER, REPEAT]] == [
        0,
        0,
        234,
        80,
        315,
    ]
    assert stats[INVOICE]["eligible"] == 3882
    assert stats[INVOICE]["FLAG"] == 2028 and stats[INVOICE]["distinct_missing_target_ids"] == 1014
    assert stats[INVOICE]["affected_orders"] == 582

    data = pd.read_csv(tmp_path / "data_quality_exceptions.csv")
    assert data.source_rowid.nunique() == 2028 and data.qualifier.nunique() == 2
    assert data.target_object_id.nunique() == 1014

    evaluations = pd.read_csv(tmp_path / "compliance_evaluations.csv")
    assert evaluations.finding_id.is_unique
    offset_case = evaluations[(evaluations.rule_id == DELAY) & (evaluations.object_id == "purchase_order:1224")].iloc[0]
    assert offset_case.status == "FLAG" and float(offset_case.observed) == pytest.approx(72.55)
    assert stats[REPEAT]["distinct_payment_events_in_flag_evidence"] == 427
