# Dashboard usage

From the repository root with the dashboard extra installed, start the application locally.

```powershell
.\.venv\Scripts\python -m streamlit run app/streamlit_app.py --server.address=127.0.0.1 --server.port=8501
```

Visit http://127.0.0.1:8501. The default paths are `data/processed/procureai.duckdb`, the packaged rule registry and `reports`. Override these by setting `$env:PROCUREAI_DB`, `$env:PROCUREAI_RULES` or `$env:PROCUREAI_REPORTS` to trusted paths before starting. Use Ctrl+C in the server terminal to stop.

1. Start at **Executive overview**. Hover over a metric's help icon and inspect the approval distribution.
2. In **Process explorer**, switch the graph to elapsed time, filter a variant or select `purchase_order:1037`. Compare the dated timeline and flags. Use the witness selector under the bottleneck table to investigate another order.
3. In **Compliance & anomalies**, filter by rule, severity or status. Inspect one finding's event IDs and threshold. The invoice screen counts directed relationships. PO screens count orders.
4. In **AI process analyst**, select a question and submit it. The default requires no key. Optional LLM mode requires the AI extra, OPENAI_API_KEY and PROCUREAI_LLM_MODEL in the server environment. A failed or rejected provider response falls back to the evidence renderer. Live provider access remains unverified.
5. In **What-if simulation**, choose approval or payment and change the active cap. Read the population beside the comparison and inspect the two performance diagrams. The simulator preserves shared event identity and uses calendar hours.
6. In **Data quality & methodology**, inspect counts, fingerprint, importer reconciliation and missing references.

## Preparing inputs and reports

Run ingest only when creating a snapshot. Validation, discovery and KPI commands read the snapshot. Missing or stale optional diagrams can be regenerated with these commands (default report locations).

```powershell
python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
python -m procureai validate --db data/processed/procureai.duckdb
python -m procureai discover --db data/processed/procureai.duckdb
python -m procureai kpis --db data/processed/procureai.duckdb
python -m procureai compliance --db data/processed/procureai.duckdb
python -m procureai simulate --db data/processed/procureai.duckdb --scenario all
```

Use the project environment for these commands. An unreadable registry or database produces an on-screen setup message. For alternate rule thresholds, supply the same threshold to the KPI exporter. The explorer uses a freshly calculated graph if the report is stale.

## Docker and screenshots

Follow the README build and read-only database mount commands. Optionally mount an existing reports directory at /reports with a second read-only bind mount. A custom registry can be mounted read-only and selected with PROCUREAI_RULES. The published port is restricted to loopback. With no data mount the application displays its setup instructions.

To capture the actual overview, start the dashboard and wait for both charts. Use Win+Shift+S or, with Playwright installed in the system Python and Microsoft Edge present, run `py -3.14 scripts/capture_dashboard.py`. The script checks for the published median and rendered chart, then saves docs/images/overview.png. Browser automation is optional for normal use.
