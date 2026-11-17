# What the simulated log can establish

| Question | Available observation | Additional evidence for a conclusion |
|---|---|---|
| Fraud or duplicate payment | Original execution IDs, their links to orders and payment objects, repeated-activity flags | Bank settlement identities, reversals, authorisations, allocations and an investigation |
| Overdue payment | Timestamp of an execution | Due date, terms and verified settlement date |
| Successful matching | Perform Two-Way Match completion activity | Outcome, tolerances and verified PO/receipt/invoice lines |
| Contractual SLA breach | UTC creation-to-approval interval, cohort and configured comparison | Policy version, applicable calendar, exceptions and owner review |
| Financial savings | Observed calendar gaps in a simulated process | Currency, unit costs, baseline, intervention and validated counterfactual |
| Root cause | Relative completion order and elapsed time | Queue entry, work start, scheduling, resource availability and document history |

PM4Py omits some indirectly linked objects and graph edges. The analyst uses the DuckDB snapshot for complete counts. Missing invoice targets prevent full traversal. A repeated execution or a statistical tail provides a review candidate. Human review determines whether a business policy applies.

The CLI supports a bounded grammar, single-order investigations and a small set of German prompts. It does not run user SQL, repair data, send escalations or predict savings. Hypothetical interventions are available in the [simulation](PHASE5_USAGE.md).
