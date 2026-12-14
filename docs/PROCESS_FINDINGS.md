# Process Findings — Simulated SAP Purchasing Log

Export paths below are relative to the repository root. See [Process Analysis](PROCESS_ANALYSIS.md) to regenerate local reports.

## Summary

Across all `1,598` directly represented purchase orders, the median interval from creation to approval is `68.02` calendar hours (`P90 = 187.53 h`). The longest typical adjacent transition in the direct PO trace is between goods receipt and payment execution (median `99.42` hours across `1,634` adjacent pairs). Invoice creation and matching occur on other object perspectives and may take place within that interval.

## Observed Flow and Variants

Every purchase order begins with `Create Purchase Order`, followed by `Approve Purchase Order` and `Create Goods Receipt`, and includes at least one directly linked `Execute Payment`. The last direct PO event is `Execute Payment` in `1,398` orders and `Create Goods Receipt` in `200` orders. Requisition initiation and invoice matching are outside the direct PO projection (`reports/process_mining/process_discovery.md`).

| Common sequence after creation and approval | Orders | Share | Median first-to-last hours | Example order |
|---|---:|---:|---:|---|
| Two receipts, payment | 311 | 19.46% | 354.87 | `purchase_order:0` |
| Three receipts, payment | 288 | 18.02% | 351.17 | `purchase_order:1004` |
| One receipt, payment | 277 | 17.33% | 279.28 | `purchase_order:1002` |

These top three sequences account for `876` orders (`54.82%`) out of `40` distinct variants. Repeated goods receipts are frequent: `2,208` receipt-to-receipt transitions span `1,210` orders (`75.72%`) with a median gap of `27.38` hours (`P90 = 100.77 h`). This pattern is consistent with partial deliveries, though confirmation requires line-level quantities and delivery assignments (`reports/process_mining/process_variants.csv`).

### Approval elapsed time

All `1,598` orders have exactly one creation and one approval in timestamp order:

- **Mean**: `87.47 h` | **Median**: `68.02 h` | **P90**: `187.53 h` | **P95**: `234.74 h` | **Range**: `1` minute to `608.25 h`
- **Analytical threshold (`72 h`)**: `752` orders (`47.06%`) exceed `72` calendar hours. No business calendar or contractual SLA is provided in the dataset (`reports/process_mining/purchase_order_cases.csv`).

## Potential Bottlenecks

Each transition below occurs in all `1,598` orders. Times are occurrence-weighted calendar hours, and witness IDs show the longest observed pair per transition.

| Adjacent completions | Occurrences | Median h | P90 h | IQR h | Longest observed example |
|---|---:|---:|---:|---:|---|
| Goods receipt → payment | 1,634 | 99.42 | 215.60 | 94.46 | `purchase_order:1134` (`event:20804` → `event:21482`) |
| Approval → goods receipt | 1,598 | 72.27 | 199.43 | 97.97 | `purchase_order:1039` (`event:18980` → `event:20038`) |
| Creation → approval | 1,598 | 68.02 | 187.53 | 86.67 | `purchase_order:1037` (`event:18758` → `event:19835`) |

Goods receipt to payment has the highest median and P90; approval to goods receipt has the widest interquartile range. At the strict within-transition P95 cutoff (`254.31 h`), `82` receipt-to-payment intervals appear in the tail list while all observations remain in the distribution (`reports/process_mining/bottlenecks.csv`, `reports/process_mining/long_intervals.csv`).

## Multi-Object Coverage and Boundaries

Because one execution can link to multiple orders (for example `event:1002` links to `purchase_order:34`, `purchase_order:35`, and `purchase_order:36`), the PO projection contains `8,404` unique source events, `9,230` event-to-order associations, and `7,632` adjacent pairs. One adjacent pair shares a timestamp and is ordered reproducibly by lexical `event_id`.

| Object perspective | Registered / directly linked | Distinct direct events | Scope and boundary |
|---|---:|---:|---|
| `purchase_requisition` | 927 / 927 | 2,385 | Covers RFQ, creation, approval, and delegation; only `729` have direct creation, requiring a smaller denominator for start-based durations. |
| `invoice receipt` | 927 / 927 | 5,048 | Covers invoice creation, two-way match execution, and payment; lacks match outcomes and due dates. |
| `payment` | 927 / 927 | 1,166 | Counts executions per payment object; single activity limits process-order visibility. |
| `goods receipt` | 1,941 / 1,941 | 9,090 | Connects receipt, invoice, match, and payment directly; repeated receipts require explicit pairing rules. |
| `quotation` | 927 / 927 | 4,123 | Connects RFQ creation with PO creation/approval; multiple POs can share one quotation. |
| `material` | 2,296 / 1,807 | 1,458 | Upstream requisition activity only; `489` registered materials lack direct event links. |

All `2,028` unresolved object links point to `1,014` unregistered invoice IDs and remain preserved in DuckDB. No inferred cross-object paths are used to construct PO traces (`reports/process_mining/perspectives.csv`).

## Operational Follow-Up Questions

- Which working calendar, approval limits, and escalation rules apply to the observed period?
- Which repeated goods receipts correspond to planned partial shipments?
- Do invoice posting dates, payment-run schedules, or payment terms explain long receipt-to-payment gaps?
- Are queue-entry or work-start timestamps available to separate active processing from waiting time?

Hypothetical timing interventions (approval escalation caps and payment targets) are explored separately in [Simulation](SIMULATION.md) and do not constitute realized savings.
