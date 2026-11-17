# Process discovery and calendar-time analysis

Run in PowerShell with the project environment and completed DuckDB snapshot:

```powershell
.\.venv\Scripts\python -m procureai discover --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai kpis --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai bottlenecks --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m pytest -q
```

All commands open DuckDB read-only, run snapshot validation and check that the PO projection reconciles. Missing PO coverage or duplicate case/event associations stop analysis. Default output is reports/process_mining. Pass `--reports PATH` for a separate output folder. Each command replaces its own generated files. Exit 0 means success, 1 means a runtime or input failure, and 2 indicates invalid command syntax.

## Outputs and definitions

- **discover** writes purchase_order_projection.csv, process_variants.csv, directly_follows.csv, perspectives.csv, process_discovery.md and two SVGs. Open either SVG in a browser. The Markdown overview shows both diagrams. There is no external rendering dependency.
- **kpis** writes process_kpis.json, process_kpis.md and purchase_order_cases.csv. Use `--threshold-hours 48` to compare with a different threshold. The default 72 hours is an analytical choice. Source hash and ingestion time identify the input snapshot.
- **bottlenecks** writes bottlenecks.csv and long_intervals.csv. Use `--percentile 0.90` to inspect gaps strictly above each transition's 90th percentile. Default 0.95. Ties at the cutoff are excluded from the tail list. The distributions include all gaps.

The projection grain is one directly linked (case_id, event_id) pair. The export retains qualifier, resource, lifecycle, source timestamp text, UTC timestamp, source_table, event_rowid, link_rowid and object_rowid. The rowids address the typed event table, raw.event_object and raw.object, respectively. Sort by case_id, timestamp and lexical event_id. Use distinct event_id across traces for source-event workload.

For approval, require one creation and one approval in nondecreasing timestamp order per PO. Count missing, ambiguous and reversed pairs as ineligible; inspect the milestone counts and timestamps in the case export. The threshold share divides by eligible cases. Monthly distributions use UTC creation month. A case span is last minus first direct event. Repeat occurrences equal association count minus distinct activity count within the case.

Variants group identical full activity sequences including repetitions. Share divides by all represented orders; median span uses orders in the variant. V001 is the most frequent; lexical sequence breaks frequency ties. IDs are scoped to a snapshot. The case export supplies full membership.

Each consecutive event pair contributes once within its trace. Frequency counts pairs; case coverage counts distinct orders with that pair of activities divided by all represented orders. Median, P90, IQR and the tail cutoff use occurrence-weighted calendar hours with linear interpolation. The example in each ranking row is the maximum gap; case ID and event ID break ties. Tail rows retain both event IDs and timestamps. Completion gaps can include other documents' activities, weekends and scheduled waits.
