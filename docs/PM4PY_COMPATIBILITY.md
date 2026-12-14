# PM4Py Import Reconciliation

Every `ingest` run copies the source SQLite file into a temporary directory, imports it with `pm4py.read_ocel2_sqlite`, reconciles multiset counts against the DuckDB mirror, and removes the temporary copy.

## Baseline Reconciliation Results

Measured with CPython 3.14.3, PM4Py 2.7.23.12, and pandas 3.0.1 on `data/raw/ocel2-p2p.sqlite`:

| Compared records | SQLite / DuckDB | PM4Py | Missing from PM4Py | Extra |
|---|---:|---:|---:|---:|
| Event ID and type | 14,671 | 14,671 | 0 | 0 |
| Object ID and type | 9,543 | 9,054 | 489 | 0 |
| Distinct event types | 10 | 10 | 0 | 0 |
| Distinct object types | 7 | 7 | 0 | 0 |
| Qualified event-object edges | 35,927 | 35,927 | 0 | 0 |
| Directed, qualified object-object edges | 20,402 | 16,757 | 3,645 | 0 |
| Attribute changes | 33,475 | 33,475 | 0 | 0 |

## Interpretation

- Comparisons use multisets (`collections.Counter`) so duplicate rows cannot hide missing records. Attribute-change checks compare `(object_id, ISO timestamp, changed_field, value)`; initial snapshots and sparse columns remain preserved in DuckDB.
- The `489` omitted objects are the exact `489` registered `material` objects that have no direct event links.
- PM4Py drops all `2,028` object-object links pointing to unregistered invoice IDs, plus `1,617` additional resolved links touching the omitted material objects.
- Because `pm4py.read_ocel2_sqlite` succeeds without raising an error while omitting valid records, DuckDB remains the authoritative store for object counts, attribute history, and graph coverage.

Process discovery passes only the validated direct `purchase_order` projection to `pm4py.discover_dfg` and independently verifies every transition frequency. Each ingestion stores its reconciliation result under `pm4py` in `reports/data_quality.json`; an importer exception is recorded separately from DuckDB structural validation.
