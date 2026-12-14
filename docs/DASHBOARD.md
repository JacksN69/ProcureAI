# Streamlit Dashboard

The Streamlit application provides a read-only web interface over the validated DuckDB snapshot, reusing the same analytical engine, compliance evaluators, AI analyst, and simulation logic as the CLI.

## Starting Locally

From the repository root with the `dashboard` extra installed:

```powershell
.\.venv\Scripts\python -m streamlit run app/streamlit_app.py --server.address=127.0.0.1 --server.port=8501
```

Open `http://127.0.0.1:8501`. Press `Ctrl+C` in the terminal to stop the server.

### Default paths and overrides

| Variable | Default | Purpose |
|---|---|---|
| `PROCUREAI_DB` | `data/processed/procureai.duckdb` | Validated DuckDB snapshot |
| `PROCUREAI_RULES` | Packaged `compliance_rules.toml` | Compliance rule registry |
| `PROCUREAI_REPORTS` | `reports` | Optional local report directory for verified DFG SVGs |

## Dashboard Pages

1. **Executive overview**: High-level KPI cards (orders, median/P90 approval time, above-threshold count, variant count, distinct flagged orders), approval-duration histogram, top variants chart, top three bottleneck transitions, and a link to data-quality diagnostics.
2. **Process explorer**: Switchable Frequency / Elapsed-time directly-follows graph, variant filter, purchase-order timeline inspector (for example `purchase_order:1037`), applicable order flags, and bottleneck table with witness-order drill-down.
3. **Compliance & anomalies**: Rule-level coverage split by order-grain rules vs. invoice-link data quality, filters for rule, severity, status, review shortlist, and text search, paginated results (50 per page), JSON witness payload, and jump links to order timelines.
4. **AI process analyst**: Example questions and free-text prompt form using the bounded local analyst by default. Optional LLM-assisted mode appears only when `openai`, `OPENAI_API_KEY`, and `PROCUREAI_LLM_MODEL` are configured in the server environment, and falls back to local rendering on any provider error.
5. **What-if simulation**: Interactive selection of `Observed baseline`, `Expedited approvals`, or `Accelerated payments` with configurable hour caps, Ist vs. Soll KPI delta table, overlaid distribution histogram, and side-by-side performance DFGs.
6. **Data quality & methodology**: Source record counts, dataset attribution link, SHA-256 fingerprint, validation issues, PM4Py importer reconciliation table, and counting-unit definitions.

## Regenerating Optional CLI Reports

If the database is missing or unreadable, the app displays setup instructions. The Process explorer verifies any saved SVG in `PROCUREAI_REPORTS/process_mining` against the current snapshot fingerprint and rule threshold, and renders a fresh graph directly from DuckDB if reports are missing or stale.

To build or refresh local CLI reports:

```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai discover --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai kpis --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all
```

## Capturing the Overview Screenshot

To regenerate `docs/images/overview.png` while the local dashboard is running on `http://127.0.0.1:8501`, either capture it manually or run the optional helper script (requires `playwright` and Microsoft Edge):

```powershell
py -3.14 scripts/capture_dashboard.py
```

For Docker usage and deployment configuration, see [Deployment Guide](DEPLOYMENT_READINESS.md) and [Dashboard Architecture](DASHBOARD_ARCHITECTURE.md).
