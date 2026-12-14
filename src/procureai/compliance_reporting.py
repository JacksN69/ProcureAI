"""Deterministic aggregate coverage, linked evidence, and separate review queues."""
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from .compliance_engine import PAY, evaluate
from .compliance_rules import DEFAULT, DELAY, INVOICE, OUTLIER, registry


def coverage(rows):
    counts = Counter(r["status"] for r in rows)
    flags = [r for r in rows if r["status"] == "FLAG"]
    evaluable = counts["PASS"] + counts["FLAG"]
    eligible = evaluable + counts["UNKNOWN"]
    orders = {r["object_id"] for r in flags if r["unit"] == "purchase_order"}
    orders.update(r["source_object_id"] for r in flags if r.get("source_type") == "purchase_order")
    sources = {r["source_object_id"] for r in flags if r.get("source_object_id") and not r["missing_source"]}
    missing = {r["target_object_id"] for r in flags if r.get("missing_target")}
    payments = {e["event_id"] for r in flags for e in r["events"] if e["activity"] == PAY}
    return {
        "population": len(rows),
        "eligible": eligible,
        "evaluable": evaluable,
        **{status: counts[status] for status in ("PASS", "FLAG", "UNKNOWN", "NOT_APPLICABLE")},
        "flag_rate_pct": 100 * len(flags) / evaluable if evaluable else None,
        "evidence_coverage_pct": 100 * evaluable / eligible if eligible else None,
        "affected_orders": len(orders),
        "affected_registered_objects": len(orders | sources),
        "distinct_payment_events_in_flag_evidence": len(payments),
        "flagged_source_relationships": sum(r["unit"] == "relationship" for r in flags),
        "distinct_missing_target_ids": len(missing),
    }


def shortlist(rows):
    severity = {"high": 0, "medium": 1, "low": 2}
    flags = [r for r in rows if r["status"] == "FLAG"]
    output = []
    for key in sorted({r["rule_id"] for r in flags}):
        group = [r for r in flags if r["rule_id"] == key]

        def order(record):
            magnitude = record["observed"] if isinstance(record["observed"], (float, int)) else 0
            return (severity[record["severity"]], -magnitude, record["object_id"], record["finding_id"])

        for record in sorted(group, key=order)[:3]:
            if key in (DELAY, OUTLIER):
                reason = "Longest eligible calendar interval"
            elif key == INVOICE:
                reason = "Source relationship for endpoint review"
            else:
                reason = "Largest observed count, with stable ID tie-break"
            output.append(
                {
                    "rule_id": key,
                    "severity": record["severity"],
                    "reason": reason,
                    "finding_id": record["finding_id"],
                    "object_id": record["object_id"],
                    "observed": record["observed"],
                    "event_ids": [e["event_id"] for e in record["events"]],
                }
            )
    return sorted(output, key=lambda r: severity[r["severity"]])


def csv_file(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            serialized = {
                k: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
                if isinstance(v, (dict, list))
                else v
                for k, v in row.items()
            }
            writer.writerow(serialized)


def run(db_path, output, config=DEFAULT):
    rules = registry(config)
    with duckdb.connect(str(Path(db_path).resolve(strict=True)), read_only=True) as db:
        rows, source = evaluate(db, rules)
    rows.sort(key=lambda r: (r["rule_id"], r["object_id"]))
    summary = {key: coverage([r for r in rows if r["rule_id"] == key]) for key in rules}
    flags = [r for r in rows if r["status"] == "FLAG"]
    queue = shortlist(flags)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    fields = [
        "finding_id", "rule_id", "unit", "object_id", "status", "category", "severity",
        "provenance", "observed", "comparison", "events", "evidence", "limitations",
        "review", "source_rowid", "source_object_id", "source_type", "target_object_id",
        "qualifier", "missing_source", "missing_target",
    ]
    with TemporaryDirectory(dir=out) as temp:
        root = Path(temp)
        csv_file(root / "compliance_evaluations.csv", rows, fields)
        csv_file(root / "compliance_findings.csv", flags, fields)
        csv_file(
            root / "rule_coverage.csv",
            [{"rule_id": k, **v} for k, v in summary.items()],
            ["rule_id", *next(iter(summary.values()))],
        )
        csv_file(root / "data_quality_exceptions.csv", (r for r in flags if r["rule_id"] == INVOICE), fields)
        csv_file(
            root / "anomaly_evidence.csv",
            (
                {"finding_id": r["finding_id"], "rule_id": r["rule_id"], "case_id": r["object_id"], **e}
                for r in flags
                for e in r["events"]
            ),
            ["finding_id", "rule_id", "case_id", "event_id", "activity", "timestamp", "qualifier", "link_rowid", "payment_links"],
        )
        csv_file(
            root / "review_shortlist.csv",
            queue,
            ["severity", "rule_id", "reason", "object_id", "finding_id", "observed", "event_ids"],
        )
        (root / "compliance_summary.json").write_text(
            json.dumps(
                {"snapshot": source, "rules": rules, "coverage": summary, "review_shortlist": queue},
                indent=2,
                allow_nan=False,
            )
            + "\n",
            encoding="utf-8",
        )
        lines = [
            "# Purchasing conformance screening",
            "",
            f"Source {source['source']} · SHA-256 {source['sha256']} · ingested {source['ingested_utc']}.",
            "",
            "Counts are order evaluations except for invoice completeness, which counts directed relationship rows.",
            "Flag rate divides FLAG by PASS + FLAG. Eligible includes UNKNOWN and excludes NOT_APPLICABLE.",
            "",
            "| Rule | Eligible | PASS | FLAG | UNKNOWN | N/A | Flag rate |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for key, stats in summary.items():
            rate = "undefined" if stats["flag_rate_pct"] is None else f"{stats['flag_rate_pct']:.2f}%"
            lines.append(
                f"| {key} | {stats['eligible']} | {stats['PASS']} | {stats['FLAG']} | "
                f"{stats['UNKNOWN']} | {stats['NOT_APPLICABLE']} | {rate} |"
            )
        lines.extend(
            [
                "",
                "Order checks use direct event links. Receipt/payment ordering policies are illustrative. "
                "Repeated payment executions need settlement evidence. Missing invoice targets affect data coverage.",
                "",
                "See rule_coverage.csv for distinct objects and event counts, review_shortlist.csv for manual priorities, "
                "and compliance_evaluations.csv for the evidence behind every status.",
            ]
        )
        (root / "compliance_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        for file in root.iterdir():
            file.replace(out / file.name)
    return f"{len(rules)} rules | {source['orders']} orders | {len(rows)} evaluations | {out}"
