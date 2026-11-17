# Ingestion and validation

From the repository root, install the project using the [Windows setup instructions](../README.md). The historical Windows lockfile records the ingestion environment. The dashboard and full test suite require the extras listed in the README.

With the environment ready:


```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m pytest -q
```

Ingest accepts a static OCEL SQLite snapshot with the audited schema. It reads with `mode=ro&immutable=1`. Ingest builds a temporary DuckDB in the output directory and publishes it by rename after validation and the source hash check. A rebuild replaces the prior generated snapshot. A failed structural validation leaves the last published database available. The ingestion time changes between runs. Business rows and source fingerprints remain comparable.

Validate opens DuckDB read-only, recomputes the checks against its stored source manifest and reuses the PM4Py result from ingestion. Run ingest again to compare a new source version or importer. Both commands write aggregate reports to `reports/data_quality.json` and `reports/data_quality.md`. Use `--reports PATH` for a separate run directory. Reports describe the last validation attempt. Compare the fingerprint and ingestion timestamp before associating a report with a database. Exit 0 includes source or importer warnings, exit 1 indicates a failed operation or structural error, and argparse returns 2 on invalid command syntax.

## SQL entry points

| Relation | Grain or purpose |
|---|---|
| raw.* | One row per source row, preserving original columns, source table name and SQLite rowid |
| source_manifest | Source column declarations, row count and SHA-256 of ordered row values for each table |
| events | One validated typed event, including original timestamp text and parsed event_time |
| objects | One registered object |
| object_attribute_history | All typed snapshots and updates with source_table, source_rowid and ocel_changed_field |
| event_object_relations, object_object_relations | Every original qualified link |
| resolved_object_links, unresolved_object_links | Separate views by endpoint registration, with missing_source and missing_target flags |
| ingestion_metadata, data_quality_issues | Build fingerprint, UTC time, importer result and issue summaries |

For example, the following query lists each distinct unresolved target and the number of links affected without guessing the intended invoice:

```sql
SELECT ocel_target_id, count(*) AS affected_links
FROM unresolved_object_links
WHERE missing_target
GROUP BY ocel_target_id
ORDER BY ocel_target_id;
```

The tested source uses UTC event timestamps ending in Z. Original text is preserved. Offset-aware input is normalized when querying event_time in UTC. The validator flags missing offsets. A blank business field in a sparse object update is preserved as supplied.
