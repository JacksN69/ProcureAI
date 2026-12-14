"""Cache derived views by database and registry contents; never cache a connection."""
from dataclasses import dataclass
import json
import os
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from procureai.compliance_engine import INVOICE_PATHS, evaluate
from procureai.compliance_reporting import coverage, shortlist
from procureai.compliance_rules import DEFAULT, DELAY, INVOICE, registry
from procureai.ingestion import fingerprint
from procureai.process_comparison import measure
from procureai.process_discovery import discover, transitions
from procureai.process_kpis import case_metrics
from procureai.process_projection import project
from procureai.process_visualization import diagram
from procureai.scenario_config import ScenarioConfig
from procureai.simulation import adjusted_log


@dataclass(frozen=True)
class Source:
    database: Path
    config: Path
    database_hash: str
    config_hash: str


def source():
    db = Path(os.getenv("PROCUREAI_DB", "data/processed/procureai.duckdb")).resolve(strict=True)
    config = Path(os.getenv("PROCUREAI_RULES", str(DEFAULT))).resolve(strict=True)
    return Source(db, config, fingerprint(db), fingerprint(config))


@st.cache_resource(max_entries=2, show_spinner=False)
def snapshot(key):
    rules = registry(key.config)
    with duckdb.connect(str(key.database), read_only=True) as db:
        log, quality = project(db)
        quality["invoice_link_counts"] = db.execute(
            """SELECT count(*), count(DISTINCT ocel_target_id) FILTER (WHERE missing_target)
            FROM unresolved_object_links
            WHERE ocel_qualifier IN (?, ?)""",
            INVOICE_PATHS,
        ).fetchone()
        evaluations, _ = evaluate(db, rules, projection=(log, quality))

    threshold = rules[DELAY]["threshold_hours"]
    observed = measure(log, quality, threshold, 24)
    cases = case_metrics(log)
    variants, assignment, _, _ = discover(log, cases, transitions(log))
    cases["variant_id"] = assignment
    counts = pd.DataFrame(
        [
            {
                "rule_id": key_id,
                "name": rule["name"],
                "provenance": rule["provenance"],
                "unit": "relationship rows" if key_id == INVOICE else "purchase orders",
                "interpretation": rule["limitations"],
                **coverage([v for v in evaluations if v["rule_id"] == key_id]),
            }
            for key_id, rule in rules.items()
        ]
    )
    priority_ids = {v["finding_id"] for v in shortlist(evaluations)}
    findings = pd.DataFrame(evaluations)
    findings["shortlisted"] = findings.finding_id.isin(priority_ids)
    po_flags = findings[(findings.unit == "purchase_order") & (findings.status == "FLAG")]
    return {
        "log": log,
        "quality": quality,
        "baseline": observed,
        "cases": cases,
        "variants": variants,
        "counts": counts,
        "findings": findings,
        "rules": rules,
        "threshold": threshold,
        "order_flags": len(po_flags),
        "affected": po_flags.object_id.nunique(),
    }


@st.cache_resource(max_entries=8, show_spinner=False)
def scenario(key, name, approval, payment):
    data = snapshot(key)
    config = ScenarioConfig(approval, payment)
    log = data["log"]
    modeled = adjusted_log(log, name, config)
    base = data["baseline"] if payment == 24 else measure(log, data["quality"], data["threshold"], payment)
    result = base if name == "baseline" else measure(modeled, data["quality"], data["threshold"], payment)
    times = log.set_index(["case_id", "event_id"]).timestamp
    new_times = modeled.set_index(["case_id", "event_id"]).timestamp.reindex(times.index)
    changed = times[times != new_times].index
    return (
        base,
        result,
        case_metrics(modeled).approval_hours,
        changed.get_level_values("event_id").nunique(),
        changed.get_level_values("case_id").nunique(),
        int((base.variants != result.variants).sum()),
    )


def process_svg(data, root, performance):
    expected = diagram(data["baseline"].activities, data["baseline"].edges, performance)
    name = "performance_dfg.svg" if performance else "purchase_order_dfg.svg"
    folder = root / "process_mining"
    try:
        manifest = json.loads((folder / "process_kpis.json").read_text(encoding="utf-8"))
        svg = (folder / name).read_text(encoding="utf-8")
        if (
            manifest["sha256"] == data["quality"]["sha256"]
            and manifest["ingested_utc"] == data["quality"]["ingested_utc"]
            and manifest["approval_threshold_hours"] == data["threshold"]
            and svg.strip() == expected.strip()
        ):
            return svg, "Verified report"
        return expected, "Stale report. Showing the graph calculated from this snapshot."
    except (OSError, ValueError, KeyError, TypeError):
        return expected, "Report missing or unreadable. Showing the graph calculated from this snapshot."
