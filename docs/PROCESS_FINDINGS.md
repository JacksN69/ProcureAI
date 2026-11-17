# Ist-Prozess | Purchasing in the simulated SAP log

Export paths below are relative to the repository root. [Generate the local reports](PHASE2_USAGE.md)

**For the purchasing process owner.** Across all 1,598 purchase orders, the median time from creation to approval was 68.02 calendar hours. The longest typical gap in the order trace was between a goods receipt and a subsequent payment execution (median 99.42 hours). Invoice and matching events are visible from other object perspectives and can occur within this interval. The direct order trace cannot assign its elapsed hours to a particular team.

## Observations

All orders began with creation, followed by approval and a goods receipt. All also had a directly linked payment execution. In 1,398 traces the last event was payment and in 200 it was a goods receipt. The PO view captures neither requisition initiation nor invoice matching. `reports/process_mining/process_discovery.md`

| Common sequence after creation and approval | Orders | Share | Median first-to-last hours | Example order |
|---|---:|---:|---:|---|
| Two receipts, payment | 311 | 19.46% | 354.87 | purchase_order:0 |
| Three receipts, payment | 288 | 18.02% | 351.17 | purchase_order:1004 |
| One receipt, payment | 277 | 17.33% | 279.28 | purchase_order:1002 |

These three sequences cover 876 orders (54.82%). The log yielded 40 variants. Repeated goods receipts are common. The 2,208 receipt-to-receipt transitions involve 1,210 orders (75.72%); the median gap is 27.38 hours and P90 is 100.77. Repetition can be consistent with deliveries in parts. Confirming that explanation requires line-level quantities and delivery assignments. `reports/process_mining/process_variants.csv`

**Approval.** All 1,598 orders had exactly one creation and one approval, in timestamp order. The mean was 87.47 hours, the median 68.02, P90 187.53 and P95 234.74. The range was one minute to 608.25 hours. A configurable 72-hour comparison threshold flags 752 orders (47.06%). No business calendar or approved service target was supplied. `reports/process_mining/purchase_order_cases.csv`

### Potential bottlenecks

Each row below reaches all 1,598 orders. Times are occurrence-weighted. The evidence IDs identify the longest observed pair for that transition.

| Adjacent completions | Occurrences | Median h | P90 h | Middle 50% width (IQR h) | Order and event pair |
|---|---:|---:|---:|---:|---|
| Goods receipt → payment | 1,634 | 99.42 | 215.60 | 94.46 | purchase_order:1134 · event:20804 → event:21482 |
| Approval → goods receipt | 1,598 | 72.27 | 199.43 | 97.97 | purchase_order:1039 · event:18980 → event:20038 |
| Creation → approval | 1,598 | 68.02 | 187.53 | 86.67 | purchase_order:1037 · event:18758 → event:19835 |

The first transition has the highest median and P90. Approval to receipt has the widest middle 50% spread. At the default strict within-transition P95 threshold, 82 receipt-to-payment intervals exceed 254.31 hours. All intervals remain in the distributions. The complete ranking includes frequency, distinct-case coverage, extreme values and evidence IDs. `reports/process_mining/bottlenecks.csv` · `reports/process_mining/long_intervals.csv`

### Coverage and limitations

One payment, event:1002, is linked to purchase_order:34, :35 and :36. Those traces contain three occurrences of a single source event. The PO view contains 8,404 unique events, 9,230 associations and 7,632 adjacent pairs. One pair shares a timestamp; lexical event ID breaks the tie reproducibly.

| Other perspective | Registered / directly linked | Distinct direct events | Appropriate use and boundary |
|---|---:|---:|---|
| Requisition | 927 / 927 | 2,385 | RFQ, creation, approval and delegation coverage. Only 729 have direct creation, so a start-based duration needs a smaller denominator. |
| Invoice receipt | 927 / 927 | 5,048 | Observe invoice creation, two-way match execution and payment. No match outcome or due date; repeated milestones need explicit pairing. |
| Payment | 927 / 927 | 1,166 | Count executions per payment. A single activity gives limited process-order information. |
| Goods receipt | 1,941 / 1,941 | 9,090 | Connect receipt, invoice, match and payment milestones by direct events. Repeated receipts complicate pairing. |
| Quotation | 927 / 927 | 4,123 | RFQ creation and associated PO creation/approval; multiple orders may share a quotation. |
| Material | 2,296 / 1,807 | 1,458 | Upstream requisition activity only. Direct traces omit 489 registered materials. |

The 2,028 unresolved object links point to 1,014 unregistered invoice IDs. The DuckDB raw and resolved views remain available separately. No cross-object paths were used to infer missing cases, and PM4Py received only the verified PO projection. Secondary views above are coverage assessments. `reports/process_mining/perspectives.csv`

## Questions for operations

Which calendar, approval limits and escalation policy applied during the observation period? Which receipts represent partial shipments? Can invoice-line allocation, posting timestamps, settlement dates and payment-run schedules explain long receipt-to-payment gaps? Are work-start or queue-entry timestamps available to distinguish processing from elapsed time?

## Optimisation hypotheses

An earlier reminder might shorten the approval tail. A different payment-run schedule might change the receipt-to-payment distribution. Both require operational evidence about calendars, routing, payment terms and feasible interventions before estimating an effect.

## Recommendation

Review the three traceable examples above with purchasing and accounts payable. Establish milestone meanings, permitted exceptions and a business-approved threshold before converting the measurements into a compliance rule. The simulation provides no evidence of realised savings.
