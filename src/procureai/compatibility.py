"""Compare PM4Py's disposable import with verified source-shaped relations."""
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import pandas as pd


def compare(db, source):
    result = {"version": "unavailable", "checks": {}}
    try:
        result["version"] = version("pm4py")
        import pm4py

        with TemporaryDirectory() as temp:
            copy = Path(temp) / "input.sqlite"
            shutil.copyfile(source, copy)
            log = pm4py.read_ocel2_sqlite(str(copy))

        checks = result["checks"]

        def check(name, expected, actual):
            left, right = Counter(expected), Counter(actual)
            checks[name] = {
                "source": left.total(),
                "pm4py": right.total(),
                "missing": (left - right).total(),
                "extra": (right - left).total(),
            }

        specs = [
            ("events", "SELECT ocel_id, ocel_type FROM raw.event", log.events, ["ocel:eid", "ocel:activity"]),
            ("objects", "SELECT ocel_id, ocel_type FROM objects", log.objects, ["ocel:oid", "ocel:type"]),
            (
                "event_types",
                "SELECT DISTINCT ocel_type FROM raw.event",
                log.events[["ocel:activity"]].drop_duplicates(),
                ["ocel:activity"],
            ),
            (
                "object_types",
                "SELECT DISTINCT ocel_type FROM objects",
                log.objects[["ocel:type"]].drop_duplicates(),
                ["ocel:type"],
            ),
            (
                "event_object",
                "SELECT ocel_event_id, ocel_object_id, ocel_qualifier FROM event_object_relations",
                log.relations,
                ["ocel:eid", "ocel:oid", "ocel:qualifier"],
            ),
            (
                "object_object",
                "SELECT ocel_source_id, ocel_target_id, ocel_qualifier FROM object_object_relations",
                log.o2o,
                ["ocel:oid", "ocel:oid_2", "ocel:qualifier"],
            ),
        ]
        for name, sql, frame, cols in specs:
            check(name, db.execute(sql).fetchall(), frame[cols].itertuples(index=False, name=None))

        unresolved = Counter(
            db.execute(
                "SELECT ocel_source_id, ocel_target_id, ocel_qualifier FROM unresolved_object_links"
            ).fetchall()
        )
        pm_edges = Counter(log.o2o[specs[-1][3]].itertuples(index=False, name=None))
        result["unresolved_retained"] = (unresolved & pm_edges).total()

        pm_ids = set(log.objects["ocel:oid"])
        missing_ids = {oid for oid, in db.execute("SELECT ocel_id FROM objects").fetchall()} - pm_ids
        indirect = {
            oid
            for oid, in db.execute(
                """SELECT ocel_id FROM objects o WHERE NOT EXISTS (
                    SELECT 1 FROM event_object_relations r WHERE r.ocel_object_id = o.ocel_id
                )"""
            ).fetchall()
        }
        result["omitted_objects_equal_indirect_only"] = missing_ids == indirect

        resolved = Counter(
            db.execute(
                "SELECT ocel_source_id, ocel_target_id, ocel_qualifier FROM resolved_object_links"
            ).fetchall()
        )
        lost = resolved - pm_edges
        result["resolved_edges_omitted"] = lost.total()
        result["omitted_resolved_edges_touching_omitted_objects"] = sum(
            count for (src, dst, _), count in lost.items() if src in missing_ids or dst in missing_ids
        )

        def history(frame, columns):
            for row in frame.to_dict("records"):
                obj, timestamp, field = (row[c] for c in columns)
                value = row[field]
                yield obj, pd.Timestamp(timestamp).isoformat(), field, None if pd.isna(value) else value

        source_history = db.execute(
            "SELECT * FROM object_attribute_history WHERE ocel_changed_field IS NOT NULL"
        ).df()
        check(
            "attribute_changes",
            history(source_history, ["ocel_id", "ocel_time", "ocel_changed_field"]),
            history(log.object_changes, ["ocel:oid", "ocel:timestamp", "ocel:field"]),
        )
        has_diff = any(c["missing"] or c["extra"] for c in checks.values())
        result["status"] = "differences" if has_diff else "exact"
    except Exception as exc:
        result.update(status="compatibility check failed", detail=f"{type(exc).__name__}: {exc}")
    return result
