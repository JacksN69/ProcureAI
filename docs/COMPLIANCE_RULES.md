# Compliance Rule Catalogue

Each purchase-order evaluation uses registered `purchase_order` objects and direct `event_object_relations` joined by original `event_id`. Witness records retain `activity`, UTC timestamp, `qualifier`, and `raw.event_object` `link_rowid`. Payment checks additionally join each `Execute Payment` event to its direct `payment` links. `INVOICE_RELATIONSHIP_COMPLETENESS` evaluates directed `raw.object_object` rows at the relationship grain.

The packaged registry (`src/procureai/compliance_rules.toml`) defines each rule's English and German labels, category, provenance, severity, eligibility, logic, parameters, limitations, and recommended manual review action.

| Rule ID | Evidence and comparison | Interpretation |
|---|---|---|
| `PO_APPROVAL_DELAY` | Exactly one creation and one approval in nondecreasing time order; flags elapsed calendar hours strictly greater than `threshold_hours` (default `72`). | Analytical threshold (equality passes); no contractual SLA is supplied. |
| `PO_MILESTONE_INTEGRITY` | Counts direct creation and approval events; flags missing, repeated, or reversed milestones (`UNKNOWN` if a unique pair has a missing timestamp). | Observed structural invariant; an absent event alone does not establish an unauthorized purchase. |
| `GOODS_RECEIPT_BEFORE_APPROVAL` | Compares all directly linked goods receipts with a unique approval; flags any receipt strictly earlier than approval. | Hypothetical policy; actual exceptions require company policy and authorization records. |
| `PAYMENT_BEFORE_APPROVAL` | Compares all directly linked payment executions with a unique approval; flags any execution strictly earlier than approval. | Hypothetical policy; report affected POs separately from distinct execution IDs. |
| `GOODS_RECEIPT_AFTER_PAYMENT` | Compares all receipts with the earliest timestamped payment on the PO; flags any receipt strictly later than that payment. | Descriptive sequence screen; establishes temporal order without allocating invoices or deliveries. |
| `APPROVAL_DURATION_OUTLIER` | Uses the same eligible approval cohort; flags durations strictly above the cohort linear sample quantile (default `0.95`). | Analytical tail; retains all observations and overlaps with `PO_APPROVAL_DELAY`. |
| `REPEATED_PAYMENT_ACTIVITY` | Counts distinct `Execute Payment` IDs per PO; flags orders with more than one execution when timestamps and direct payment links are present. | Exploratory screen; repeated executions (even on one payment object) do not confirm duplicate settlement. |
| `INVOICE_RELATIONSHIP_COMPLETENESS` | Evaluates each goods-receipt-to-invoice or PO-to-invoice edge in `object_edge_status` by `source_rowid`, `qualifier`, and endpoint registration. | Data-quality screen; an unregistered endpoint flags the link while leaving missing invoice status unknown. |

## Statuses and Denominators

- **`PASS`**: Meets the rule comparison.
- **`FLAG`**: Matches the screening condition.
- **`UNKNOWN`**: The rule applies, but evidence is missing or ambiguous (for example missing/repeated/reversed approval pairs, missing timestamps, or exact timestamp ties on pre-approval checks when no strictly earlier event exists).
- **`NOT_APPLICABLE`**: A prerequisite comparison activity is absent on the order.

Formulas:

- `eligible = PASS + FLAG + UNKNOWN`
- `evaluable = PASS + FLAG`
- `flag_rate_pct = 100 * FLAG / evaluable` (null when `evaluable == 0`)
- `evidence_coverage_pct = 100 * evaluable / eligible` (null when `eligible == 0`)

Order-grain rules evaluate every registered `purchase_order` (including orders with no direct events). `INVOICE_RELATIONSHIP_COMPLETENESS` evaluates invoice-target relationship rows. Structural or reconciliation errors halt execution with exit code `1`.

## Review Shortlist Priority

The shortlist selects up to three `FLAG` records per rule, ordered by severity (`high`, `medium`, `low`), then descending observed magnitude (duration or count), then lexical `object_id` and `finding_id`. Shortlist priority sets a deterministic manual review order and does not estimate fraud probability or financial impact.

## Stable IDs and Evidence Traceability

Each `finding_id` is the SHA-256 hex digest of `[rule_id, unit, object_id]`. Changing thresholds can change an evaluation's `status` while keeping its `finding_id` stable. `link_rowid` references `raw.event_object` and `source_rowid` references `raw.object_object`. Event JSON arrays preserve `(event_id, timestamp, qualifier, link_rowid, payment_links)` witnesses; distinct witness executions can be smaller than total executions on affected orders.
