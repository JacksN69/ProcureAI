# Engineering Decisions

## Source Audit and Modeling Foundations

| Decision | Rationale |
|---|---|
| Keep the raw SQLite file read-only in ignored `data/raw/` and open it via `mode=ro&immutable=1`. | Preserves the original source byte-for-byte and ensures reproducible audits. |
| Count distinct objects in the `objects` registry rather than typed detail tables. | Typed object tables store sparse attribute-change history; counting detail rows would double-count documents. |
| Start process mining with directly linked `purchase_order` milestones. | Every registered PO has exactly one direct creation and approval event; invoice activities require their own object perspective. |
| Retain unresolved object links alongside a filtered `resolved_object_links` view. | Preserves coverage-loss evidence instead of guessing missing invoice targets. |

## Storage and Validation

- Store OCEL registries, directed edges, qualifiers, and sparse attribute updates together in embedded DuckDB. No external database server or SQLite scanner extension is required.
- Publish all `20,402` object links and expose `18,374` resolved links in a separate view. Missing endpoints are recorded as source warnings, while altered row digests or broken event-object links are errors that block publication.
- Reconcile PM4Py on a disposable SQLite copy using multiset comparisons. Because PM4Py omits `489` indirectly linked material objects and `1,617` resolved edges touching them, the DuckDB mirror remains authoritative.
- Stage DuckDB builds in a same-directory temporary file and replace the target atomically after validation passes, preventing partial writes or duplicated rows on rebuilds.

## Process Projection and Discovery

- Project directly from registered `purchase_order` objects and direct qualified event links rather than inferred cross-object paths.
- Separate counting units explicitly: distinct `event_id` for source-event workload, `(case_id, event_id)` rows for trace occurrences, and distinct `case_id` for order coverage. Reject ambiguity at the `(case_id, event_id)` grain.
- Order traces by UTC `timestamp` followed by lexical `event_id` for deterministic tie-breaking.
- Cross-check adjacent pair frequencies against `pm4py.discover_dfg` and render standalone SVGs with zero external layout dependencies.
- Keep the default 72-hour approval threshold and strict within-transition P95 tail configurable so they act as transparent analytical benchmarks rather than assumed SLAs.

## Compliance Screening

- Implement deterministic, versionable rules in a validated TOML registry before introducing any AI layer, ensuring every finding is reproducible from source fingerprint, configuration, and evidence key.
- Keep observed milestone integrity, analytical/sequence screens, hypothetical policy controls, and data-quality completeness explicitly distinguished by `category` and `provenance`.
- Use four statuses (`PASS`, `FLAG`, `UNKNOWN`, `NOT_APPLICABLE`) so missing or ambiguous prerequisites are never silently treated as passes.
- Preserve execution identity across orders sharing a payment event and rank manual review shortlist examples deterministically without claiming fraud probability or financial impact.

## Evidence-Grounded Analyst

- Route questions to existing validated analytical functions rather than an embeddings/vector store, avoiding a second source of truth.
- Parse questions through a bounded local grammar (`ai_questions.py`) and bind all SQL identifiers as parameters; reject prompt-override attempts and unsupported queries cleanly.
- Render all numbers, units, denominators, and IDs locally from typed `Evidence` objects. Restrict optional external LLM usage to choosing between two locally authored interpretive sentences using only allowlisted scalar aggregates (keeping case IDs, timelines, and raw question text local).
- Default to offline local mode and verify OpenAI SDK compatibility with mocked HTTP transport while clearly documenting that live API calls remain an external operational check.

## Simulation

- Model approval-cap and receipt-to-payment interventions deterministically in calendar hours so sensitivity runs are reproducible without stochastic sampling.
- Run each scenario on an independent in-memory copy of the validated PO projection while preserving original IDs, qualifiers, and observed timestamps alongside modeled values.
- Enforce one timestamp per shared payment execution bounded below by all its observed PO predecessors, and report remaining above-target pairs explicitly.
- Hold unmodeled downstream milestones fixed so users can see clearly when shortening an intermediate step increases a subsequent waiting gap without reducing total order span.

## Dashboard and Packaging

- Reuse the exact CLI projection, compliance, analyst, and simulation modules in Streamlit so browser findings match CLI exports.
- Key Streamlit caches by database and rule-registry paths plus SHA-256 content hashes, opening short-lived read-only DuckDB connections per cache miss.
- Verify saved DFG SVGs against the current snapshot metadata and fall back to on-the-fly rendering if missing or stale.
- Bind local servers to loopback (`127.0.0.1`), run Docker as a non-root user with read-only data mounts, and keep portable synthetic CI tests separate from local real-data checks.
