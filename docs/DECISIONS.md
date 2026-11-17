# Engineering decisions

| Decision | Reason |
|---|---|
| Copy the download once into ignored data/raw and audit by read-only URI. | Preserves the source and makes the inspection command reproducible from the project root. |
| Count distinct objects in the registry. | Counting typed history rows would count a document again when an attribute changes. |
| Start mining with directly linked PO milestones. | Creation and approval each cover every registered PO exactly once. Invoice activities require their own perspective. |
| Preserve unresolved links and derive a resolved view. | This retains evidence of coverage loss and avoids guessing which invoice was intended. |

## Storage and validation

- Keep OCEL registries, directed edges, qualifiers and sparse change rows together in DuckDB. Direct events, objects and links have different counting units. Build case traces only after selecting a business object.
- Use embedded DuckDB for SQL views over the full graph and per-table content reconciliation. No network database or SQLite scanner extension is required.
- Publish all 20,402 object links and expose a filtered view of 18,374 resolved edges. Missing endpoints are source warnings. An altered row digest or broken event-object link is an error that blocks publication.
- Compare PM4Py on a disposable copy by record content and multiplicity. The 489 materials absent from its object registry affect 1,617 otherwise resolved links. Keep the SQLite-derived mirror authoritative.
- Use a project-local Python 3.14 environment and record the exact dependency versions in requirements-windows.lock. A same-directory temporary database permits replacement after successful validation and avoids appending duplicates on reruns.
## Event projection

- Use the registered purchase_order type and direct qualified links for all PO results. Projecting orders by inferred invoice paths would add unverified associations.
- Count distinct event IDs for workload, case-event pairs for trace occurrences, and distinct PO IDs for coverage. Reject ambiguity at the case-event grain.
- Use UTC plus lexical source event ID for deterministic ordering. The single tied pair has a zero elapsed gap.
- Use the PM4Py frequency DFG over the validated projection and reconcile every edge independently. Display all six transitions in SVG. An observed sequence does not establish an SAP control-flow rule.
- Default to a configurable 72-hour approval comparison and a strict within-transition P95 tail. These choices support comparison without assuming an SLA or inferring a cause.
- Keep secondary analysis at the direct-coverage level. Invoice due dates, matching outcomes and verified cross-document allocation are unavailable.
## Screening and evidence

- Evaluate deterministic, versionable comparisons before adding AI. Each finding can be reproduced from a source fingerprint, rule configuration and evidence key.
- Keep the analytical hour threshold, cohort percentile and review severities configurable. The two pre-approval policy screens have hypothetical provenance. A policy owner must supply applicability and exceptions before escalation.
- Keep observed milestone integrity, statistical/sequence screens, hypothetical controls and source-link completeness distinct. Missing or ambiguous prerequisites yield UNKNOWN when a rule applies. An absent endpoint can still definitively fail the narrow registry lookup.
- Rank manual review examples by severity, observed magnitude and stable identifiers. Keep the fixed and percentile approval checks visibly correlated. No score estimates guilt, loss or fraud probability.
- Preserve execution identity across shared orders. Additional receipts and repeated executions can be explained as observations; determining their cause requires human review. Missing invoice targets supply evidence about data quality only.
- The analyst can explain all eight rules with their units, evidence, definitions and limits. Provide aggregate facts first, retain record-level lookup locally, and distinguish a hypothetical control from an actual company policy.
## Analyst grounding

- Use existing structured analytical functions and verify the snapshot on read. The questions target known measures and cases, so a vector index would add another source of truth.
- Normalize the question locally. Outside the documented grammar, ask the user to rephrase or explain which evidence is missing. Bind case and relationship lookups as data.
- Render facts from typed evidence and offer the optional provider a choice among approved interpretations. Free-form claims would permit invented numbers or real IDs used in an incorrect context.
- Make local mode the default. External mode requires explicit selection, a key and a model. Send limited aggregates and a normalized intent. Keep case IDs, payment IDs, timelines and original question text local.
- Verify the SDK with a mock transport. Treat live access to a provider and model as a separate operational check. Keep observations, intervention assumptions and simulated outputs explicitly labelled.
## Scenario timing

- Choose approval and receipt-to-payment timing because both have identifiable source milestones and tested counting units. Define caps in calendar hours so changing a parameter gives a reproducible sensitivity comparison without random draws.
- Read the validated DuckDB snapshot once per run and evaluate each scenario on its own projection copy. Preserve source IDs, qualifiers and original timestamps in separate observed/simulated evidence columns.
- Use a goods receipt as the direct PO anchor. Resolve competing receipt deadlines for a shared execution onto one timestamp, bounded by all observed direct predecessors. Report remaining above-target pairs explicitly. Invoice clearance and financial feasibility require additional evidence.
- Hold other completions fixed. Rebuild the DFG, PO span and variant frequencies from each scenario timeline. An earlier intermediate milestone can lengthen the next measured gap while leaving the last milestone in place.

## Dashboard and packaging

- Reuse the same projection, rule evaluators and scenario calculations as the CLI so a finding can be checked outside the browser.
- Fingerprint both files before reusing a cached result. A replacement snapshot at the same path or a threshold edit can change a KPI. Keep connections short-lived and read-only.
- Render a source-derived graph when a saved SVG or its metadata disagrees with the current result. Keep personal questions and answers in session state.
- Bind the demonstration server to loopback. Docker uses a read-only bind mount for the database. CI uses synthetic inputs independently of the published-data tests and resolves dependencies on the runner platform.
