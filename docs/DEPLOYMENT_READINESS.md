# Deployment Guide

This guide covers installing, preparing data for, running, and containerizing ProcureAI for local or single-team deployment.

## Requirements

- **Python**: `>=3.14, <3.15` (tested on Windows x64 and Ubuntu Linux).
- **Optional extras** (installed via `pyproject.toml`):
  - `dashboard`: Streamlit and Plotly for the web UI.
  - `ai`: OpenAI Python SDK for optional LLM-assisted explanation selection.
  - `test`: Pytest for the automated test suite.
- **Container runtime** (optional): Docker with BuildKit support.

## Data Preparation

Download the simulated SAP OCEL 2.0 SQLite dataset from [Zenodo (record 8412920)](https://zenodo.org/records/8412920) (CC BY 4.0) and save it to `data/raw/ocel2-p2p.sqlite`.

Build and validate the local DuckDB snapshot once (or whenever the source changes):

```powershell
.\.venv\Scripts\python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb
.\.venv\Scripts\python -m procureai validate --db data/processed/procureai.duckdb
```

Ingestion keeps the SQLite file read-only and atomically publishes the DuckDB snapshot only after structural validation passes. See [Data Ingestion](DATA_INGESTION.md) for details.

## Local Execution

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dashboard,test,ai]"
.\.venv\Scripts\python -m streamlit run app/streamlit_app.py --server.address=127.0.0.1 --server.port=8501
```

Open `http://127.0.0.1:8501`. Binding to `127.0.0.1` restricts access to the local machine.

## Docker Execution

The `Dockerfile` uses `python:3.14-slim`, installs the package with `[dashboard,ai]` extras, runs as non-root user `analyst` (UID `10001`), exposes port `8501`, and defines a built-in loopback health check.

Build the image from the repository root:

```powershell
docker build -t procureai:local .
```

Run with a read-only bind mount for the validated DuckDB snapshot:

```powershell
$dataDir = (Resolve-Path data/processed).Path
docker run --rm -p 127.0.0.1:8501:8501 --mount "type=bind,source=$dataDir,target=/data,readonly" procureai:local
```

Optional mounts:

- Mount a pre-generated reports folder read-only at `/reports` (`PROCUREAI_REPORTS=/reports`).
- Mount a custom rule registry read-only and point `PROCUREAI_RULES` to its container path.

If started without a database mount, the dashboard displays an on-screen setup warning with the ingestion command.

## Environment Variables

No `.env` file is automatically loaded; configure variables in the calling shell or container runtime (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `PROCUREAI_DB` | `data/processed/procureai.duckdb` (`/data/procureai.duckdb` in Docker) | Path to the validated DuckDB snapshot |
| `PROCUREAI_RULES` | Packaged `compliance_rules.toml` | Path to a validated compliance rule registry |
| `PROCUREAI_REPORTS` | `reports` (`/reports` in Docker) | Optional directory for pre-generated CLI reports |
| `PROCUREAI_AI_MODE` | `local` | Default CLI analyst mode (`local` or `llm`) |
| `PROCUREAI_LLM_MODEL` | *(unset)* | OpenAI Responses API model name for optional LLM mode |
| `OPENAI_API_KEY` | *(unset)* | API key for optional LLM mode |

## Health Checks

- **HTTP health endpoint**: `http://127.0.0.1:8501/_stcore/health` returns `ok` when Streamlit is ready. The Docker `HEALTHCHECK` polls this endpoint every 30 seconds.
- **Snapshot integrity check**: Run `python -m procureai validate --db <path>` to verify row-level SHA-256 digests and structural checks against `source_manifest`.

## Known Deployment Limitations

- **Single-dataset assumption**: The dashboard assumes one trusted local dataset without built-in authentication, multi-tenant isolation, or rate limiting. Review access controls and resource limits before any shared deployment.
- **Cache fingerprinting I/O**: Streamlit caches derived snapshots keyed by file paths and SHA-256 content hashes, which reads the DuckDB and TOML files sequentially on cache checks.
- **Optional external LLM mode**: Default local mode runs completely offline. Optional OpenAI Responses API integration is tested with mocked HTTP transports; live provider connectivity and billing behavior have not been verified in CI.

## Troubleshooting

- **Missing database or rule registry warning on startup**: Verify `PROCUREAI_DB` and `PROCUREAI_RULES` point to readable files, or run `python -m procureai ingest` first.
- **Validation error banner in the UI**: Run `python -m procureai validate --db <path>` to inspect structural errors or check custom TOML rule syntax (`threshold_hours >= 0`, `0 < quantile < 1`, valid `severity`).
- **Stale report notice in Process explorer**: Regenerate local process reports with `discover` and `kpis` (see [Dashboard](DASHBOARD.md)). The UI automatically falls back to a freshly computed DFG in the meantime.
- **LLM mode falls back to local deterministic output**: Confirm `openai` is installed (`pip install -e ".[ai]"`), both `OPENAI_API_KEY` and `PROCUREAI_LLM_MODEL` are set in the server process, and network access to `api.openai.com` is permitted.

See [Release Verification](RELEASE_VERIFICATION.md) for recorded test, CI, and container verification evidence.
