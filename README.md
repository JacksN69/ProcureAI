# ProcureAI

**KI-gestützte Analyse und Optimierung von Beschaffungsprozessen**

ProcureAI follows a purchase order from creation through approval, receipt and payment in a simulated SAP process. A reviewer can start with a slow transition, find the orders behind it, read the supporting event records and compare a hypothetical change with the observed process.

![Executive overview of the local ProcureAI dashboard](docs/images/overview.png)

[Five-minute demonstration](docs/DEMO_GUIDE.md) · [Projektvorstellung auf Deutsch](docs/PORTFOLIO_DE.md)

## From source to dashboard

```mermaid
flowchart LR
    A[OCEL 2.0 SQLite] --> B[Validated DuckDB]
    B --> C[PO projection and process KPIs]
    C --> D[Compliance screening]
    D --> E[Evidence-grounded analyst]
    C --> F[What-if simulation]
    B --> G[Streamlit dashboard]
    C --> G
    D --> G
    E --> G
    F --> G
```

Python, DuckDB and pandas preserve source rows and calculate elapsed times. PM4Py checks directly-follows discovery. Streamlit and Plotly provide investigation pages. Pytest exercises analytical and UI behaviour. Docker and GitHub Actions configurations describe packaging and verification. The optional OpenAI adapter can explain approved evidence. The default analyst runs locally.

## Run on Windows

From the repository root, use PowerShell with Python 3.14 installed. Obtain the published SQLite file and place it at `data/raw/ocel2-p2p.sqlite`. Use ingestion once when preparing a new snapshot. An existing validated snapshot can be opened directly.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dashboard,test,ai]"
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m streamlit run app/streamlit_app.py --server.address=127.0.0.1
```

Open http://127.0.0.1:8501. Explore a variant, open an order, or ask “Why was purchase_order:1037 flagged?” and “What is the median approval time?”. Select a simulation to compare its elapsed-time distribution with the original. [Dashboard instructions](docs/PHASE6_USAGE.md)

## What the data shows

Of 1,598 directly represented orders, 752 exceeded 72 calendar hours from creation to approval. The median was 68.02 hours and P90 was 187.53 hours. Eight screening rules produced 1,381 order-level flags across 1,022 distinct orders. Review requires the original evidence and applicable business policy.

One execution can serve several orders. The order projection has 8,404 distinct source events and 9,230 event-to-order associations across 40 variants. The median of 1,634 adjacent receipt-to-payment intervals was 99.42 hours. Capping approval at 48 hours gives a simulated median of 48 hours with downstream timestamps fixed. A 24-hour payment target gives a simulated median of 24 hours while shared executions leave 494 pairs above target. The simulated median order span falls from 364.12 to 296.28 hours. Costs and realised savings cannot be inferred.

## Coverage and provenance

The source includes 2,028 relationships pointing to 1,014 unregistered invoice IDs. Payment terms, evidence of settlement and complete invoice histories would be needed to establish overdue or duplicate payments. The PM4Py import omits 489 indirectly linked material objects and 1,617 resolved object links. DuckDB preserves these for validation. [Data audit](docs/DATA_AUDIT.md) · [Process findings](docs/PROCESS_FINDINGS.md)

The simulated SAP purchase-to-pay dataset was published by Gyunam Park and Leah Tacke, genannt Unterberg (RWTH Aachen University). The record specifies CC BY 4.0. When sharing the dataset or adaptations, credit the creators, identify the source, link the license and indicate changes. Obtain the original separately. [Zenodo record](https://zenodo.org/records/8412920) · [License](https://creativecommons.org/licenses/by/4.0/)

## Verification and Docker

```powershell
.\.venv\Scripts\python -m pytest -m "not real_data" -q
.\.venv\Scripts\python -m pytest -m real_data -q -rs
.\.venv\Scripts\python -m pytest -q
docker build -t procureai:local .
$dataDir = (Resolve-Path data/processed).Path
docker run --rm -p 127.0.0.1:8501:8501 --mount "type=bind,source=$dataDir,target=/data,readonly" procureai:local
```

Portable checks use synthetic data. Published-baseline checks require the local source or validated snapshot and report skips when unavailable. The Linux image passed browser and health checks both with a read-only database mount and without data. Hosted GitHub Actions passed on Windows and Ubuntu for the initial published commit. [Release verification](docs/RELEASE_VERIFICATION.md) · [Deployment readiness](docs/DEPLOYMENT_READINESS.md)
