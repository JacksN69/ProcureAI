# System architecture

## Source and validated snapshot

The CLI passes a static SQLite path to ingestion. Storage discovers the type maps, mirrors the physical tables through Pandas and records a source manifest. Each table digest covers the SQLite rowid and every column in rowid order. Original timestamp strings and sparse attributes stay in the raw schema. Views combine typed rows by column name and expose parsed event times and edge resolution flags.

Compatibility reads a disposable SQLite copy with PM4Py. Validation reconciles the DuckDB values against the source manifest, checks structural integrity and verifies business coverage. Ingestion publishes a completed snapshot by same-directory replacement. Reporting serializes the same validation result to JSON and Markdown. Usage and SQL entry points are documented in [the ingestion guide](PHASE1_USAGE.md).
## Purchase-order analysis

The three analytical commands share a read-only projection. process_projection verifies the source manifest and joins registered POs to original events through direct qualified links. process_discovery orders each trace, computes adjacent pairs and verifies their frequencies against PM4Py. process_kpis supplies eligible milestone pairs and case statistics; bottlenecks groups consecutive event gaps and retains tail evidence. process_visualization draws standalone SVGs, and process_reports exports CSV, JSON and Markdown. Each original event can be traced from its case association to its typed source row. See [Discovery and KPIs](PHASE2_USAGE.md).
## Compliance screening

compliance_rules.py validates the packaged TOML registry. compliance_engine.py reads one validated PO projection, joins execution IDs to their direct payment-object links once, reuses case_metrics and evaluates the invoice-target links at their own grain. Each result carries its source evidence, category and interpretation limit. compliance_reporting.py derives denominators and manual review priorities, then writes eight local reports. The compliance command and anomalies alias share this pipeline. Rule execution requires no external services. [Rule catalogue](COMPLIANCE_RULES.md)
## Analyst query path

The ask command opens an independent read-only snapshot connection and routes supported questions to existing analytical functions. A typed evidence packet carries the counting basis, provenance and limits. External mode can select an explanatory emphasis within a fixed local vocabulary. See [AI architecture](AI_ARCHITECTURE.md) and [evaluation results](AI_EVALUATION.md).
## Scenario comparison

The dashboard exposes these comparisons alongside the observed process, rule findings, analyst and data quality. Its read-only data adapter keys cached results by database and registry fingerprints. Page selections and questions live in the individual session. [Dashboard architecture](DASHBOARD_ARCHITECTURE.md)

The simulate command validates ScenarioConfig and projects registered orders from a read-only DuckDB connection. simulation.py retains one observed frame and produces a separate modeled frame for each intervention. process_comparison.py runs the same milestone, adjacency, distribution and bottleneck calculations on both. It counts variants on the sorted timelines and preserves qualified invoice integrity counts from DuckDB. simulation_reporting.py pairs records by original IDs and publishes timestamp evidence, KPI differences, SVGs and scenario assumptions to a separate reports directory. [Scenario definitions](PHASE5_USAGE.md)
