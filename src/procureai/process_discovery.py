"""Observed adjacent events and complete variants in the selected perspective."""
import json

import pandas as pd
import pm4py

from .process_projection import ORDER


def transitions(log):
    log = log.sort_values(ORDER).reset_index(drop=True)
    after = log.groupby("case_id")[["event_id", "activity", "timestamp"]].shift(-1)
    pairs = log[["case_id", "event_id", "activity", "timestamp"]].join(after.add_prefix("next_")).dropna()
    pairs["hours"] = (pairs.next_timestamp - pairs.timestamp).dt.total_seconds() / 3600
    return pairs


def discover(log, cases, pairs):
    # Give PM4Py the exact stable trace order, including simultaneous events.
    ordered = log.sort_values(ORDER)
    frequency, starts, ends = pm4py.discover_dfg(
        ordered,
        activity_key="activity",
        timestamp_key="timestamp",
        case_id_key="case_id",
    )
    observed = pairs.groupby(["activity", "next_activity"]).size().to_dict()
    if dict(frequency) != observed or sum(starts.values()) != len(cases) or sum(ends.values()) != len(cases):
        raise ValueError("PM4Py and adjacent-pair discovery disagree")

    sequences = ordered.groupby("case_id").activity.agg(tuple)
    rows = []
    for seq, group in sequences.groupby(sequences, sort=False):
        ids = sorted(group.index)
        rows.append(
            {
                "sequence": json.dumps(seq),
                "cases": len(ids),
                "percent": 100 * len(ids) / len(cases),
                "median_observed_hours": cases.loc[ids, "observed_hours"].median(),
                "representative_ids": " | ".join(ids[:3]),
            }
        )
    variants = (
        pd.DataFrame(rows)
        .sort_values(["cases", "sequence"], ascending=[False, True])
        .reset_index(drop=True)
    )
    variants.insert(0, "variant_id", [f"V{i:03d}" for i in range(1, len(variants) + 1)])
    lookup = dict(zip(variants.sequence, variants.variant_id))
    assignment = sequences.map(lambda seq: lookup[json.dumps(seq)]).rename("variant_id")
    return variants, assignment, dict(starts), dict(ends)
