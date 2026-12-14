"""Publish paired evidence and explicitly labelled Ist/Soll diagrams."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from .process_visualization import diagram


def show(value):
    if value is None:
        return "n/a"
    return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"


def write_comparison(folder, name, config, log, modeled, baseline, result, quality, threshold):
    folder.mkdir(parents=True, exist_ok=True)
    source = log.set_index(["case_id", "event_id"])
    comparison = modeled.set_index(["case_id", "event_id"]).reindex(source.index)
    if comparison.timestamp.isna().any() or len(log) != len(modeled):
        raise ValueError("Simulation lost a source association")

    evidence = source[["activity", "timestamp", "qualifier", "link_rowid"]].rename(
        columns={"timestamp": "observed_utc"}
    )
    evidence["simulated_utc"] = comparison.timestamp
    evidence["hours_earlier"] = (evidence.observed_utc - evidence.simulated_utc).dt.total_seconds() / 3600
    evidence = evidence[evidence.hours_earlier > 0].reset_index()

    cap = config.approval_hours if name == "expedite_approval" else config.payment_hours
    assumptions = {
        "baseline": "Observed PO projection. This run applies no intervention.",
        "expedite_approval": (
            f"Assume every eligible approval completes within {cap:g} calendar hours of PO creation. "
            "Other timestamps remain fixed."
        ),
        "accelerate_payments": (
            f"Target payment within {cap:g} calendar hours of each directly preceding goods receipt. "
            "Use the earliest such deadline per execution, bounded below by all its observed PO predecessors. "
            "Keep other events fixed."
        ),
    }
    meta = {
        "scenario": name,
        "assumption": assumptions[name],
        "source": quality["source"],
        "sha256": quality["sha256"],
        "snapshot": quality["ingested_utc"],
        "approval_cap_hours": config.approval_hours,
        "payment_target_hours": config.payment_hours,
        "approval_comparison_hours": threshold,
        "changed_events": evidence.event_id.nunique(),
        "changed_orders": evidence.case_id.nunique(),
        "changed_associations": len(evidence),
        "changed_variant_orders": int((baseline.variants != result.variants).sum()),
    }

    rows = []
    for key, observed in baseline.metrics.items():
        simulated = result.metrics[key]
        difference = None if observed is None or simulated is None else simulated - observed
        rows.append({"metric": key, "observed": observed, "simulated": simulated, "delta": difference})

    edges = baseline.edges.merge(result.edges, on=["activity", "next_activity"], how="outer", suffixes=("_ist", "_soll"))
    keys = ["case_id", "event_id", "next_event_id"]
    gap_fields = keys + ["timestamp", "next_timestamp", "hours"]
    gap_evidence = baseline.receipt_payment[gap_fields].merge(
        result.receipt_payment[gap_fields],
        on=keys,
        how="outer",
        validate="one_to_one",
        suffixes=("_observed", "_simulated"),
        indicator="pair_membership",
    )
    variants = (
        pd.concat(
            [
                baseline.variants.value_counts().rename("observed_orders"),
                result.variants.value_counts().rename("simulated_orders"),
            ],
            axis=1,
        )
        .fillna(0)
        .astype(int)
    )
    variants.index = variants.index.map(lambda seq: json.dumps(list(seq)))
    variants.index.name = "activity_sequence"
    variants = variants.sort_index()

    with TemporaryDirectory(dir=folder) as tmp:
        out = Path(tmp)
        (out / "comparison.json").write_text(
            json.dumps({**meta, "metrics": rows}, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        evidence.to_csv(out / "changed_events.csv", index=False)
        edges.to_csv(out / "transitions.csv", index=False)
        gap_evidence.to_csv(out / "receipt_payment_pairs.csv", index=False)
        variants.to_csv(out / "variants.csv")
        for tag, label, measures in [
            ("ist", "Ist-Prozess | Observed", baseline),
            ("soll", "Soll-Prozess | " + name.replace("_", " "), result),
        ]:
            svg = diagram(measures.activities, measures.edges, performance=True)
            if name == "baseline" and tag == "soll":
                label = "Observed baseline | Identity check"
            (out / (tag + ".svg")).write_text(
                svg.replace("Elapsed time between events", label),
                encoding="utf-8",
            )

        lines = [
            f"# {name.replace('_', ' ').title()} | Ist–Soll comparison",
            "",
            assumptions[name],
            "",
            f"Simulated SAP source `{quality['source']}`, SHA-256 `{quality['sha256']}`. Snapshot {quality['ingested_utc']}.",
            "",
            f"**{meta['changed_events']:,} unique events** move earlier across {meta['changed_orders']:,} orders "
            f"({len(evidence):,} associations). {meta['changed_variant_orders']:,} orders change activity sequence.",
            "",
            "| Measure | Observed Ist | Simulated Soll | Soll minus Ist |",
            "|---|---:|---:|---:|",
        ]
        for r in rows:
            lines.append(
                "| "
                + " | ".join([r["metric"].replace("_", " "), show(r["observed"]), show(r["simulated"]), show(r["delta"])])
                + " |"
            )
        lines.extend(
            [
                "",
                f"Approval percentages use eligible POs and a strict {threshold:g}-hour comparison. "
                f"Payment target exceedances use adjacent receipt-to-payment pairs and a strict {config.payment_hours:g}-hour comparison. "
                "The percentage delta is in percentage points. PO span runs from first to last directly linked event.",
                "",
                "## Transition comparison",
                "",
                "| Directly follows | Pairs (Ist / Soll) | Median h (Ist / Soll) | P90 h (Ist / Soll) |",
                "|---|---:|---:|---:|",
            ]
        )
        for edge in edges.itertuples():
            lines.append(
                f"| {edge.activity} → {edge.next_activity} | {edge.frequency_ist:g} / {edge.frequency_soll:g} "
                f"| {edge.median_hours_ist:.2f} / {edge.median_hours_soll:.2f} "
                f"| {edge.p90_hours_ist:.2f} / {edge.p90_hours_soll:.2f} |"
            )
        lines.extend(["", "## Example source records", ""])
        for row in evidence.head(3).itertuples():
            lines.append(f"- {row.case_id}, {row.event_id} · {row.observed_utc} observed → {row.simulated_utc} simulated.")
        if evidence.empty:
            lines.append("No source event times differ.")
        lines.extend(
            [
                "",
                "![Observed direct order graph](ist.svg)",
                "",
                "![Scenario direct order graph](soll.svg)",
                "",
                "Arrow labels show median / P90 calendar hours. transitions.csv compares all edge frequencies and durations. "
                "variants.csv compares full activity sequences. changed_events.csv preserves event IDs and original association rowids.",
                "",
                "Receipt means a goods receipt on the PO trace. Invoice readiness, working calendars, authority, capacity, "
                "payment terms and costs are outside the model. Elapsed-time differences do not establish operational feasibility or monetary savings.",
            ]
        )
        (out / "overview.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        for path in out.iterdir():
            path.replace(folder / path.name)
    return f"{name}: {meta['changed_events']} unique events moved, {meta['changed_orders']} affected orders | {folder}"
