"""Print a Markdown profile of the downloaded OCEL SQLite file, read-only."""
import argparse
import hashlib
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def report(db, path):
    def rows(sql, params=()):
        return db.execute(sql, params).fetchall()

    def scalar(sql, params=()):
        return rows(sql, params)[0][0]

    def table(headers, records):
        print("| " + " | ".join(headers) + " |")
        print("|" + "---|" * len(headers))
        for record in records:
            print("| " + " | ".join(map(str, record)) + " |")
        print()

    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "sha256").hexdigest()
    print(f"File `{path.name}` ({path.stat().st_size:,} bytes). SHA-256 `{checksum}`.\n")
    print(f"SQLite integrity check returned `{scalar('PRAGMA integrity_check')}`.\n")
    counts = []
    for name in ("event", "object", "event_object", "object_object"):
        unique = "ocel_id" if name in ("event", "object") else "*"
        total = scalar(f"SELECT COUNT(*) FROM {name}")
        distinct = scalar(f"SELECT COUNT(*) FROM (SELECT DISTINCT {unique} FROM {name})")
        counts.append((name, total, total - distinct))
    table(["Registry or relation", "Rows", "Extra rows at ID or qualified edge grain"], counts)
    for edge, key, parent in (
        ("event_object", "ocel_event_id", "event"),
        ("event_object", "ocel_object_id", "object"),
        ("object_object", "ocel_source_id", "object"),
        ("object_object", "ocel_target_id", "object"),
    ):
        broken = scalar(f"SELECT COUNT(*) FROM {edge} x WHERE NOT EXISTS "
                        f"(SELECT 1 FROM {parent} p WHERE p.ocel_id=x.{key})")
        print(f"- {edge}.{key} → {parent}.ocel_id has {broken} unresolved endpoints.")
    print()
    event_selects = []
    details = []
    for kind in ("event", "object"):
        for label, suffix in rows(f"SELECT * FROM {kind}_map_type ORDER BY ocel_type"):
            typed = quote(f"{kind}_{suffix}")
            registry = scalar(f"SELECT COUNT(*) FROM {kind} WHERE ocel_type=?", (label,))
            history, ids = rows(f"SELECT COUNT(*), COUNT(DISTINCT ocel_id) FROM {typed}")[0]
            unmatched = scalar(f"SELECT COUNT(*) FROM {typed} d WHERE NOT EXISTS "
                               f"(SELECT 1 FROM {kind} p WHERE p.ocel_id=d.ocel_id AND p.ocel_type=?)", (label,))
            missing = scalar(f"SELECT COUNT(*) FROM {kind} p WHERE ocel_type=? AND NOT EXISTS "
                             f"(SELECT 1 FROM {typed} d WHERE d.ocel_id=p.ocel_id)", (label,))
            details.append((label, registry, history, ids, unmatched, missing))
            if kind == "event":
                event_selects.append(f"SELECT ocel_id, ocel_time, lifecycle, resource FROM {typed}")
    table(["Type", "Registered", "Detail rows", "Detail IDs", "Unmatched rows", "IDs lacking detail"], details)
    events = " UNION ALL ".join(event_selects)
    timestamps = [datetime.fromisoformat(r[0]) for r in rows(f"SELECT ocel_time FROM ({events})")]
    print(f"Parsed {len(timestamps):,} event timestamps. Range {min(timestamps).isoformat()} "
          f"through {max(timestamps).isoformat()}.\n")
    table(["Lifecycle", "Resource", "Events"], rows(f"SELECT lifecycle,resource,COUNT(*) FROM ({events}) "
                                                   "GROUP BY lifecycle,resource ORDER BY resource"))
    print("### Direct event coverage by perspective\n")
    table(["Activity", "Object type", "Qualifier", "Edges", "Events", "Objects"], rows("""
        SELECT e.ocel_type,o.ocel_type,r.ocel_qualifier,count(*),
               count(distinct e.ocel_id),count(distinct o.ocel_id)
        FROM event_object r JOIN event e ON e.ocel_id=r.ocel_event_id
        JOIN object o ON o.ocel_id=r.ocel_object_id GROUP BY 1,2,3 ORDER BY 1,2,3"""))
    table(["From", "To", "Qualifier", "Edges"], rows("""
        SELECT a.ocel_type,b.ocel_type,r.ocel_qualifier,count(*)
        FROM object_object r JOIN object a ON a.ocel_id=r.ocel_source_id
        JOIN object b ON b.ocel_id=r.ocel_target_id GROUP BY 1,2,3 ORDER BY 1,2,3"""))
    for kind in ("event", "object"):
        n = scalar(f"SELECT COUNT(*) FROM {kind} p WHERE NOT EXISTS "
                   f"(SELECT 1 FROM event_object r WHERE r.ocel_{kind}_id=p.ocel_id)")
        print(f"- {kind} IDs without direct event-object links: {n}.")
    print("\n### Physical schema and missingness\n")
    print("Counts in parentheses give SQL NULLs and blank non-null values, respectively. "
          "Object detail rows include attribute changes.\n")
    inventory = []
    for name, in rows("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        fields = []
        for _, col, dtype, *_ in rows(f"PRAGMA table_info({quote(name)})"):
            field = quote(col)
            nulls, blanks = rows(f"SELECT SUM({field} IS NULL), SUM(TRIM({field})='') FROM {quote(name)}")[0]
            fields.append(f"{col} {dtype} ({nulls}, {blanks or 0})")
        inventory.append((name, "; ".join(fields)))
    table(["Table", "Columns with declared types and missing counts"], inventory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    path = parser.parse_args().dataset.resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        report(db, path)
