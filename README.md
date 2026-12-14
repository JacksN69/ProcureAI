# ProcureAI

**Object-centric process mining, traceable compliance screening, evidence-grounded AI analysis, and what-if simulation for purchase-to-pay event logs.**

ProcureAI analyzes a simulated SAP purchase-to-pay (P2P) process in OCEL 2.0 format, following purchase orders from creation through approval, goods receipt, and payment. Reviewers can move directly from high-level KPIs and bottleneck transitions down to individual purchase-order timelines, underlying event records, rule-based review candidates, and counterfactual timing scenarios.

![Executive overview of the local ProcureAI dashboard](docs/images/overview.png)

[Five-minute walkthrough](docs/DEMO_GUIDE.md) · [Projektübersicht auf Deutsch](docs/PORTFOLIO_DE.md)

## Business Problem

Purchasing teams often struggle to answer basic operational questions reliably from raw ERP logs: where approval or payment delays accumulate, which orders merit manual review, how shared payments across multiple orders affect workload counts, and whether speeding up one stage will actually shorten end-to-end cycle time. Flattening multi-object ERP logs into a single table frequently double-counts shared payment executions or hides missing document references.

ProcureAI addresses this by keeping the full OCEL 2.0 object graph intact in DuckDB, explicitly separating counting units (unique events, order associations, distinct orders, and object relationships), and grounding every KPI, compliance flag, AI response, and simulation output in traceable source IDs.

## Main Features

- **Immutable Ingestion & Validation**: Mirrors OCEL 2.0 SQLite tables read-only into DuckDB with per-table SHA-256 content digests, structural validation, and automated PM4Py import reconciliation.
- **Process Discovery & Bottleneck Analysis**: Projects directly linked `purchase_order` events, discovers activity variants and directly-follows graphs (cross-checked with PM4Py), computes approval KPIs, and ranks transition intervals with tail witnesses.
- **Traceable Compliance Screening**: Evaluates eight deterministic rules defined in a validated TOML registry—separating order-grain checks from invoice-relationship data quality—and generates prioritized manual review shortlists.
- **Evidence-Grounded AI Analyst**: Answers bounded English and German procurement questions locally and deterministically from validated DuckDB queries. An optional OpenAI Responses API adapter can choose between two locally authored interpretive sentences using only allowlisted scalar aggregates.
- **What-If Simulation (`Ist` vs. `Soll`)**: Models expedited approval caps and accelerated payment targets on in-memory copies while preserving single-timestamp consistency for shared payment executions.
- **Interactive Streamlit Dashboard**: Connects executive KPIs, process explorer, compliance filters, AI analyst, simulation comparisons, and data-quality diagnostics in six read-only views.

## Architecture and Technologies

```mermaid
flowchart LR
    A[OCEL 2.0 SQLite] --> B[Validated DuckDB]
    B --> C[PO Projection & Process KPIs]
    C --> D[Compliance Screening]
    D --> E[Evidence-Grounded Analyst]
    C --> F[What-If Simulation]
    B --> G[Streamlit Dashboard]
    C --> G
    D --> G
    E --> G
    F --> G
```

- **Core stack**: Python 3.14, DuckDB, pandas, PM4Py
- **UI & visualization**: Streamlit, Plotly, standalone SVG DFG renderer
- **Optional AI integration**: OpenAI Python SDK (Responses API, offline local mode by default)
- **Quality & packaging**: Pytest (synthetic portable suite + real-data regression checks), Docker, GitHub Actions

## Dataset

ProcureAI is evaluated against the simulated SAP Purchase-to-Pay OCEL 2.0 SQLite dataset published by **Gyunam Park** and **Leah Tacke, genannt Unterberg** (RWTH Aachen University) under **CC BY 4.0**:

- **Source**: [Zenodo record 8412920](https://zenodo.org/records/8412920)
- **License**: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)

The raw dataset is not redistributed in this repository; download `ocel2-p2p.sqlite` separately from Zenodo and place it at `data/raw/ocel2-p2p.sqlite`. When sharing the dataset or adaptations, credit the creators, link the source and CC BY 4.0 license, and indicate changes.

### Baseline Analytical Summary

- **Observed process (`Ist`)**: `1,598` directly represented purchase orders (`8,404` unique source events, `9,230` event-to-order associations, `40` variants). Median creation-to-approval interval is `68.02` calendar hours (`P90 = 187.53 h`); median adjacent goods-receipt-to-payment gap is `99.42` hours across `1,634` pairs; median first-to-last PO span is `364.12` hours.
- **Compliance screening (analytical assumptions)**: `752` of `1,598` orders (`47.06%`) exceed the configurable `72`-hour approval threshold. Eight rules produce `15,068` evaluations: `1,381` order-grain flags across `1,022` distinct orders, plus `2,028` relationship-grain invoice completeness flags.
- **Counterfactual simulations (`Soll`)**: Capping approvals at `48` hours moves `1,031` events and reduces simulated median approval time to `48.00 h` while median PO span stays at `364.12 h` (downstream timestamps fixed). A `24`-hour payment target moves `935` unique payment executions (`1,584` orders), lowering median receipt-to-payment time to `24.00 h` (`494` pairs remain above target due to shared executions) and median PO span to `296.28 h`.

## Installation

Requires Python `>=3.14, <3.15`. From the repository root (PowerShell on Windows):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dashboard,test,ai]"
```

On Linux or macOS, substitute `python3.14 -m venv .venv` and `.venv/bin/python`.

## Usage

### 1. Ingest and validate the dataset

Run `ingest` once to build the validated DuckDB snapshot from `data/raw/ocel2-p2p.sqlite`:

```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
```

### 2. Launch the Streamlit dashboard

```powershell
.\.venv\Scripts\python -m streamlit run app/streamlit_app.py --server.address=127.0.0.1
```

Open `http://127.0.0.1:8501`. Try filtering a variant in **Process explorer**, inspecting `purchase_order:1037`, asking `"Why was purchase_order:1037 flagged?"` or `"What is the median approval time?"` in **AI process analyst**, or comparing scenarios in **What-if simulation**.

### 3. CLI commands

All analytical modules are also available from the command line:

```powershell
.\.venv\Scripts\python -m procureai discover --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai kpis --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai bottlenecks --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb
.\.venv\Scripts\python -X utf8 -m procureai ask --question "What is the median approval time?"
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all
```

### 4. Docker

```powershell
docker build -t procureai:local .
$dataDir = (Resolve-Path data/processed).Path
docker run --rm -p 127.0.0.1:8501:8501 --mount "type=bind,source=$dataDir,target=/data,readonly" procureai:local
```

## Testing

Portable tests use synthetic fixtures and run in any clean checkout; `real_data` tests require the local Zenodo SQLite file and/or validated DuckDB snapshot and skip explicitly when absent:

```powershell
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python -m compileall -q src app scripts tests
.\.venv\Scripts\python -m pytest -m "not real_data" -q
.\.venv\Scripts\python -m pytest -m real_data -q -rs
.\.venv\Scripts\python -m pytest -q
```

## Known Limitations

- **Incomplete invoice references**: The source graph contains `2,028` object relationships targeting `1,014` unregistered invoice IDs. Missing targets prevent full invoice traversal and leave invoice processing or settlement status unknown.
- **PM4Py import omissions**: `pm4py.read_ocel2_sqlite` omits `489` indirectly linked material objects and `3,645` object links (`2,028` unresolved plus `1,617` resolved edges). DuckDB preserves the complete source graph and serves as the authoritative store.
- **Calendar time vs. operational causality**: Elapsed times are UTC calendar hours (including weekends and waits) rather than staff effort. The log lacks working calendars, contractual SLAs, approval authority matrices, bank settlement keys, due dates, and unit costs—so overdue rates, confirmed duplicate payments, fraud, root causes, and realized financial savings cannot be established from the log alone.
- **Simulation assumptions**: What-if scenarios adjust timestamps deterministically on in-memory copies while holding unmodeled downstream events fixed and assuming capacity and invoice readiness.
- **Optional external LLM mode**: Tested offline via mocked HTTP transport; live OpenAI API calls are not part of automated verification.

## Documentation

| Topic | Documents |
|---|---|
| Architecture & decisions | [Architecture](docs/ARCHITECTURE.md) · [Engineering Decisions](docs/DECISIONS.md) · [Dashboard Architecture](docs/DASHBOARD_ARCHITECTURE.md) |
| Feature guides | [Data Ingestion](docs/DATA_INGESTION.md) · [Process Analysis](docs/PROCESS_ANALYSIS.md) · [Compliance](docs/COMPLIANCE.md) · [AI Analyst](docs/AI_ANALYST.md) · [Simulation](docs/SIMULATION.md) · [Dashboard](docs/DASHBOARD.md) |
| Data & analytical findings | [Data Audit](docs/DATA_AUDIT.md) · [PM4Py Compatibility](docs/PM4PY_COMPATIBILITY.md) · [Process Findings](docs/PROCESS_FINDINGS.md) · [Compliance Rules](docs/COMPLIANCE_RULES.md) · [Compliance Findings](docs/COMPLIANCE_FINDINGS.md) |
| AI grounding & limits | [AI Architecture](docs/AI_ARCHITECTURE.md) · [AI Evaluation](docs/AI_EVALUATION.md) · [AI Limitations](docs/AI_LIMITATIONS.md) |
| Operations & walkthrough | [Deployment Guide](docs/DEPLOYMENT_READINESS.md) · [Release Verification](docs/RELEASE_VERIFICATION.md) · [Demo Guide](docs/DEMO_GUIDE.md) · [Projektübersicht (DE)](docs/PORTFOLIO_DE.md) |
