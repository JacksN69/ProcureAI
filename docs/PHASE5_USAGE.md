# Simulation of Ist-Prozess and Soll-Prozess

*KI-gestützte Analyse und Simulation von Beschaffungsprozessen.*

From PowerShell, use the project virtual environment and validated snapshot.

```powershell
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario baseline
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario expedite_approval
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario accelerate_payments
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all
.\.venv\Scripts\python -m pytest -q
```

`all` runs two independent counterfactuals against the same observed input. `baseline` is an identity check with zero deltas. The command opens DuckDB read-only, verifies the snapshot, then copies the direct PO projection in memory. The public scenario defaults live in scenario_config.py. All reported times are UTC calendar hours.

## Models and assumptions

**Expedited approvals.** For each PO with exactly one ordered creation and approval, take the earlier of its observed approval and its creation timestamp plus the configured cap. Default 48 hours. This assumes escalation actually delivers approval by the deadline. Escalation alone would not guarantee that outcome. Hold creation, delivery and payment times fixed. The separate comparison for long approvals comes from the rule registry (72 hours in the baseline).

**Accelerated payments.** The modeled anchor is **goods receipt**. The PO projection does not provide a directly linked invoice-receipt milestone. Identify consecutive goods-receipt → payment pairs on the observed PO traces. Each pair proposes a deadline of its receipt time plus 24 hours by default. For each unique execution, choose the earliest proposed deadline and constrain it to occur at or after its latest observed predecessor on **every** linked PO trace. Preserve the source event-ID ordering for ties by adding one microsecond to the predecessor bound when needed. Keep the observed execution time if it is earlier. Payments without a directly preceding goods receipt on any linked trace stay at their observed time. The model does not propagate an earlier payment into subsequent payments' predecessor bounds.

This produces one timestamp per payment regardless of the number of orders it touches. The model permits same-time completions and assumes no minimum payment processing time, available capacity, or invoice-readiness constraint. A 24-hour target can be infeasible across shared traces. For example, event:20372 links to orders 1074 and 1075. Their observed receipt gaps were 323.15 and 66.95 hours. Moving that single execution to the later receipt yields modeled gaps of 256.20 and 0.00 hours.

## Results and sensitivity

| Metric | Observed | 48-hour approval scenario | 24-hour payment scenario |
|---|---:|---:|---:|
| Median PO approval hours | 68.02 | 48.00 | 68.02 |
| Mean PO approval hours | 87.47 | 39.65 | 87.47 |
| P90 PO approval hours | 187.53 | 48.00 | 187.53 |
| Orders above 72 hours / 1,598 | 752 | 0 | 752 |
| Median adjacent receipt-to-payment hours | 99.42 | 99.42 | 24.00 |
| P90 adjacent receipt-to-payment hours | 215.60 | 215.60 | 86.86 |
| Pairs above 24 hours / 1,634 | 1,502 | 1,502 | 494 |
| Median first-to-last direct PO event hours | 364.12 | 364.12 | 296.28 |

Approval moves earlier on 1,031 orders. The median approval-to-receipt gap grows from 72.27 to 123.98 hours because the goods receipts stay fixed. The payment scenario moves 935 unique executions on 1,584 orders. Both default runs preserve all 40 activity variants and their case membership. Each has 234 orders with a later goods receipt, and 315 orders with repeated payments involving 427 distinct executions. The 2,028 unresolved invoice links to 1,014 absent IDs are carried forward as source limitations.

Run sensitivity analysis in a separate folder to retain the defaults:

```powershell
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all --approval-hours 72 --payment-hours 48 --reports reports/simulation/sensitivity
```

At a **72-hour approval cap**, the median stays at 68.02 hours, the mean falls to 53.03 and P90 becomes 72.00. At a **48-hour payment target**, the median receipt-to-payment gap is 48.00 hours, P90 is 86.86 and the median PO span is 304.74. Reporting against a different payment target changes the exceedance comparison on both sides. These sensitivities describe the assumptions' effects on the same fixed population.

## Inspecting the results

Open the scenario overview in Markdown or either SVG in a browser. Each scenario folder contains:

| File | Grain and interpretation |
|---|---|
| overview.md and comparison.json | Parameters, source fingerprint, case counts, observed and simulated KPIs, and signed deltas. A percentage delta is in percentage points. |
| ist.svg and soll.svg | Directly-follows graphs with median and P90 hours for adjacent completions. Node labels count case occurrences. |
| changed_events.csv | One changed case/event association with both UTC timestamps, qualifier and original event-object rowid. Deduplicate event_id for execution counts. |
| receipt_payment_pairs.csv | Paired comparison keyed by PO, goods-receipt event ID and payment event ID. Timestamps and gaps for both timelines permit independent reconciliation. |
| transitions.csv and variants.csv | All DFG edge frequencies and durations, and counts per full sequence including repetitions. |

`reports/simulation/expedite_approval/overview.md` · `reports/simulation/accelerate_payments/overview.md`

First-to-last spans cover the direct PO projection. Operational recommendations require release authority, invoice and settlement linkage, payment terms, scheduling constraints, capacity and an applicable calendar. Neither scenario supplies a monetary savings estimate.
