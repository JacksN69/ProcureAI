"""Evaluate direct PO milestones and qualified invoice links in separate populations."""
from collections import defaultdict
import hashlib
import json

import pandas as pd

from .compliance_rules import (
    DELAY,
    INVOICE,
    MILESTONE,
    OUTLIER,
    PAY_FIRST,
    RECEIPT_AFTER,
    RECEIPT_FIRST,
    REPEAT,
)
from .process_kpis import APPROVE, CREATE, case_metrics

PAY = "Execute Payment"
RECEIPT = "Create Goods Receipt"
INVOICE_PATHS = ("Invoice Receipt of Goods Receipt", "Invoice Receipts of Purchase Order")


def finding(rule, unit, key, events, status, actual, comparison, reason, **details):
    stable = json.dumps([rule["id"], unit, key], ensure_ascii=False).encode()
    return {
        "finding_id": hashlib.sha256(stable).hexdigest(),
        "rule_id": rule["id"],
        "unit": unit,
        "object_id": key,
        "status": status,
        "severity": rule["severity"],
        "category": rule["category"],
        "provenance": rule["provenance"],
        "observed": actual,
        "comparison": comparison,
        "evidence": reason,
        "events": events,
        "limitations": rule["limitations"],
        "review": rule["review"],
        **details,
    }


def event_records(frame, payment_links):
    records = []
    for row in frame.itertuples(index=False):
        timestamp = (
            None
            if pd.isna(row.timestamp)
            else row.timestamp.tz_convert("UTC").isoformat(timespec="microseconds")
        )
        records.append(
            {
                "event_id": row.event_id,
                "activity": row.activity,
                "timestamp": timestamp,
                "qualifier": row.qualifier,
                "link_rowid": int(row.link_rowid),
                "payment_links": payment_links.get(row.event_id, []) if row.activity == PAY else [],
            }
        )
    return records


def before(rule, case, events, approvals):
    if not events:
        return finding(
            rule, "purchase_order", case, approvals, "NOT_APPLICABLE", 0, None,
            "No directly linked comparison event",
        )
    evidence = approvals + events
    if len(approvals) != 1 or approvals[0]["timestamp"] is None:
        return finding(
            rule, "purchase_order", case, evidence, "UNKNOWN", None, None,
            "Approval absent, repeated or undated",
        )
    approval = approvals[0]["timestamp"]
    violations = [e for e in events if e["timestamp"] and e["timestamp"] < approval]
    if violations:
        return finding(
            rule, "purchase_order", case, approvals + violations, "FLAG",
            len(violations), approval, "Strictly earlier than approval",
        )
    if any(e["timestamp"] is None or e["timestamp"] == approval for e in events):
        return finding(
            rule, "purchase_order", case, evidence, "UNKNOWN", None, approval,
            "Missing or simultaneous completion time",
        )
    return finding(
        rule, "purchase_order", case, evidence, "PASS", 0, approval,
        "All observed comparison events follow approval",
    )


def po_results(log, registered, rules, payment_links):
    cases = case_metrics(log)
    cutoff = cases.approval_hours.quantile(rules[OUTLIER]["quantile"])
    groups = {key: frame for key, frame in log.groupby("case_id", sort=False)}
    for case in registered:
        activities = defaultdict(list)
        frame = groups.get(case)
        if frame is not None:
            for event in event_records(frame, payment_links):
                activities[event["activity"]].append(event)
        creation, approval = activities[CREATE], activities[APPROVE]
        receipts, payments = activities[RECEIPT], activities[PAY]
        evidence = creation + approval
        hours = cases.at[case, "approval_hours"] if case in cases.index else None
        valid = pd.notna(hours)
        counts = {"creations": len(creation), "approvals": len(approval)}
        if len(creation) != 1 or len(approval) != 1:
            status, reason = "FLAG", "Unexpected direct milestone count"
        elif any(e["timestamp"] is None for e in evidence):
            status, reason = "UNKNOWN", "Missing milestone time"
        elif not valid:
            status, reason = "FLAG", "Approval precedes creation"
        else:
            status, reason = "PASS", "One ordered milestone pair"
        yield finding(rules[MILESTONE], "purchase_order", case, evidence, status, counts, None, reason)

        for rule_id, limit in [(DELAY, rules[DELAY]["threshold_hours"]), (OUTLIER, cutoff)]:
            status = ("FLAG" if hours > limit else "PASS") if valid else "UNKNOWN"
            yield finding(
                rules[rule_id],
                "purchase_order",
                case,
                evidence,
                status,
                float(hours) if valid else None,
                float(limit) if pd.notna(limit) else None,
                "Calendar hours from creation to approval" if valid else "No unique ordered, timed pair",
            )
        yield before(rules[RECEIPT_FIRST], case, receipts, approval)
        yield before(rules[PAY_FIRST], case, payments, approval)

        dated_payments = [e for e in payments if e["timestamp"]]
        first = min(dated_payments, key=lambda e: e["timestamp"]) if dated_payments else None
        later = [e for e in receipts if first and e["timestamp"] and e["timestamp"] > first["timestamp"]]
        evidence = payments + receipts
        if not payments or not receipts:
            status, reason = "NOT_APPLICABLE", "Missing comparison activity"
        elif later:
            status, reason, evidence = "FLAG", "Receipt strictly later than an earlier payment", [first] + later
        elif any(e["timestamp"] is None for e in evidence):
            status, reason = "UNKNOWN", "Missing completion time"
        else:
            status, reason = "PASS", "No strictly later receipt"
        yield finding(rules[RECEIPT_AFTER], "purchase_order", case, evidence, status, len(later), None, reason)

        count = len({e["event_id"] for e in payments})
        if not count:
            status = "NOT_APPLICABLE"
        elif any(not e["payment_links"] or not e["timestamp"] for e in payments):
            status = "UNKNOWN"
        else:
            status = "FLAG" if count > 1 else "PASS"
        yield finding(
            rules[REPEAT],
            "purchase_order",
            case,
            payments,
            status,
            count,
            1,
            "Distinct execution IDs on this order; duplicate settlement identity remains unknown",
        )


def evaluate(db, rules, *, projection=None):
    from .process_projection import project

    log, quality = project(db, allow_unlinked=True) if projection is None else projection
    registered = [
        r[0]
        for r in db.execute(
            "SELECT ocel_id FROM objects WHERE ocel_type = 'purchase_order' ORDER BY 1"
        ).fetchall()
    ]
    links = defaultdict(list)
    for eid, oid, qualifier, rowid in db.execute(
        """SELECT r.ocel_event_id, r.ocel_object_id, r.ocel_qualifier, r.source_rowid
        FROM event_object_relations r
        JOIN objects o ON o.ocel_id = r.ocel_object_id
        JOIN events e ON e.ocel_id = r.ocel_event_id
        WHERE o.ocel_type = 'payment' AND e.ocel_type = 'Execute Payment'
        ORDER BY r.ocel_event_id, r.source_rowid"""
    ).fetchall():
        links[eid].append({"payment_id": oid, "qualifier": qualifier, "link_rowid": rowid})

    results = list(po_results(log, registered, rules, links))
    for rowid, source, target, qualifier, missing_s, missing_t, source_type in db.execute(
        """SELECT r.source_rowid, r.ocel_source_id, r.ocel_target_id, r.ocel_qualifier,
            r.missing_source, r.missing_target, o.ocel_type
        FROM object_edge_status r
        LEFT JOIN objects o ON r.ocel_source_id = o.ocel_id
        WHERE r.ocel_qualifier IN (?, ?)
        ORDER BY r.source_rowid""",
        INVOICE_PATHS,
    ).fetchall():
        unresolved = missing_s or missing_t
        results.append(
            finding(
                rules[INVOICE],
                "relationship",
                f"raw.object_object:{rowid}",
                [],
                "FLAG" if unresolved else "PASS",
                "unresolved" if unresolved else "resolved",
                "registered endpoints",
                "Registry lookup on both endpoints",
                source_object_id=source,
                target_object_id=target,
                qualifier=qualifier,
                source_rowid=rowid,
                source_type=source_type,
                missing_source=missing_s,
                missing_target=missing_t,
            )
        )

    eligible = [r for r in results if r["rule_id"] == DELAY and r["status"] in ("PASS", "FLAG")]
    if len(eligible) != quality["metrics"]["valid_po_pairs"]:
        raise ValueError("Eligible approval count disagrees with snapshot validation")
    return results, {
        "source": quality["source"],
        "sha256": quality["sha256"],
        "ingested_utc": quality["ingested_utc"],
        "orders": len(registered),
        "events": log.event_id.nunique(),
        "associations": len(log),
        "adjacent_pairs": len(log) - log.case_id.nunique(),
    }
