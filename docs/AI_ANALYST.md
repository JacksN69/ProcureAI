# AI Process Analyst

The process analyst answers bounded procurement questions over a validated DuckDB snapshot using deterministic local calculations and structured evidence packets. Local mode is the default and requires no API key or network access.

## Local Mode Commands

```powershell
.\.venv\Scripts\python -X utf8 -m procureai ask --question "What is the median approval time?"
.\.venv\Scripts\python -X utf8 -m procureai ask --question "Why was purchase_order:1037 flagged?"
.\.venv\Scripts\python -X utf8 -m procureai ask --question "Are there duplicate payments?"
```

### Options and exit codes

- `--question TEXT` (required): One analytical question at a time.
- `--db PATH`: Path to the validated DuckDB snapshot (default: `data/processed/procureai.duckdb`).
- `--config PATH`: Path to a validated TOML rule registry (default: packaged `compliance_rules.toml`).
- `--mode {local,llm}`: Explanation mode (default: `PROCUREAI_AI_MODE` environment variable, or `local`).
- Exit codes: `0` for answered questions and scope-guidance responses, `1` for runtime or configuration failures, `2` for invalid CLI syntax.

## Supported Question Guide

| Example question | Returned evidence |
|---|---|
| `How many purchase orders are in the dataset?` | Registered and represented orders, unique events, associations, variants, activities, and unresolved link count |
| `What is the median approval time?` / `How many orders exceeded 72 hours?` | Approval duration distribution, configured threshold, and eligible denominator (a different requested threshold returns explicit guidance) |
| `What are the main bottlenecks?` | Up to five adjacent transitions ranked by P90 with affected order counts and witness events |
| `Which compliance rules produced the most flags?` | Order-grain rules sorted by flag count, with relationship-grain invoice completeness listed separately |
| `Explain PO_APPROVAL_DELAY` | German label, logic, eligibility, configuration parameters, provenance, counts, and review guidance |
| `Why was purchase_order:1037 flagged?` / `Investigate purchase_order:350` | Direct timeline, approval pair, linked payment objects, rule witnesses, and outgoing unresolved links |
| `Which cases should be reviewed first?` | Up to ten prioritized examples from the compliance review shortlist |
| `How many invoice relationships are unresolved?` | Unresolved relationship rows, distinct missing IDs, affected source POs, and PM4Py coverage |
| `Inspect raw.object_object:10015` | Original directed source relationship and endpoint registration status |
| `Explain shared payment events` / `Are there duplicate payments?` | Distinct executions, payment objects, PO associations, repeated-activity counts, and settlement-identity limits |
| `What is the difference between an anomaly and a policy violation?` | Distinction between analytical screening flags and adjudicated policy breaches |

Selected German entry points are also supported (for example *Wie viele Bestellungen gibt es?*, *Wie lange dauert eine Freigabe im Median?*, *Wo sind die Engpässe?*, and *Welche Bestellungen zuerst prüfen?*). Answers are rendered in English. Unknown order IDs return an explicit lookup limitation, and unsupported or ambiguous phrasings return scope guidance.

## Optional OpenAI Mode

External LLM mode uses the optional `openai` SDK to pick between two locally authored interpretive sentences for a normalized intent. All numbers, identifiers, and evidence are always computed and rendered locally.

```powershell
.\.venv\Scripts\python -m pip install -e ".[ai]"
# Set OPENAI_API_KEY and PROCUREAI_LLM_MODEL in the calling process environment.
.\.venv\Scripts\python -X utf8 -m procureai ask --mode llm --question "What are the main bottlenecks?"
```

### Data boundary and fallback behavior

- No `.env` file is auto-loaded; set `OPENAI_API_KEY` and `PROCUREAI_LLM_MODEL` in the calling process. Use `--mode local` to override `PROCUREAI_AI_MODE=llm`.
- Requests call the OpenAI Responses API with `store=false` and no tool definitions.
- Only the normalized intent, an allowlist of scalar aggregate fields, and two locally authored option strings are sent. Original user question text, embedded credentials, raw event records, order/payment IDs, timelines, and local file paths are excluded. Case and shortlist intents send no numerical aggregates.
- Missing configuration, provider errors, timeouts, or invalid responses automatically fall back to local deterministic rendering.
- Note: The OpenAI adapter is verified via mocked HTTP transport tests; live API calls have not been executed in verification.

See [AI Architecture](AI_ARCHITECTURE.md), [AI Evaluation](AI_EVALUATION.md), and [AI Limitations](AI_LIMITATIONS.md) for implementation details and boundaries.
