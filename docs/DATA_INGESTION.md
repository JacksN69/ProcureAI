# Data Ingestion and Validation

ProcureAI ingests the OCEL 2.0 SQLite source into a validated local DuckDB snapshot while keeping the original SQLite file read-only.

## Commands

From the repository root with the project environment installed (see [README](../README.md)):

```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
```

### How `ingest` works

- Opens the OCEL SQLite file in immutable read-only mode (`mode=ro&immutable=1`).
- Mirrors every physical SQLite table into the `raw` schema and records row counts and per-table SHA-256 content digests in `source_manifest`.
- Runs a disposable PM4Py import reconciliation on a temporary copy of the SQLite file (see [PM4Py Compatibility](PM4PY_COMPATIBILITY.md)).
- Builds the DuckDB file in a temporary directory inside the output folder and atomically replaces the target snapshot only after structural validation and source fingerprint checks succeed. A failed structural validation leaves any previously published snapshot intact.

### How `validate` works

- Opens the DuckDB snapshot read-only.
- Recomputes all row-level digest checks, structural integrity checks, and milestone coverage metrics against `source_manifest`.
- Reuses the PM4Py comparison recorded in `ingestion_metadata` during ingestion. Run `ingest` again when comparing a new source file or PM4Py version.

Both commands write aggregate reports to `reports/data_quality.json` and `reports/data_quality.md`. Pass `--reports PATH` to write to a separate directory.

### Exit codes

- `0`: Validation succeeded (including runs with known source or importer warnings).
- `1`: Runtime failure, missing input, or structural validation error.
- `2`: Invalid command syntax (`argparse`).

## DuckDB SQL Entry Points

| Relation | Grain and purpose |
|---|---|
| `raw.*` | One row per source row, preserving original columns, source table name, and SQLite `rowid` |
| `source_manifest` | Source column declarations, row count, and SHA-256 of ordered row values per table |
| `events` | One validated typed event, including original `ocel_time` text and UTC-parsed `event_time` |
| `objects` | One registered object from `raw.object` |
| `object_attribute_history` | All typed object snapshots and sparse updates with `source_table`, `source_rowid`, and `ocel_changed_field` |
| `event_object_relations`, `object_object_relations` | Every original qualified link |
| `resolved_object_links`, `unresolved_object_links` | Separate views filtered by endpoint registration, with `missing_source` and `missing_target` flags |
| `ingestion_metadata`, `data_quality_issues` | Source filename, SHA-256 fingerprint, UTC ingestion timestamp, PM4Py summary, and issue counts |

Example query listing each distinct unresolved target ID and affected link count without inferring the missing invoice:

```sql
SELECT ocel_target_id, count(*) AS affected_links
FROM unresolved_object_links
WHERE missing_target
GROUP BY ocel_target_id
ORDER BY ocel_target_id;
```

## Timestamp and Sparse Attribute Semantics

- The audited source stores UTC event timestamps ending in `Z`. Original timestamp text is preserved in `ocel_time`, and offset-aware inputs normalize to UTC in `event_time`. The validator flags timestamps that fail parsing or lack an explicit timezone offset.
- Blank non-null business fields in sparse object updates are preserved as supplied rather than coerced to `NULL` or `0`.
