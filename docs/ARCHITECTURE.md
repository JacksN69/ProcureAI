# System Architecture

ProcureAI separates immutable source ingestion, validated analytical queries, deterministic screening, counterfactual simulation, and read-only presentation so CLI reports and dashboard views always compute from the same verified DuckDB snapshot.

## Source Ingestion and Validation

`ingestion.py` opens a static OCEL 2.0 SQLite file in immutable read-only mode. `storage.py` discovers the event and object type maps, mirrors every physical table into the DuckDB `raw` schema via pandas, and writes a `source_manifest` containing row counts and SHA-256 digests over ordered rows. Original timestamp strings and sparse object updates remain intact in `raw.*`, while analytical views expose UTC-parsed `event_time` values and endpoint-resolution flags.

`compatibility.py` imports a disposable copy of the SQLite file with PM4Py and reconciles multiset counts against DuckDB. `validation.py` verifies every table digest against `source_manifest`, checks structural integrity, and computes business coverage metrics. Ingestion publishes the finished DuckDB snapshot via same-directory atomic replacement, and `reporting.py` writes the validation summary to JSON and Markdown. See [Data Ingestion](DATA_INGESTION.md) and [PM4Py Compatibility](PM4PY_COMPATIBILITY.md).

## Purchase-Order Process Analysis

The `discover`, `kpis`, and `bottlenecks` commands share one read-only projection (`process_projection.py`), which validates the snapshot and joins registered `purchase_order` objects to directly linked events. `process_discovery.py` deterministically orders each trace by `(case_id, timestamp, event_id)`, computes adjacent pairs, and reconciles transition frequencies against PM4Py's `discover_dfg`. `process_kpis.py` calculates eligible creation-to-approval milestones and case spans, `bottlenecks.py` ranks transition intervals and retains tail witnesses, `process_visualization.py` renders standalone SVGs, and `process_reports.py` writes CSV, JSON, and Markdown exports. See [Process Analysis](PROCESS_ANALYSIS.md).

## Compliance Screening

`compliance_rules.py` validates the TOML rule registry against allowed parameters and fixed evaluator metadata. `compliance_engine.py` evaluates seven order-grain rules over the direct PO projection (joining `Execute Payment` events to direct `payment` links) and evaluates `INVOICE_RELATIONSHIP_COMPLETENESS` separately at the directed `object_edge_status` relationship grain. `compliance_reporting.py` computes coverage denominators, builds the prioritized manual review shortlist, and exports eight local report files. See [Compliance](COMPLIANCE.md) and [Compliance Rules](COMPLIANCE_RULES.md).

## Evidence-Grounded AI Analyst

The `ask` command opens a read-only DuckDB connection, parses one bounded question (`ai_questions.py`), executes allowlisted analytical functions (`ai_tools.py`), packages typed facts with provenance and limitations (`ai_evidence.py`), and renders a deterministic local answer (`ai_analyst.py`). Optional external LLM mode (`ai_provider.py`) asks the OpenAI Responses API to select between two locally authored interpretive sentences without supplying raw IDs, event text, or unrestricted generation. See [AI Analyst](AI_ANALYST.md), [AI Architecture](AI_ARCHITECTURE.md), and [AI Evaluation](AI_EVALUATION.md).

## What-If Scenario Simulation

`simulate` validates `ScenarioConfig` (`scenario_config.py`) and projects registered orders from a read-only DuckDB connection. `simulation.py` preserves the observed projection and produces an independent modeled DataFrame per scenario while enforcing single-timestamp consistency for shared executions. `process_comparison.py` evaluates identical KPI, transition, variant, and invoice-integrity measures on both observed (`Ist`) and simulated (`Soll`) logs, and `simulation_reporting.py` writes paired evidence CSVs, JSON summaries, Markdown overviews, and SVGs. See [Simulation](SIMULATION.md).

## Streamlit Dashboard

`app/streamlit_app.py` launches `procureai.dashboard.ui.main`, exposing six read-only pages over the same projection, compliance, analyst, and simulation modules. `procureai.dashboard.data` caches derived snapshots and scenario evaluations keyed by database and rule-registry content hashes, using short-lived read-only DuckDB connections. See [Dashboard](DASHBOARD.md) and [Dashboard Architecture](DASHBOARD_ARCHITECTURE.md).
