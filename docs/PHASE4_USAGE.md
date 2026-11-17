# Ask the process analyst

Run these commands in PowerShell. The default mode is local. The project venv needs the project dependencies and a validated DuckDB snapshot.

```powershell
.\.venv\Scripts\python -X utf8 -m procureai ask --question "What is the median approval time?"
.\.venv\Scripts\python -X utf8 -m procureai ask --question "Why was purchase_order:1037 flagged?"
.\.venv\Scripts\python -X utf8 -m procureai ask --question "Are there duplicate payments?"
.\.venv\Scripts\python -m pytest -q
```

## Question guide

| Ask | Response |
|---|---|
| How many purchase orders are in the dataset? | Registered and represented orders, projected events, associations, variants and activities |
| How many orders exceeded 72 hours? | Duration distribution, configured threshold and eligible denominator. A different requested threshold is identified explicitly. |
| What are the main bottlenecks? | Up to five adjacent transitions ranked by P90, with affected orders and witness events |
| Which compliance rules produced the most flags? | Order-grain rules sorted by flag count, with relationship-grain completeness listed separately |
| Explain PO_APPROVAL_DELAY | German label, method, eligibility, configuration, provenance, counts and review action |
| Investigate purchase_order:350 | Direct timeline, approval pair, payment objects, rule witnesses and source references |
| Which cases should be reviewed first? | Up to ten examples from the review shortlist |
| How many invoice relationships are unresolved? | Unresolved rows, missing IDs, affected source POs and importer coverage |
| Inspect raw.object_object:10015 | Original directed link and registration of its endpoints |
| Explain shared payment events | Distinct executions, payment objects, PO associations and repeated-activity screening |
| What is the difference between an anomaly and a policy violation? | Explanation of screening and the evidence required for adjudication |

German entry points include *Wie viele Bestellungen gibt es?*, *Wie lange dauert eine Freigabe im Median?*, *Wo sind die Engpässe?* and *Welche Bestellungen zuerst prüfen?*. Answers are in English. Ask one question at a time. An unsupported wording returns guidance. Unknown case IDs return a lookup limitation. `--db PATH` selects a local snapshot; `--config PATH` selects an existing validated rule registry in TOML format. The default database is data/processed/procureai.duckdb.

## Optional OpenAI mode

```powershell
.\.venv\Scripts\python -m pip install -e ".[ai]"
# Set OPENAI_API_KEY securely in the process environment.
# Set PROCUREAI_LLM_MODEL to a Responses API model available to your account.
.\.venv\Scripts\python -X utf8 -m procureai ask --mode llm --question "What are the main bottlenecks?"
```

The SDK is optional. The repository contains an empty .env.example. No dotenv file is automatically loaded. Use --mode local to override an environment setting of PROCUREAI_AI_MODE=llm. External mode may incur provider charges. It sends a normalized intent, selected numerical aggregates and two approved interpretations to the OpenAI Responses API with store=false. Original questions, credentials embedded in questions, raw event text, IDs, timelines, database files and local paths are excluded from the message body. The API key authenticates the SDK request. Case and shortlist requests send no numerical aggregates.

Missing configuration, provider errors or invalid selections return the local answer and a mode message. A live call has not been verified. The CLI returns 0 for answered questions and scope guidance, 1 for runtime/configuration failures and 2 for invalid command syntax.
