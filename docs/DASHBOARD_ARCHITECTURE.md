# Dashboard Architecture

`app/streamlit_app.py` invokes `procureai.dashboard.ui.main()`, which renders a sidebar navigation menu across six read-only views. Selected purchase orders and AI analyst responses stay in Streamlit `session_state`; drill-down buttons update session state before the next render.

## Data Loading and Caching

`procureai.dashboard.data.source()` resolves `PROCUREAI_DB` and `PROCUREAI_RULES` and computes SHA-256 content hashes for both files.

- `snapshot(key)` (`@st.cache_resource(max_entries=2)`) opens a short-lived read-only DuckDB connection, executes `project(db)` and `evaluate(db, rules)` against the same snapshot, computes baseline KPIs, variants, coverage counts, and shortlisted findings, and closes the connection immediately.
- `scenario(key, name, approval, payment)` (`@st.cache_resource(max_entries=8)`) reuses the cached snapshot and evaluates `adjusted_log()` and `measure()` in memory.
- No live DuckDB connection or user-entered analyst question is stored in shared caches. Content hashing on reruns ensures updated databases or modified rule files invalidate stale cache entries, at the cost of sequential file reads.

## Graph Verification and Analyst Integration

- **Process explorer**: `process_svg()` checks any pre-generated SVG in `PROCUREAI_REPORTS/process_mining` against `process_kpis.json` (`sha256`, `ingested_utc`, `approval_threshold_hours`) and the expected canonical SVG output. If missing or stale, it displays the freshly rendered SVG from the current snapshot.
- **Simulation**: Renders Ist and Soll performance DFGs directly with `process_visualization.diagram()` for the active parameters.
- **AI process analyst**: Calls the same `ai_analyst.ask()` entry point as the CLI and keeps answers scoped to the current session.

## Deployment Scope

The dashboard assumes a single trusted local dataset. Before any multi-user or networked deployment, add authentication, access controls, resource limits, and explicit governance around optional external LLM providers.
