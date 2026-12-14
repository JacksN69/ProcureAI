# Compliance Screening — Baseline Findings

Export paths below are relative to the repository root. See [Compliance](COMPLIANCE.md) to regenerate local reports and [Compliance Rules](COMPLIANCE_RULES.md) for rule definitions.

## Executive Summary

In the simulated SAP purchasing log, all `1,598` purchase orders have a documented creation event followed by an approval event. Under the default analytical threshold of `72` calendar hours, `752` orders (`47.06%`) exceed the cutoff. Across all seven order-grain rules, `1,381` flags occur on `1,022` distinct purchase orders, including `234` orders with a goods receipt strictly after a payment execution and `315` orders with repeated payment executions. Separately, `2,028` invoice-target relationships fail endpoint registration checks (`1,014` distinct missing invoice IDs). Analytical flags are candidates for manual review and do not establish policy breaches without organizational rules and supporting documents.

## Default Rule Results

| Rule | Eligible unit | PASS | FLAG | Flag rate |
|---|---:|---:|---:|---:|
| `PO_APPROVAL_DELAY` | 1,598 orders | 846 | 752 | 47.06% |
| `PO_MILESTONE_INTEGRITY` | 1,598 orders | 1,598 | 0 | 0.00% |
| `GOODS_RECEIPT_BEFORE_APPROVAL` | 1,598 orders | 1,598 | 0 | 0.00% |
| `PAYMENT_BEFORE_APPROVAL` | 1,598 orders | 1,598 | 0 | 0.00% |
| `GOODS_RECEIPT_AFTER_PAYMENT` | 1,598 orders | 1,364 | 234 | 14.64% |
| `APPROVAL_DURATION_OUTLIER` | 1,598 orders | 1,518 | 80 | 5.01% |
| `REPEATED_PAYMENT_ACTIVITY` | 1,598 orders | 1,283 | 315 | 19.71% |
| `INVOICE_RELATIONSHIP_COMPLETENESS` | 3,882 relationships | 1,854 | 2,028 | 52.24% |

All eight rules achieve 100% evaluable coverage under their definitions (`UNKNOWN = 0` and `NOT_APPLICABLE = 0` in this baseline snapshot). `INVOICE_RELATIONSHIP_COMPLETENESS` is evaluable even when its target is missing because the registry lookup establishes endpoint completeness; the missing invoice's processing or payment status remains unknown (`reports/compliance/rule_coverage.csv`).

## Traceable Review Examples

The `1,381` order-level flags (`1,022` distinct POs) and `2,028` relationship-level flags use different counting units and should not be summed as affected orders.

1. **Unresolved invoice mapping (`INVOICE_RELATIONSHIP_COMPLETENESS`)**: `raw.object_object:10015` links `purchase_order:529` to the unregistered `invoice receipt:635` (`Invoice Receipts of Purchase Order`). Across both invoice-target qualifiers, `2,028` flagged edges originate from `582` registered POs and `1,014` registered goods receipts, targeting `1,014` distinct missing invoice IDs (`1,014` per qualifier). Unresolved links do not establish late payment or skipped matching.
2. **Long approval interval (`PO_APPROVAL_DELAY` & `APPROVAL_DURATION_OUTLIER`)**: `purchase_order:1037` spans `608.25` calendar hours from `event:18758` to `event:19835`, exceeding both the `72`-hour threshold and the baseline P95 cutoff (`234.7375` hours). All `80` P95 outlier flags overlap with the `752` fixed-threshold flags.
3. **Goods receipt after payment (`GOODS_RECEIPT_AFTER_PAYMENT`)**: `purchase_order:1137` records payment `event:21171` followed by goods receipts `event:21186`, `event:21208`, and `event:21210`. Across all `234` flagged orders, `163` distinct witness payment executions appear (`200` orders end with a goods receipt). Partial deliveries or advance payments require line-level allocation and payment terms to confirm.
4. **Shared and repeated payment activity (`REPEATED_PAYMENT_ACTIVITY`)**: `purchase_order:350` and `purchase_order:351` share `event:6586`, `event:6614`, `event:6656`, `event:6858`, and `event:6880`, all linked to `payment:207`. Across the `315` flagged orders, `427` distinct execution IDs appear in flag evidence. Without bank settlement keys or reversal records, duplicate settlement remains unknown.

Generated exports: `reports/compliance/review_shortlist.csv`, `reports/compliance/data_quality_exceptions.csv`.

## Control Feasibility and Evidence Gaps

The pre-approval checks (`GOODS_RECEIPT_BEFORE_APPROVAL`, `PAYMENT_BEFORE_APPROVAL`) represent hypothetical policies and produced zero flags on direct order links. Departmental resource labels do not support person-level segregation-of-duties controls.

| Direct path inspected | Observed coverage | Defensible analytical use |
|---|---|---|
| PO ← execution → payment | `1,992` direct PO associations and `1,166` payment-object associations across `1,166` unique executions (`927` payment objects) | Compare event order per PO and screen repeated execution IDs while keeping distinct executions and payment objects separate. |
| Goods receipt → invoice; PO → invoice | `1,941` physical edges per qualifier (`927` resolved, `1,014` unresolved); `927` distinct source POs | Check endpoint registration per physical edge; resolved-only traversal loses half the population. |
| Requisition → quotation → PO | `927` `Quotation of PR` edges; `1,598` `Purchase Order of Quotation` edges from `927` quotations | Candidate traversal with branching; only `729` of `927` requisitions have direct creation events, so no mandatory end-to-end approval rule is evaluated. |
| Invoice receipt ← event → goods receipt | `1,941` `Perform Two-Way Match` events linked to `927` invoice receipts and `1,941` goods receipts | Observe matching activity execution; verifying three-way match success requires outcomes, quantities, prices, and tolerances. |

Evaluating lateness, approval authority violations, or confirmed duplicate payments requires due dates, payment terms, person-level actors, authority matrices, bank settlement references, and reversal history—none of which are supplied by this simulated log.
