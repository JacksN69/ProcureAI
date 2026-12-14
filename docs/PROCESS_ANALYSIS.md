# Process Discovery, KPIs, and Bottlenecks

The process-mining commands read a validated DuckDB snapshot in read-only mode, build the direct purchase-order (`purchase_order`) event projection, and export reproducible tables, JSON summaries, Markdown overviews, and SVG diagrams.

## Commands

```powershell
.\.venv\Scripts\python -m procureai discover --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai kpis --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai bottlenecks --db data/processed/procureai.duckdb
```

All three commands verify snapshot integrity and PO projection reconciliation before analysis. Missing PO event coverage or duplicate `(case_id, event_id)` associations halt execution.

### Options and exit codes

- `--reports PATH`: Output directory (default: `reports/process_mining`). Each command overwrites only its own generated files.
- `--threshold-hours FLOAT` (`kpis` only): Analytical approval-time comparison threshold in calendar hours (default: `72`).
- `--percentile FLOAT` (`bottlenecks` only): Within-transition tail cutoff strictly between `0` and `1` (default: `0.95`).
- Exit codes: `0` on success, `1` on runtime or validation failure, `2` on invalid CLI arguments.

## Generated Outputs

- **`discover`**: Writes `purchase_order_projection.csv`, `process_variants.csv`, `directly_follows.csv`, `perspectives.csv`, `process_discovery.md`, `purchase_order_dfg.svg`, and `performance_dfg.svg`. Both SVGs are standalone and require no external rendering tools (such as Graphviz).
- **`kpis`**: Writes `process_kpis.json`, `process_kpis.md`, and `purchase_order_cases.csv`. Includes the source SHA-256 fingerprint and UTC ingestion timestamp for provenance.
- **`bottlenecks`**: Writes `bottlenecks.csv` (ranked by P90 elapsed hours) and `long_intervals.csv` (intervals strictly exceeding each transition's configured percentile cutoff; ties at the cutoff are excluded from the tail list while all intervals remain in the distributions).

## Definitions and Counting Rules

- **Projection grain**: One directly linked `(case_id, event_id)` pair for registered `purchase_order` objects. The export retains `qualifier`, `resource`, `lifecycle`, `source_timestamp`, UTC `timestamp`, `source_table`, `event_rowid`, `link_rowid` (`raw.event_object`), and `object_rowid` (`raw.object`).
- **Deterministic trace ordering**: Sorted by `(case_id, timestamp, event_id)`. Because one execution can link to multiple orders, count distinct `event_id` values for source-event workload and `(case_id, event_id)` rows for trace associations.
- **Approval elapsed time**: Requires exactly one `Create Purchase Order` and one `Approve Purchase Order` event per PO in nondecreasing timestamp order. Missing, repeated, or reversed pairs are counted as excluded (ineligible). The threshold-exceedance share divides by eligible POs. Monthly distributions group eligible POs by UTC creation month.
- **Observed case span and repeats**: Case span equals last minus first directly linked PO event in calendar hours. Repeat occurrences equal total associations minus distinct activity count within the case.
- **Process variants**: Group identical full activity sequences including repetitions. Share divides by all represented orders; median span uses orders in that variant. Variant IDs (`V001`, `V002`, ...) sort by descending order count with lexical sequence tie-break and are scoped to a snapshot.
- **Directly-follows transitions**: Every consecutive pair within a trace contributes once. Frequency counts pairs; case coverage counts distinct orders containing that transition divided by all represented orders. Median, P90, IQR, and tail cutoffs use occurrence-weighted calendar hours with linear interpolation. The representative example per transition is the longest observed gap (tie-broken by `case_id`, then `event_id`). Elapsed gaps can include weekends, scheduled waits, and work on other document types.

See [Process Findings](PROCESS_FINDINGS.md) for the baseline results on the simulated SAP dataset.
