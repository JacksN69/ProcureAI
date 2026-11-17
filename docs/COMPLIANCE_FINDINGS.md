# Purchasing screening | Baseline findings

Export paths below are relative to the repository root. [Generate the local reports](PHASE3_USAGE.md)

**Kurzfassung.** Im simulierten Beschaffungsprozess hatten alle 1.598 Bestellungen eine dokumentierte Freigabe nach ihrer Anlage. Bei 752 Bestellungen dauerte die Freigabe länger als die gewählte Vergleichsgrenze von 72 Stunden. Eine Prüfregel zur Zahlungsabfolge markierte 234 Bestellungen mit einem späteren Wareneingang. Ob eine solche Auffälligkeit eine relevante Prozessabweichung darstellt, muss fachlich geprüft werden. Für die Datenqualität sind außerdem 2.028 Verweise auf fehlende Rechnungsobjekte relevant.

## Default rule results

| Rule | Eligible unit | PASS | FLAG | Flag rate |
|---|---:|---:|---:|---:|
| PO_APPROVAL_DELAY | 1,598 orders | 846 | 752 | 47.06% |
| PO_MILESTONE_INTEGRITY | 1,598 orders | 1,598 | 0 | 0% |
| GOODS_RECEIPT_BEFORE_APPROVAL | 1,598 orders | 1,598 | 0 | 0% |
| PAYMENT_BEFORE_APPROVAL | 1,598 orders | 1,598 | 0 | 0% |
| GOODS_RECEIPT_AFTER_PAYMENT | 1,598 orders | 1,364 | 234 | 14.64% |
| APPROVAL_DURATION_OUTLIER | 1,598 orders | 1,518 | 80 | 5.01% |
| REPEATED_PAYMENT_ACTIVITY | 1,598 orders | 1,283 | 315 | 19.71% |
| INVOICE_RELATIONSHIP_COMPLETENESS | 3,882 relationships | 1,854 | 2,028 | 52.24% |

All eight screens had 100% evaluable coverage under their narrow definitions. UNKNOWN and NOT_APPLICABLE were zero for every rule in this snapshot. Invoice completeness can be evaluated even when its target is missing: the registry lookup establishes the data-quality result. The missing invoice's financial or processing status remains unknown. `reports/compliance/rule_coverage.csv`

## Evidence for review

Across the seven order rules, 1,381 flagged evaluations concern 1,022 distinct POs. The separate 2,028 relationship flags have a different unit. Adding the two groups produces a count of evaluation records only.

1. **Inspect invoice mapping first for cross-document analysis.** Source row 10015 points from purchase_order:529 to the absent invoice receipt:635 with qualifier “Invoice Receipts of Purchase Order”. Across both qualifiers 2,028 flagged rows originate from 582 registered POs and 1,014 registered goods receipts; they target 1,014 distinct unregistered IDs. Each qualifier contributes 1,014 missing targets. Blank invoice status, late payment and skipped matching cannot be inferred from these links.
2. **Review a long approval interval.** Purchase_order:1037 spans 608.25 hours from event:18758 to event:19835. It exceeds both the configurable 72-hour threshold and the baseline P95 of 234.7375 hours. Both flags describe the same pair. The 80 P95 flags are included in the 752 fixed-threshold flags. Routing, policy and business calendar are needed to interpret the elapsed time.
3. **Trace a later receipt.** Purchase_order:1137 has payment event:21171 followed by goods receipt events :21186, :21208 and :21210. The any-later-receipt condition reaches 234 orders and has 163 distinct witness payment executions. The narrower trace-end condition reaches 200. Partial delivery or an advance payment are possible explanations that require document-line allocation and payment terms.
4. **Reconcile payment identity before classifying duplicates.** Purchase_order:350 and purchase_order:351 share event:6586, :6614, :6656, :6858 and :6880. All five events link directly to payment:207. Across the 315 flagged orders the evidence contains 427 distinct execution IDs. No bank settlement confirmation, reversal history or verified duplicate transaction key was supplied. Duplicate settlement remains unknown.

`reports/compliance/review_shortlist.csv` · `reports/compliance/data_quality_exceptions.csv`

## Control feasibility

The before-approval checks are hypothetical policies. Both yielded zero flags for direct order links. They cannot establish conformance with an organisation's actual approval authority, policy version or exceptions. No individual segregation-of-duties test is supported by departmental resource labels.

| Direct path inspected | Observed coverage | Defensible use |
|---|---|---|
| PO ← execution → payment | 1,992 direct PO associations and 1,166 payment-object associations for 1,166 unique executions, 927 payment objects | Compare event order per PO and screen repeated execution IDs. Count distinct payment IDs and executions separately. |
| Goods receipt → invoice; PO → invoice | Each qualifier has 1,941 physical edges, 927 resolved and 1,014 unresolved. The PO qualifier has 927 distinct source POs across all its rows. | Check registration per physical edge. Resolved-only traversal would reduce coverage. |
| Requisition → quotation → PO | “Quotation of PR” has 927 edges; “Purchase Order of Quotation” has 1,598 edges from 927 quotations. | Candidate traversal with branching. Direct requisition creation is documented on only 729 of 927 requisitions. No end-to-end mandatory approval rule evaluated. |
| Invoice receipt ← event → goods receipt | Stored activity Perform Two-Way Match appears 1,941 times, linked to 927 invoice receipts and 1,941 goods receipts. | Observe matching activity. Successful three-way matching requires an outcome and verified line-level quantities, prices and tolerances. |

Due dates and payment terms are needed to evaluate lateness. A person-level actor and authority matrix are needed for approval controls. Reliable settlement keys, bank references, invoice-line allocations and reversal indicators are needed to adjudicate duplicate payment. The simulation provides neither a verified corporate policy nor evidence of misconduct.
