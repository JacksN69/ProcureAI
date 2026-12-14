# AI Analyst and Dataset Limitations

| Question | What the simulated log provides | Additional evidence required for a conclusion |
|---|---|---|
| Fraud or duplicate payment | Original execution IDs, links to orders and payment objects, repeated-activity flags | Bank settlement identities, reversals, authorizations, invoice allocations, and manual investigation |
| Overdue payment | Execution completion timestamp | Invoice due date, payment terms, and verified settlement date |
| Successful matching | `Perform Two-Way Match` completion event | Match outcome, tolerance thresholds, and verified PO/receipt/invoice line items |
| Contractual SLA breach | UTC creation-to-approval interval, cohort statistics, and configured comparison threshold | Active policy version, working calendar, approved exceptions, and owner review |
| Financial savings | Observed calendar gaps in a simulated process | Currency, unit costs, validated baseline, intervention costs, and measured counterfactual |
| Root cause | Relative completion order and elapsed calendar hours | Queue entry, work start, payment-run schedules, staffing capacity, and document history |

## Architectural Boundaries

- **Authoritative data source**: Because PM4Py omits `489` indirectly linked material objects and `3,645` object links, the analyst reads directly from the validated DuckDB snapshot. Unregistered invoice targets (`1,014` distinct IDs across `2,028` links) still prevent complete cross-document traversal.
- **Screening vs. adjudication**: A repeated execution or statistical tail identifies a review candidate. Human review against real business policy determines whether an actual violation occurred.
- **Bounded interface**: The analyst supports a fixed grammar, single-order investigations, parameterized relationship lookups, and selected German prompts. It never executes user SQL, modifies data, triggers escalations, or predicts financial savings. For hypothetical timing interventions, see [Simulation](SIMULATION.md).
