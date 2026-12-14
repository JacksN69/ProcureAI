# Evidence-Grounded AI Analyst Architecture

The process analyst separates question parsing, validated analytical execution, structured evidence rendering, and optional LLM interpretation selection:

1. **Question parsing (`ai_questions.py`)**: Maps one user question to a fixed intent plus an optional bounded argument (known rule ID, `purchase_order:<digits>`, `raw.object_object:<rowid>`, or threshold hours). Untrusted text never becomes SQL or executable code; prompt-override and SQL-like patterns route directly to `unsupported`.
2. **Allowlisted analytical tools (`ai_tools.py`)**: Runs through the validated purchase-order projection on a read-only DuckDB connection using bound SQL parameters. Reuses `case_metrics`, `summarize`, `discover`, `analyze`, `evaluate`, `coverage`, and `shortlist`, caching derived views on the `Analytics` instance for the current snapshot.
3. **Structured evidence (`ai_evidence.py`)**: Records each `Fact` with its classification (`OBSERVATION`, `ANALYTICAL FLAG`, `HYPOTHESIS`, `RECOMMENDATION`, `LIMITATION`), values, measurement basis, tool name, source fingerprint, ingestion timestamp, and interpretation limits. Non-finite values and incomplete records fail validation. Formatted output rounds floats to two decimal places while structured dicts retain full precision.
4. **Deterministic rendering (`ai_analyst.py`)**: Dispatches only to allowlisted tool methods and renders facts alongside their units, denominators, and identifiers. Scope guidance requires no database connection. Answers are always computed from the live DuckDB snapshot rather than potentially stale CSV files.
5. **Optional LLM selection (`ai_provider.py`)**: When explicitly configured, asks the OpenAI Responses API (`store=false`) to pick between two locally authored interpretive sentences (`"a"` or `"b"`) for that intent, sending only the normalized intent and an allowlist of scalar numeric aggregates. Case and shortlist intents send no numeric aggregates. Only a strict `{"choice": "a" | "b"}` JSON object is accepted; any extra keys, invalid values, or errors fall back to deterministic local rendering.

## Design Trade-Off

Restricting external models to selecting between pre-approved interpretations varies explanatory emphasis without allowing fabricated numbers, unverified causal claims, or misattributed IDs. Because all supported queries target known structured measures and records, no embeddings, vector store, or agent server is needed.

When multiple rules share witness evidence (for example, `PO_APPROVAL_DELAY` and `APPROVAL_DURATION_OUTLIER` flagging the same creation/approval pair), the analyst emits the exact same witness event IDs so reviewers can see the overlap directly.
