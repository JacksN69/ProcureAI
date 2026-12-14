"""Build privately, verify contents, then publish one complete DuckDB snapshot."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import duckdb

from .compatibility import compare
from .storage import mirror
from .validation import validate


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ingest(source, output):
    source = Path(source).resolve(strict=True)
    output = Path(output).resolve()
    if output == source or output.suffix.lower() != ".duckdb":
        raise ValueError("Choose a separate .duckdb output path")
    if output.exists():
        with duckdb.connect(str(output), read_only=True) as existing:
            existing.execute("SELECT * FROM ingestion_metadata LIMIT 1")
    initial_hash = fingerprint(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "snapshot.duckdb"
        with duckdb.connect(str(staging)) as db:
            uri = source.as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as sqlite:
                sqlite.execute("PRAGMA query_only=ON")
                mirror(sqlite, db)
            comparison = compare(db, source)
            db.execute(
                "CREATE TABLE ingestion_metadata("
                "filename VARCHAR, sha256 VARCHAR, ingested_utc VARCHAR, pm4py_json VARCHAR)"
            )
            db.execute(
                "INSERT INTO ingestion_metadata VALUES (?,?,?,?)",
                [
                    source.name,
                    initial_hash,
                    datetime.now(timezone.utc).isoformat(),
                    json.dumps(comparison),
                ],
            )
            report = validate(db)
            db.execute(
                "CREATE TABLE data_quality_issues(severity VARCHAR, finding VARCHAR, count BIGINT)"
            )
            db.executemany(
                "INSERT INTO data_quality_issues VALUES (?,?,?)",
                [(item["severity"], item["finding"], item["count"]) for item in report["issues"]],
            )
        if fingerprint(source) != initial_hash:
            raise ValueError("Source fingerprint changed during ingestion")
        if report["status"] != "error":
            staging.replace(output)
    return report
