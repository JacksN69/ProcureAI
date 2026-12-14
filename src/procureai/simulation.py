"""Move existing completion times in a private copy of the verified PO projection."""
from pathlib import Path

import duckdb
import pandas as pd

from .compliance_engine import INVOICE_PATHS, PAY, RECEIPT
from .process_discovery import transitions
from .process_kpis import case_metrics
from .process_projection import ORDER, project
from .scenario_config import SCENARIOS


def adjusted_log(log, scenario, config):
    modeled = log.copy()
    if scenario == "expedite_approval":
        cases = case_metrics(log).dropna(subset=["approval_hours"])
        if not (cases.approval_hours > config.approval_hours).any():
            return modeled.sort_values(ORDER).reset_index(drop=True)
        deadlines = cases.create_timestamp + pd.Timedelta(hours=config.approval_hours)
        targets = cases.approve_timestamp.where(cases.approve_timestamp <= deadlines, deadlines)
        # The same source event cannot have conflicting times in different cases.
        proposed = pd.DataFrame({"id": cases.approve_event_id, "time": targets})
        targets = proposed.groupby("id").time.max()
    elif scenario == "accelerate_payments":
        pairs = transitions(log)
        predecessors = pairs[pairs.next_activity == PAY].copy()
        anchors = predecessors[predecessors.activity == RECEIPT]
        if not (anchors.hours > config.payment_hours).any():
            return modeled.sort_values(ORDER).reset_index(drop=True)
        # Aim for the earliest receipt deadline among all links of one execution.
        deadlines = anchors.groupby("next_event_id").timestamp.min() + pd.Timedelta(hours=config.payment_hours)
        # At equal times the established tie-breaker is lexical source event ID.
        strict = predecessors.event_id > predecessors.next_event_id
        predecessors["floor"] = predecessors.timestamp + pd.to_timedelta(strict.astype(int), unit="us")
        floors = predecessors.groupby("next_event_id").floor.max().reindex(deadlines.index)
        targets = deadlines.where(deadlines >= floors, floors)
    elif scenario == "baseline":
        return modeled.sort_values(ORDER).reset_index(drop=True)
    else:
        raise ValueError(f"Unknown scenario: {scenario}")

    proposed_times = modeled.event_id.map(targets)
    modeled["timestamp"] = modeled.timestamp.dt.as_unit("ns")
    move = proposed_times.notna() & (proposed_times < modeled.timestamp)
    modeled.loc[move, "timestamp"] = proposed_times[move]
    return modeled.sort_values(ORDER).reset_index(drop=True)


def run(db_path, scenario, config, output):
    from .compliance_rules import DELAY, registry
    from .process_comparison import measure
    from .simulation_reporting import write_comparison

    path = Path(db_path).resolve(strict=True)
    with duckdb.connect(str(path), read_only=True) as db:
        log, quality = project(db)
        quality["invoice_link_counts"] = db.execute(
            """SELECT count(*),
                count(DISTINCT ocel_target_id) FILTER (WHERE missing_target)
            FROM unresolved_object_links
            WHERE ocel_qualifier IN (?, ?)""",
            INVOICE_PATHS,
        ).fetchone()
    threshold = registry()[DELAY]["threshold_hours"]
    baseline = measure(log, quality, threshold, config.payment_hours)
    names = SCENARIOS if scenario == "all" else (scenario,)
    messages = []
    for name in names:
        modeled = adjusted_log(log, name, config)
        result = baseline if name == "baseline" else measure(modeled, quality, threshold, config.payment_hours)
        messages.append(
            write_comparison(Path(output) / name, name, config, log, modeled, baseline, result, quality, threshold)
        )
    return "\n".join(messages)
