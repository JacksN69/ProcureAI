# PM4Py import reconciliation

Windows x64, CPython 3.14.3, PM4Py 2.7.23.12, pandas 3.0.1. The importer ran inside the project venv. The tested entry point is `pm4py.read_ocel2_sqlite(str(copy))`. Each ingest copies the input into a temporary directory, calls the reader there, compares records and removes the disposable copy.

From the project root:

```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m pytest -q
```

| Compared records | SQLite | PM4Py | Missing from PM4Py | Extra |
|---|---:|---:|---:|---:|
| Event ID and type | 14,671 | 14,671 | 0 | 0 |
| Object ID and type | 9,543 | 9,054 | 489 | 0 |
| Distinct event types | 10 | 10 | 0 | 0 |
| Distinct object types | 7 | 7 | 0 | 0 |
| Qualified event-object edges | 35,927 | 35,927 | 0 | 0 |
| Directed, qualified object-object edges | 20,402 | 16,757 | 3,645 | 0 |
| Attribute changes | 33,475 | 33,475 | 0 | 0 |

Comparisons use multisets, so a duplicate cannot compensate for a missing record. Change records compare object ID, timestamp normalized to ISO format, changed field and its value. Initial snapshots and all sparse columns remain in DuckDB. The history comparison above covers changed fields only.

The omitted objects are the 489 materials without direct events. PM4Py retains zero of the 2,028 edges pointing to unregistered invoice IDs. Another 1,617 omitted edges have registered endpoints. Consequently, importing successfully is insufficient evidence for full graph coverage.

Use DuckDB for authoritative object counts, history and edge coverage. Discovery uses direct purchase-order links and reconciles PM4Py transition counts against adjacent event pairs. The import result and differences for each build are captured under `pm4py` in the JSON report. A reader failure is recorded separately from structural validation of the DuckDB snapshot.
