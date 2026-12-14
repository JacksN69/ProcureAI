"""Tests for what-if scenario configuration, simulation engine, and Ist/Soll reports."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

import pandas as pd
import pytest

from procureai.__main__ import main
from procureai.compliance_engine import PAY, RECEIPT
from procureai.process_comparison import measure
from procureai.process_kpis import APPROVE, CREATE, case_metrics
from procureai.scenario_config import ScenarioConfig
from procureai.simulation import adjusted_log

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/processed/procureai.duckdb"
RAW = ROOT / "data/raw/ocel2-p2p.sqlite"


def fixture(rows):
    frame = pd.DataFrame(rows, columns=["case_id", "event_id", "activity", "timestamp"])
    frame.timestamp = pd.to_datetime(frame.timestamp, unit="h", utc=True)
    return frame.sort_values(["case_id", "timestamp", "event_id"]).reset_index(drop=True)


def test_scenario_formulas():
    log = fixture(
        [
            ("A", "c", CREATE, 0),
            ("A", "a", APPROVE, 60),
            ("A", "g", RECEIPT, 70),
            ("A", "p", PAY, 100),
            ("B", "c2", CREATE, 0),
            ("B", "a2", APPROVE, 12),
            ("B", "g2", RECEIPT, 20),
            ("B", "p2", PAY, 40),
        ]
    )
    original = log.copy()
    cfg = ScenarioConfig()
    approval = adjusted_log(log, "expedite_approval", cfg)
    assert case_metrics(approval).approval_hours.to_dict() == {"A": 48, "B": 12}

    payment = adjusted_log(log, "accelerate_payments", cfg)
    result = measure(payment, {"invoice_link_counts": (0, 0)}, 72, 24)
    assert result.receipt_payment.hours.tolist() == [24, 20]
    assert result.metrics["receipt_payment_median_hours"] == 22
    assert result.metrics["receipt_payment_p90_hours"] == pytest.approx(23.6)
    assert result.metrics["receipt_payment_above_target_pairs"] == 0
    pd.testing.assert_frame_equal(log, original)
    pd.testing.assert_frame_equal(adjusted_log(log, "baseline", cfg), original)


def test_one_shared_time_respects_all_predecessors():
    log = fixture(
        [
            ("A", "r", RECEIPT, 0),
            ("A", "p", PAY, 100),
            ("B", "z", RECEIPT, 60),
            ("B", "p", PAY, 100),
            ("C", "q", PAY, 75),
            ("C", "p", PAY, 100),
        ]
    )
    new = adjusted_log(log, "accelerate_payments", ScenarioConfig())
    changed = new[new.event_id == "p"].timestamp
    assert len(changed) == 3 and changed.nunique() == 1
    assert changed.iloc[0] == pd.Timestamp(75, unit="h", tz="UTC") + pd.Timedelta(microseconds=1)
    assert list(new.event_id) == list(log.event_id)


@pytest.mark.parametrize("hours", [0, -1, float("nan"), float("inf")])
def test_invalid_cap(hours):
    with pytest.raises(ValueError):
        ScenarioConfig(payment_hours=hours)


def test_invalid_cli(tmp_path, monkeypatch):
    cmd = ["procureai", "simulate", "--db", str(tmp_path / "missing"), "--scenario"]
    monkeypatch.setattr(sys, "argv", cmd + ["bad"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    monkeypatch.setattr(sys, "argv", cmd + ["baseline"])
    assert main() == 1


@pytest.mark.skipif(not DB.is_file() or not RAW.is_file(), reason="Local source files unavailable")
@pytest.mark.real_data
def test_real_reproducible_simulation(tmp_path, monkeypatch):
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    original = [digest(DB), digest(RAW)]
    cmd = ["procureai", "simulate", "--db", str(DB), "--reports", str(tmp_path), "--scenario"]
    previous = None
    for scenario in ("baseline", "all", "all"):
        monkeypatch.setattr(sys, "argv", cmd + [scenario])
        assert main() == 0
        current = {p.relative_to(tmp_path): digest(p) for p in tmp_path.rglob("*") if p.is_file()}
        if scenario == "all" and previous is not None:
            assert current == previous
        if scenario == "all":
            previous = current
    assert original == [digest(DB), digest(RAW)]

    for name in ("baseline", "expedite_approval", "accelerate_payments"):
        out = tmp_path / name
        report = json.loads((out / "comparison.json").read_text())
        rows = {r["metric"]: r for r in report["metrics"]}
        assert rows["receipt_payment_pairs"]["observed"] == 1634
        assert rows["receipt_payment_orders"]["observed"] == 1598
        assert rows["receipt_after_payment_orders"]["observed"] == 234
        assert rows["repeated_payment_orders"]["observed"] == 315
        assert rows["repeated_payment_unique_executions"]["observed"] == 427
        assert [rows[k]["observed"] for k in ("unresolved_invoice_links", "missing_invoice_ids")] == [2028, 1014]
        assert rows["approval_above_threshold_orders"]["observed"] == 752
        assert round(rows["approval_median_hours"]["observed"], 2) == 68.02
        assert report["changed_variant_orders"] == 0
        assert all(ElementTree.parse(out / f).getroot().tag.endswith("svg") for f in ("ist.svg", "soll.svg"))
        gaps = pd.read_csv(out / "receipt_payment_pairs.csv")
        assert set(gaps.pair_membership) == {"both"}
        if name == "baseline":
            assert all(r["delta"] == 0 for r in rows.values())
        elif name == "expedite_approval":
            assert rows["approval_median_hours"]["simulated"] == 48
            assert rows["approval_above_threshold_orders"]["simulated"] == 0
        else:
            assert rows["receipt_payment_median_hours"]["simulated"] == 24
            assert (
                int((gaps.hours_simulated > 24).sum())
                == rows["receipt_payment_above_target_pairs"]["simulated"]
                == 494
            )
            assert rows["po_span_median_hours"]["delta"] < 0
