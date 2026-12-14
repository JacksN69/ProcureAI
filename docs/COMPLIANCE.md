# Compliance Screening and Anomaly Detection

The compliance engine runs eight deterministic screening rules over a validated DuckDB snapshot in read-only mode, separating order-level evaluations from relationship-level data-quality checks.

## Commands

```powershell
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb
```

`anomalies` is an alias for `compliance` and runs the exact same pipeline.

Both commands validate the snapshot and project directly linked PO events without relying on the incomplete PM4Py object graph. Known source warnings (such as unresolved invoice targets) remain visible in `INVOICE_RELATIONSHIP_COMPLETENESS` and validation metadata.

### Custom rule thresholds (sensitivity checks)

To test alternate thresholds or severities without modifying the packaged registry:

1. Copy `src/procureai/compliance_rules.toml` to a new file (for example `rules-review.toml`).
2. Adjust `threshold_hours`, `quantile`, or `severity` (`low`, `medium`, `high`). Leave rule identifiers, provenance, and metadata aligned with the registered evaluators.
3. Run with `--config` and a separate output directory:

```powershell
.\.venv\Scripts\python -m procureai compliance --db data/processed/procureai.duckdb --config rules-review.toml --reports reports/compliance_review
```

### Validation constraints and exit codes

- `threshold_hours` must be finite and nonnegative.
- `quantile` must lie strictly between `0` and `1`.
- `severity` must be `low`, `medium`, or `high`.
- Exit `0`: Screening completed (including runs with flagged findings).
- Exit `1`: Invalid configuration, missing database, or structural validation failure.
- Exit `2`: Invalid command syntax.

## Generated Outputs

Default output folder: `reports/compliance`.

| File | Purpose |
|---|---|
| `compliance_summary.md`, `compliance_summary.json` | Human-readable summary and machine-readable snapshot fingerprint, rule registry, coverage, and review shortlist |
| `rule_coverage.csv` | Eligible, evaluable, distinct affected objects, flagged source relationships, and distinct witness payment executions per rule |
| `compliance_evaluations.csv` | Every registered evaluation (`PASS`, `FLAG`, `UNKNOWN`, `NOT_APPLICABLE`) |
| `compliance_findings.csv` | All `FLAG` rows; filter by `unit` or `rule_id` before aggregating |
| `anomaly_evidence.csv` | Event-level witness records linking PO flags to `event_id`, UTC timestamp, `link_rowid`, and `payment_links` |
| `data_quality_exceptions.csv` | Each unresolved invoice-target relationship with direction, qualifier, endpoint IDs, and `raw.object_object` rowid |
| `review_shortlist.csv` | Reproducible manual review examples (up to three per rule) ordered by severity and observed magnitude |

Reviewers can join exports on `finding_id`, trace associations back to `raw.event_object` or `raw.object_object` via `rowid`, and verify timestamps in DuckDB's `events` view.

See [Compliance Rules](COMPLIANCE_RULES.md) for rule semantics and [Compliance Findings](COMPLIANCE_FINDINGS.md) for the baseline dataset results.
