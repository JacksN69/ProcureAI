"""Resolve a supported analytical question to a reproducible local answer."""
from pathlib import Path

import duckdb

from .ai_evidence import Evidence
from .ai_provider import select_explanation
from .ai_questions import resolve
from .ai_tools import Analytics

LIMITATIONS = {
    "unsupported": (
        "The requested analysis is unsupported or ambiguous.",
        "Ask for the process overview, median approval time, a purchase_order ID, a rule ID or review shortlist.",
    ),
    "invalid_case": (
        "A single valid purchase-order identifier is required.",
        "Use the exact purchase_order:digits identifier from the local case export.",
    ),
    "overdue": (
        "Payment lateness cannot be established from execution timestamps.",
        "Obtain invoice due dates, payment terms and verified settlement dates.",
    ),
    "matching": (
        "Perform Two-Way Match records an activity. A successful match or completed three-way control cannot be established.",
        "Inspect matching outcomes, tolerances and order, receipt and invoice line allocations.",
    ),
    "policy": (
        "The comparison threshold is an analytical configuration. An official SLA breach cannot be established.",
        "Obtain the policy in force, applicable calendar and exception approvals.",
    ),
    "savings": (
        "The simulated observations cannot establish realised savings or financial impact.",
        "Obtain costs, currency, a baseline and comparable intervention outcomes.",
    ),
    "cause": (
        "Elapsed-time associations cannot establish an operational cause.",
        "Review queue entry, service starts, staffing and payment schedules.",
    ),
    "concept": (
        "An analytical flag records a screening condition. Establishing a policy violation requires an applicable verified rule, complete evidence and exception review.",
        "Use the rule's provenance and inspect its witness events.",
    ),
}


def retrieve(request, analytics):
    name = request.intent
    if name in LIMITATIONS:
        limit, review = LIMITATIONS[name]
        return Evidence("scope_guidance", "docs/AI_LIMITATIONS.md", limitation=limit, review=review)
    tools = {
        "overview": analytics.get_process_overview,
        "approval": analytics.get_approval_performance,
        "bottlenecks": analytics.get_bottlenecks,
        "compliance": analytics.get_compliance_summary,
        "case": analytics.investigate_purchase_order,
        "rule": analytics.explain_rule,
        "review": analytics.get_review_shortlist,
        "quality": analytics.get_data_quality_summary,
        "payments": analytics.payment_screen,
        "shared": analytics.payment_screen,
        "relationship": analytics.inspect_relationship,
    }
    return tools[name](request.argument) if request.argument else tools[name]()


def ask(question, path, config, mode):
    if mode not in ("local", "llm"):
        raise ValueError("Mode must be local or llm")
    request = resolve(question)
    if request.intent in LIMITATIONS:
        evidence = retrieve(request, None)
    else:
        path = Path(path).resolve(strict=True)
        with duckdb.connect(str(path), read_only=True) as db:
            evidence = retrieve(request, Analytics(db, path, config))
    if mode == "local":
        return evidence.render() + "\nMode: local deterministic."
    explanation, status = select_explanation(request.intent, evidence)
    suffix = ("\nInterpretation: " + explanation if explanation else "") + "\nMode: " + status
    return evidence.render() + suffix
