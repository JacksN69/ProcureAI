# Compliance screening

From the existing Windows project environment:

```powershell
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb
.\.venv\Scripts\python -m pytest -q
```

The `anomalies` alias runs the same eight checks in one pass. Use either command. DuckDB is opened read-only; the snapshot content and structural checks run before screening. Known source warnings remain visible in the invoice rule and validation report. This workflow uses the direct order projection and milestone calculation without importing the incomplete PM4Py graph.

For a sensitivity check, copy src/procureai/compliance_rules.toml to a new file such as rules-review.toml. Edit threshold_hours, quantile or a rule severity there. Keep the remaining metadata aligned with the registered evaluators. Run:

```powershell
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb --config rules-review.toml --reports reports/compliance_review
```

Threshold hours must be finite and nonnegative. Quantile must lie strictly between zero and one. Supported severities are low, medium and high. Invalid configuration, missing inputs or a structural failure return exit 1. Invalid command syntax returns 2. Successful screening returns 0 even when cases flag. Each run writes the same filenames in the selected directory. Use separate directories to keep different scenarios.

| Output in reports/compliance | Use |
|---|---|
| compliance_summary.md / .json | Human readout or machine-readable source fingerprint, registry, parameters, coverage and shortlist |
| rule_coverage.csv | Compare eligible, evaluable, distinct affected objects, physical source relationships and unique payment witnesses |
| compliance_evaluations.csv | Look up every registered evaluation, including passes, unknowns and inapplicable cases |
| compliance_findings.csv | All flags. Filter by category or rule before counting. |
| anomaly_evidence.csv | Trace PO flags to specific events, timestamps, qualified association rowids and payment IDs |
| data_quality_exceptions.csv | Inspect each unresolved source relationship with direction, qualifier, endpoint and rowid |
| review_shortlist.csv | Reproducible manual review examples, including priority reason and evidence IDs |

A reviewer can join the exports by finding_id, inspect the original association using its rowid and confirm the event time in the DuckDB events view. Review [the rule definitions](COMPLIANCE_RULES.md) and [the baseline findings](COMPLIANCE_FINDINGS.md) before interpreting an aggregate.
