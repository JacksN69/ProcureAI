# What-If Simulation (Ist-Prozess vs. Soll-Prozess)

The simulation module evaluates counterfactual timing scenarios on an in-memory copy of the validated purchase-order projection without modifying the underlying DuckDB snapshot.

## Commands

```powershell
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario baseline
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario expedite_approval
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario accelerate_payments
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all
```

- `baseline` is an identity check producing zero deltas.
- `all` runs `expedite_approval` and `accelerate_payments` independently against the same observed baseline.
- Default caps are defined in `src/procureai/scenario_config.py` (`approval_hours=48`, `payment_hours=24`). All durations are UTC calendar hours.

## Models and Assumptions

### Expedited approvals (`expedite_approval`)

- For every PO with exactly one ordered creation and approval pair, moves the approval timestamp to the earlier of its observed timestamp or `creation + approval_hours` (default: 48 hours).
- If a source event appears on multiple cases, the maximum target timestamp is kept so each execution retains a single consistent timestamp.
- **Assumptions**: Escalation achieves approval by the cap; downstream goods-receipt and payment timestamps remain fixed. The 72-hour long-approval comparison threshold continues to come from the rule registry.

### Accelerated payments (`accelerate_payments`)

- Uses directly preceding `Create Goods Receipt` events on the PO trace as the anchor (the direct PO projection does not include an invoice-receipt milestone).
- Each adjacent `Create Goods Receipt -> Execute Payment` pair proposes `receipt_time + payment_hours` (default: 24 hours).
- For each unique payment execution, chooses the earliest proposed deadline across its linked traces, then bounds it below by its latest observed predecessor across **every** linked PO trace (adding 1 microsecond when needed to preserve lexical `event_id` tie ordering). Executions already earlier than the proposed time are not delayed.
- **Assumptions**: Each shared payment keeps one execution timestamp across all linked orders; no minimum payment-processing duration, capacity constraint, or invoice-readiness check is modeled; earlier payments do not cascade into later payments' predecessor bounds.
- **Shared-execution feasibility**: A 24-hour target can be infeasible across orders sharing one payment. For example, `event:20372` links to `purchase_order:1074` and `purchase_order:1075` (observed receipt gaps 323.15 h and 66.95 h); moving that single execution to the later receipt yields modeled gaps of 256.20 h and 0.00 h.

## Baseline Simulation Results and Sensitivity

All figures below compare the observed simulated SAP baseline against counterfactual model outputs on the same 1,598-order population.

| Metric | Observed (`Ist`) | 48 h approval cap (`Soll`) | 24 h payment target (`Soll`) |
|---|---:|---:|---:|
| Median PO approval hours | 68.02 | 48.00 | 68.02 |
| Mean PO approval hours | 87.47 | 39.65 | 87.47 |
| P90 PO approval hours | 187.53 | 48.00 | 187.53 |
| Orders above 72 hours / 1,598 | 752 | 0 | 752 |
| Median adjacent receipt-to-payment hours | 99.42 | 99.42 | 24.00 |
| P90 adjacent receipt-to-payment hours | 215.60 | 215.60 | 86.86 |
| Pairs above 24 hours / 1,634 | 1,502 | 1,502 | 494 |
| Median first-to-last direct PO span hours | 364.12 | 364.12 | 296.28 |

Key behavioral details:

- **Expedited approvals (48 h)**: Moves 1,031 unique approval events across 1,031 orders. Because goods receipts stay fixed, the median approval-to-receipt interval increases from 72.27 h to 123.98 h, leaving median overall PO span unchanged at 364.12 h.
- **Accelerated payments (24 h)**: Moves 935 unique payment executions affecting 1,584 orders; 494 receipt-to-payment pairs remain above 24 h due to shared-execution predecessor bounds.
- Both default scenarios preserve all 40 activity variants and their case membership, 234 orders with a receipt after payment, 315 orders with repeated payment executions (427 distinct executions), and 2,028 unresolved invoice links (1,014 missing IDs).

### Sensitivity example

Run alternate caps into a separate report folder to preserve default exports:

```powershell
.\.venv\Scripts\python -m procureai simulate --db data/processed/procureai.duckdb --scenario all --approval-hours 72 --payment-hours 48 --reports reports/simulation/sensitivity
```

- At a **72-hour approval cap**: median stays 68.02 h, mean drops to 53.03 h, and P90 becomes 72.00 h.
- At a **48-hour payment target**: median receipt-to-payment gap becomes 48.00 h, P90 is 86.86 h, and median PO span drops to 304.74 h.

## Generated Outputs

Default root folder: `reports/simulation/<scenario>/`.

| File | Grain and contents |
|---|---|
| `overview.md`, `comparison.json` | Scenario assumptions, source fingerprint, affected counts, observed vs. simulated metrics, and signed deltas (percentage deltas are in percentage points) |
| `ist.svg`, `soll.svg` | Observed and simulated performance DFGs showing median and P90 calendar hours |
| `changed_events.csv` | Every changed `(case_id, event_id)` association with observed/simulated UTC timestamps, `hours_earlier`, qualifier, and `link_rowid` (deduplicate `event_id` for unique execution counts) |
| `receipt_payment_pairs.csv` | Paired comparison keyed by `(case_id, event_id, next_event_id)` for independent reconciliation |
| `transitions.csv`, `variants.csv` | Complete Ist vs. Soll edge metrics and full activity-sequence counts |

## Scope Boundaries

Simulated outcomes are hypothetical timing models over direct PO events. Operational feasibility and business recommendations require approval authority, invoice readiness, payment terms, working calendars, and staffing capacity. Neither scenario estimates monetary savings.
