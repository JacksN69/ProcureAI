"""Reconcile stored rows against the independently computed SQLite manifest."""
import json

from .storage import REQUIRED, digest, ident


def validate(db):
    db.execute("SET TimeZone='UTC'")
    source, fingerprint, started, pm = db.execute("SELECT * FROM ingestion_metadata").fetchone()
    issues = []
    report = {
        "source": source,
        "sha256": fingerprint,
        "ingested_utc": started,
        "pm4py": json.loads(pm),
        "tables": {},
        "missing_values": {},
        "distributions": {},
        "issues": issues,
    }

    def issue(level, finding, count):
        issues.append({"severity": level, "finding": finding, "count": count})

    def scalar(sql):
        return db.execute(sql).fetchone()[0]

    for name, columns, expected, checksum in db.execute(
        "SELECT * FROM source_manifest ORDER BY name"
    ).fetchall():
        table = "raw." + ident(name)
        data = db.execute(f"SELECT * FROM {table} ORDER BY source_rowid").fetchall()
        match = digest(data) == checksum
        report["tables"][name] = {"source": expected, "imported": len(data), "exact_match": match}
        if not match:
            issue("ERROR", f"Imported rows differ from SQLite in {name}", len(data))

        cols = list(json.loads(columns))
        measures = []
        for col in cols:
            quoted = ident(col)
            measures.extend(
                [
                    f"count(*) FILTER (WHERE {quoted} IS NULL)",
                    f"count(*) FILTER (WHERE trim(cast({quoted} AS VARCHAR))='')",
                ]
            )
        totals = db.execute(f"SELECT {','.join(measures)} FROM {table}").fetchone()
        for i, col in enumerate(cols):
            nulls, blanks = totals[i * 2 : i * 2 + 2]
            if nulls or blanks:
                report["missing_values"][f"{name}.{col}"] = {"nulls": nulls, "blanks": blanks}
                if col in REQUIRED.get(name, []) or col in ("ocel_id", "ocel_time"):
                    issue("ERROR", f"Missing required value in {name}.{col}", nulls + blanks)
                elif name.startswith("event_"):
                    issue("WARNING", f"Missing event attribute in {name}.{col}", nulls + blanks)

    duplicates = {}
    for name in ("event", "object", "event_object", "object_object"):
        keys = "ocel_id" if name in ("event", "object") else ",".join(REQUIRED[name])
        extra = scalar(
            f"SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT {keys} FROM raw.{name})) "
            f"FROM raw.{name}"
        )
        duplicates[name] = extra
        if extra:
            issue("ERROR", f"Duplicate keys in {name}", extra)
    report["duplicate_rows"] = duplicates

    for kind, detail in [("event", "events"), ("object", "object_attribute_history")]:
        report["distributions"][kind] = dict(
            db.execute(f"SELECT ocel_type, count(*) FROM raw.{kind} GROUP BY 1 ORDER BY 1").fetchall()
        )
        for left, right in [(detail, f"raw.{kind}"), (f"raw.{kind}", detail)]:
            missing = scalar(
                f"SELECT count(*) FROM (SELECT ocel_id, ocel_type FROM {left} EXCEPT "
                f"SELECT ocel_id, ocel_type FROM {right})"
            )
            if missing:
                issue("ERROR", f"IDs or types in {left} missing from {right}", missing)

    checks = {
        "invalid event times": (
            "SELECT count(*) FROM events "
            "WHERE event_time IS NULL OR NOT regexp_matches(ocel_time, '(Z|[+-][0-9]{2}:[0-9]{2})$')"
        ),
        "duplicate typed events": "SELECT count(*) - count(DISTINCT ocel_id) FROM events",
        "broken event-object rows": """SELECT count(*) FROM event_object_relations r
            LEFT JOIN raw.event e ON e.ocel_id = r.ocel_event_id
            LEFT JOIN objects o ON o.ocel_id = r.ocel_object_id
            WHERE e.ocel_id IS NULL OR o.ocel_id IS NULL""",
    }
    report["structural_errors"] = {name: scalar(sql) for name, sql in checks.items()}
    for name, count in report["structural_errors"].items():
        if count:
            issue("ERROR", name, count)

    stats = {
        "resolved_object_links": "SELECT count(*) FROM resolved_object_links",
        "unresolved_object_links": "SELECT count(*) FROM unresolved_object_links",
        "missing_target_ids": (
            "SELECT count(DISTINCT ocel_target_id) FROM unresolved_object_links WHERE missing_target"
        ),
        "missing_invoice_ids": (
            "SELECT count(DISTINCT ocel_target_id) FROM unresolved_object_links "
            "WHERE missing_target AND starts_with(ocel_target_id, 'invoice receipt:')"
        ),
        "purchase_orders": "SELECT count(*) FROM objects WHERE ocel_type = 'purchase_order'",
        "payment_events": "SELECT count(*) FROM events WHERE ocel_type = 'Execute Payment'",
        "payment_objects": "SELECT count(*) FROM objects WHERE ocel_type = 'payment'",
        "payment_po_links": """SELECT count(*) FROM event_object_relations r
            JOIN events e ON e.ocel_id = r.ocel_event_id
            JOIN objects o ON o.ocel_id = r.ocel_object_id
            WHERE e.ocel_type = 'Execute Payment' AND o.ocel_type = 'purchase_order'""",
        "valid_po_pairs": """WITH milestones AS (
            SELECT o.ocel_id,
                count(*) FILTER (WHERE e.ocel_type = 'Create Purchase Order') AS creations,
                count(*) FILTER (WHERE e.ocel_type = 'Approve Purchase Order') AS approvals,
                min(e.event_time) FILTER (WHERE e.ocel_type = 'Create Purchase Order') AS created,
                min(e.event_time) FILTER (WHERE e.ocel_type = 'Approve Purchase Order') AS approved
            FROM objects o
            LEFT JOIN event_object_relations r ON r.ocel_object_id = o.ocel_id
            LEFT JOIN events e ON e.ocel_id = r.ocel_event_id
            WHERE o.ocel_type = 'purchase_order'
            GROUP BY 1
        )
        SELECT count(*) FROM milestones
        WHERE creations = 1 AND approvals = 1 AND approved >= created""",
    }
    metrics = report["metrics"] = {k: scalar(v) for k, v in stats.items()}
    report["indirect_only_by_type"] = dict(
        db.execute(
            """SELECT ocel_type, count(*) FROM objects o
            WHERE NOT EXISTS (
                SELECT 1 FROM event_object_relations r WHERE r.ocel_object_id = o.ocel_id
            )
            GROUP BY 1 ORDER BY 1"""
        ).fetchall()
    )

    if metrics["unresolved_object_links"]:
        issue(
            "WARNING",
            "Source object links with unregistered endpoints",
            metrics["unresolved_object_links"],
        )
    if metrics["valid_po_pairs"] < metrics["purchase_orders"]:
        issue(
            "WARNING",
            "POs lacking a unique ordered approval pair",
            metrics["purchase_orders"] - metrics["valid_po_pairs"],
        )
    issue("INFO", "Registered objects without direct events", sum(report["indirect_only_by_type"].values()))
    if report["pm4py"]["status"] != "exact":
        issue("WARNING", "PM4Py " + report["pm4py"]["status"], 1)

    levels = {item["severity"] for item in issues}
    if "ERROR" in levels:
        report["status"] = "error"
    elif "WARNING" in levels:
        report["status"] = "validated with warnings"
    else:
        report["status"] = "validated"
    return report
