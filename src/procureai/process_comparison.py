"""Measure each scenario on the same units and direct PO links as the baseline."""
from dataclasses import dataclass

import pandas as pd

from .bottlenecks import analyze
from .compliance_engine import PAY, RECEIPT
from .process_discovery import transitions
from .process_kpis import case_metrics, distribution, summarize


@dataclass
class Measures:
    metrics: dict
    edges: pd.DataFrame
    variants: pd.Series
    activities: dict
    receipt_payment: pd.DataFrame


def measure(log, quality, threshold, payment_target):
    cases = case_metrics(log)
    kpis = summarize(log, cases, threshold)
    pairs = transitions(log)
    receipt_pay = pairs[(pairs.activity == RECEIPT) & (pairs.next_activity == PAY)]
    edges, _ = analyze(pairs, len(cases), 0.95)
    payments = log[log.activity == PAY]
    first_pay = payments.groupby("case_id").timestamp.min()
    receipts = log[log.activity == RECEIPT]
    later = receipts[receipts.timestamp > receipts.case_id.map(first_pay)]
    repeats = payments.groupby("case_id").event_id.nunique()
    repeated_orders = repeats[repeats > 1].index
    gaps = distribution(receipt_pay.hours)
    sequences = log.groupby("case_id").activity.agg(tuple)
    stats = {
        "purchase_orders": len(cases),
        "eligible_approvals": kpis["eligible"],
        "unique_events": kpis["unique_events"],
        "event_order_associations": len(log),
        **{"approval_" + q + "_hours": kpis["approval_hours"][q] for q in ("median", "mean", "p90", "p95")},
        "approval_above_threshold_orders": kpis["above_threshold"],
        "approval_above_threshold_percent": kpis["above_percent"],
        "receipt_payment_pairs": len(receipt_pay),
        "receipt_payment_orders": receipt_pay.case_id.nunique(),
        **{"receipt_payment_" + q + "_hours": gaps[q] for q in ("median", "mean", "p90")},
        "receipt_payment_above_target_pairs": int((receipt_pay.hours > payment_target).sum()),
        **{"po_span_" + q + "_hours": kpis["observed_span_hours"][q] for q in ("median", "mean", "p90")},
        "receipt_after_payment_orders": later.case_id.nunique(),
        "repeated_payment_orders": len(repeated_orders),
        "repeated_payment_unique_executions": payments[payments.case_id.isin(repeated_orders)].event_id.nunique(),
        "unresolved_invoice_links": quality["invoice_link_counts"][0],
        "missing_invoice_ids": quality["invoice_link_counts"][1],
        "variants": sequences.nunique(),
    }
    return Measures(stats, edges, sequences, kpis["activities"], receipt_pay)
