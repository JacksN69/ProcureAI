"""Mirror SQLite tables and expose object-centric analytical views."""
import hashlib
import json

import pandas as pd


def ident(name):
    return '"' + name.replace('"', '""') + '"'


def literal(value):
    return "'" + value.replace("'", "''") + "'"


def digest(rows):
    h = hashlib.sha256()
    for row in rows:
        h.update(json.dumps(row, ensure_ascii=False, allow_nan=False).encode() + b"\n")
    return h.hexdigest()


REQUIRED = {
    "event": ["ocel_id", "ocel_type"], "object": ["ocel_id", "ocel_type"],
    "event_map_type": ["ocel_type", "ocel_type_map"],
    "object_map_type": ["ocel_type", "ocel_type_map"],
    "event_object": ["ocel_event_id", "ocel_object_id", "ocel_qualifier"],
    "object_object": ["ocel_source_id", "ocel_target_id", "ocel_qualifier"],
}


def mirror(source, db):
    schema = {}
    for name, in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        schema[name] = {row[1]: row[2] for row in source.execute(f"PRAGMA table_info({ident(name)})")}
    required = REQUIRED.copy()
    for name, cols in REQUIRED.items():
        if not set(cols) <= schema.get(name, {}).keys():
            raise ValueError(f"Missing required table or columns: {name}")
    unions = {}
    for kind in ("event", "object"):
        selects = []
        mapping = source.execute(f"SELECT ocel_type,ocel_type_map FROM {kind}_map_type").fetchall()
        if len(set(x[0] for x in mapping)) != len(mapping) or len(set(x[1] for x in mapping)) != len(mapping):
            raise ValueError(f"Ambiguous {kind} type map")
        for label, suffix in mapping:
            name = f"{kind}_{suffix}"
            required[name] = ["ocel_id", "ocel_time"]
            if kind == "object":
                required[name].append("ocel_changed_field")
            if not set(required[name]) <= schema.get(name, {}).keys():
                raise ValueError(f"Missing detail table or columns: {name}")
            selects.append(f"SELECT *, {literal(label)} AS ocel_type, {literal(name)} AS source_table FROM raw.{ident(name)}")
        if not selects:
            raise ValueError(f"Empty {kind} type map")
        unions[kind] = " UNION ALL BY NAME ".join(selects)

    db.execute("CREATE SCHEMA raw")
    db.execute("CREATE TABLE source_manifest(name VARCHAR, columns_json VARCHAR, rows BIGINT, sha256 VARCHAR)")
    types = {"TEXT": "VARCHAR", "TIMESTAMP": "VARCHAR", "REAL": "DOUBLE", "INTEGER": "BIGINT"}
    for name, cols in schema.items():
        table = ident(name)
        data = source.execute(f"SELECT rowid, * FROM {table} ORDER BY rowid").fetchall()
        fields = ", ".join(f"{ident(c)} {types[t.upper()]}" for c, t in cols.items())
        db.execute(f"CREATE TABLE raw.{table}(source_rowid BIGINT, {fields})")
        if data:
            frame = pd.DataFrame(data, columns=["source_rowid", *cols], dtype=object)
            db.register("source_batch", frame)
            db.execute(f"INSERT INTO raw.{table} SELECT * FROM source_batch")
            db.unregister("source_batch")
        db.execute("INSERT INTO source_manifest VALUES (?,?,?,?)",
                   [name, json.dumps(cols), len(data), digest(data)])

    db.execute("CREATE VIEW events AS SELECT *, try_cast(ocel_time AS TIMESTAMPTZ) AS event_time FROM (" + unions["event"] + ")")
    db.execute("CREATE VIEW objects AS SELECT * FROM raw.object")
    db.execute("CREATE VIEW object_attribute_history AS " + unions["object"])
    db.execute("CREATE VIEW event_object_relations AS SELECT * FROM raw.event_object")
    db.execute("CREATE VIEW object_object_relations AS SELECT * FROM raw.object_object")
    db.execute("""CREATE VIEW object_edge_status AS
        SELECT r.*, a.ocel_id IS NULL AS missing_source, b.ocel_id IS NULL AS missing_target
        FROM object_object_relations r LEFT JOIN objects a ON a.ocel_id=r.ocel_source_id
        LEFT JOIN objects b ON b.ocel_id=r.ocel_target_id""")
    for view, condition in [("resolved_object_links", "NOT missing_source AND NOT missing_target"),
                            ("unresolved_object_links", "missing_source OR missing_target")]:
        db.execute(f"CREATE VIEW {view} AS SELECT * FROM object_edge_status WHERE {condition}")
