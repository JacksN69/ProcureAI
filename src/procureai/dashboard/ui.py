"""Native Streamlit pages over immutable analytical results."""
import importlib.util
import os
from pathlib import Path
import re

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

from procureai.ai_analyst import ask
from procureai.compliance_rules import INVOICE
from procureai.process_visualization import diagram
from .data import process_svg, scenario, snapshot, source

PAGES = [
    "Executive overview",
    "Process explorer",
    "Compliance & anomalies",
    "AI process analyst",
    "What-if simulation",
    "Data quality & methodology",
]
COLORS = ["#16685f", "#b96737"]


def navigate(page, case=None):
    st.session_state.page = page
    if case:
        st.session_state.current_case = case
        st.session_state.pop("case_pick", None)


def cards(items):
    for col, (label, value, help_text) in zip(st.columns(len(items)), items):
        col.metric(label, value, help=help_text, border=True)


def table(frame):
    st.dataframe(frame, hide_index=True, width="stretch", height="content")


def chart(figure):
    figure.update_layout(height=320, margin=dict(l=8, r=8, t=12, b=8), legend=dict(orientation="h"))
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})


def gaps_table(data):
    fields = [
        "activity",
        "next_activity",
        "frequency",
        "cases",
        "median_hours",
        "p90_hours",
        "example_case",
        "example_event",
        "example_next_event",
    ]
    return (
        data["baseline"]
        .edges.reindex(columns=fields)
        .rename(columns={"frequency": "adjacent pairs", "cases": "orders"})
    )


def hours(value):
    return "Unavailable" if pd.isna(value) else f"{value:.2f} h"


def overview(data):
    m = data["baseline"].metrics
    st.write(
        "This application analyses a simulated SAP Procure-to-Pay event log to identify "
        "process patterns, long elapsed-time intervals and review candidates."
    )
    cards(
        [
            ("Purchase orders", f"{m['purchase_orders']:,}", "Distinct directly represented PO cases."),
            (
                "Median approval",
                hours(m["approval_median_hours"]),
                "Calendar hours from creation to approval, across orders with one ordered pair.",
            ),
            (
                "P90 approval",
                hours(m["approval_p90_hours"]),
                "90th percentile among eligible orders. Includes weekends.",
            ),
        ]
    )
    cards(
        [
            (
                f"Above {data['threshold']:g} h",
                f"{m['approval_above_threshold_orders']:,}",
                f"Strictly above the configured analytical threshold among {m['eligible_approvals']:,} eligible orders.",
            ),
            (
                "Process variants",
                str(m["variants"]),
                "Distinct complete activity sequences among directly represented orders.",
            ),
            (
                "Orders flagged",
                f"{data['affected']:,}",
                "Distinct orders with at least one order-grain analytical flag. Overlapping flags count once.",
            ),
        ]
    )

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Approval elapsed time")
        chart(
            px.histogram(
                data["cases"],
                x="approval_hours",
                nbins=35,
                color_discrete_sequence=COLORS,
                labels={"approval_hours": "Calendar hours"},
            ).update_yaxes(title="Eligible orders")
        )
    with right:
        st.subheader("Most frequent variants")
        chart(
            px.bar(
                data["variants"].head(6),
                x="cases",
                y="variant_id",
                orientation="h",
                color_discrete_sequence=COLORS,
                labels={"cases": "Purchase orders", "variant_id": "Variant"},
            ).update_yaxes(autorange="reversed")
        )

    st.subheader("Longest intervals by P90")
    table(gaps_table(data).iloc[:3, :6])
    st.caption(f"{m['unresolved_invoice_links']:,} unresolved invoice links limit cross-document analysis.")
    st.button("Inspect data quality", on_click=navigate, args=(PAGES[5],))


def explorer(data, root):
    view = st.radio("Graph measure", ["Frequency", "Elapsed time"], horizontal=True)
    svg, status = process_svg(data, root, view == "Elapsed time")
    with st.expander("Directly-follows graph", expanded=True):
        st.image(svg, width=640, alt=f"{view} graph of direct PO milestones")
        st.caption(status + " · Ordered by UTC completion then lexical event ID. Edges count adjacent case occurrences.")
        if status != "Verified report":
            st.code(
                "python -m procureai discover --db data/processed/procureai.duckdb\n"
                "python -m procureai kpis --db data/processed/procureai.duckdb"
            )
        metrics = data["baseline"].metrics
        st.caption(
            f"{metrics['unique_events']:,} unique source events · "
            f"{metrics['event_order_associations']:,} event-to-order associations · "
            f"{metrics['purchase_orders']:,} orders"
        )

    variants = data["variants"]
    filt = st.selectbox("Filter by variant", ["All variants", *variants.variant_id], key="variant_filter")
    selected = variants if filt == "All variants" else variants[variants.variant_id == filt]
    table(selected.head(10))

    cases = data["cases"]
    ids = list(cases.index if filt == "All variants" else cases[cases.variant_id == filt].index)
    if not ids:
        st.info("No orders in this variant.")
        return

    current = st.session_state.get("current_case")
    case = st.selectbox(
        "Investigate purchase order",
        ids,
        index=ids.index(current) if current in ids else 0,
        key="case_pick",
    )
    st.session_state.current_case = case
    row = cases.loc[case]
    st.subheader(case)
    st.caption(f"Variant {row.variant_id} · Approval elapsed {hours(row.approval_hours)} (calendar time)")

    timeline = data["log"]
    table(timeline.loc[timeline.case_id == case, ["timestamp", "activity", "event_id", "resource", "qualifier"]])

    flags = data["findings"]
    found = flags[(flags.object_id == case) & (flags.status == "FLAG")]
    st.write("Applicable flags", ", ".join(found.rule_id) or "None")

    st.subheader("Potential bottlenecks")
    st.caption("Occurrence-weighted calendar hours. Example IDs identify the longest observed pair for each transition.")
    edges = gaps_table(data)
    table(edges)
    if len(edges):
        example = st.selectbox("Bottleneck witness order", edges.example_case.unique())
        st.button("Open witness timeline", on_click=open_case, args=(example,))


def open_case(case):
    st.session_state.variant_filter = "All variants"
    navigate(PAGES[1], case)


def compliance(data):
    df = data["findings"]
    cards(
        [
            (
                "Rule evaluations",
                f"{len(df):,}",
                "Each rule and subject is one evaluation, including invoice-link rows.",
            ),
            ("PO flags", f"{data['order_flags']:,}", "Flagged order-grain evaluations."),
            ("Affected orders", f"{data['affected']:,}", "Distinct orders across order-grain flags."),
        ]
    )
    st.caption(
        "Analytical flags are candidates for manual review. "
        "Repeated activity cannot establish duplicate settlement."
    )

    counts = data["counts"]
    cols = ["rule_id", "name", "provenance", "unit", "eligible", "evaluable", "FLAG", "UNKNOWN", "interpretation"]
    with st.expander("Rule-level results", expanded=True):
        table(counts[counts.rule_id != INVOICE][cols])
        st.write("Data-quality exceptions")
        table(counts[counts.rule_id == INVOICE][cols])

    a, b, c, d = st.columns(4)
    rule = a.selectbox("Rule", ["All rules", *data["rules"]])
    sev = b.selectbox("Severity", ["All", "high", "medium", "low"])
    status = c.selectbox("Status", ["FLAG", "PASS", "UNKNOWN", "NOT_APPLICABLE", "All"])
    priority = d.selectbox("Review priority", ["All records", "Shortlisted only"])
    text = st.text_input("Search subject or finding ID").strip()

    filtered = df
    for col, value, all_value in [
        ("rule_id", rule, "All rules"),
        ("severity", sev, "All"),
        ("status", status, "All"),
    ]:
        if value != all_value:
            filtered = filtered[filtered[col] == value]
    if priority == "Shortlisted only":
        filtered = filtered[filtered.shortlisted]
    if text:
        filtered = filtered[
            filtered.object_id.str.contains(text, regex=False)
            | filtered.finding_id.str.contains(text, regex=False)
        ]

    st.caption(f"{len(filtered):,} matching evaluations")
    if filtered.empty:
        st.info("No evaluations match these filters.")
        return

    page_num = st.selectbox("Results page", range(1, (len(filtered) + 49) // 50 + 1))
    batch = filtered.iloc[(page_num - 1) * 50 : page_num * 50].set_index("finding_id")
    table(batch[["rule_id", "object_id", "status", "severity", "shortlisted"]])

    fid = st.selectbox(
        "Inspect finding",
        batch.index,
        format_func=lambda k: f"{batch.at[k, 'object_id']} · {batch.at[k, 'rule_id']} · {k[:8]}",
    )
    record = batch.loc[fid]
    st.write(record.evidence)
    st.json(
        {
            "finding_id": fid,
            "subject": record.object_id,
            "observed": record.observed,
            "comparison": record.comparison,
            "provenance": record.provenance,
            "events": record.events,
        },
        expanded=False,
    )
    if record.unit == "relationship":
        st.write(
            f"{record.source_object_id} → {record.target_object_id} · "
            f"{record.qualifier} · raw.object_object row {int(record.source_rowid)}"
        )
    else:
        st.button("Open purchase order", on_click=open_case, args=(record.object_id,))
    st.caption(record.limitations)
    st.write("Manual review", record.review)


def analyst(key, case_ids):
    st.caption(
        "Local mode uses verified calculations and needs no API key. "
        "External mode shares only a normalized intent and limited aggregates."
    )
    enabled = bool(
        os.getenv("OPENAI_API_KEY")
        and os.getenv("PROCUREAI_LLM_MODEL")
        and importlib.util.find_spec("openai")
    )
    mode = st.radio(
        "Explanation mode",
        ["Local deterministic"] + (["LLM assisted"] if enabled else []),
        horizontal=True,
    )
    if not enabled:
        st.caption(
            "Local mode is available. To enable provider-assisted explanations, "
            "configure the SDK, model and API key on the server."
        )
    example = st.selectbox(
        "Example question",
        [
            "What is the median approval time?",
            "What are the main bottlenecks?",
            "Why was purchase_order:1037 flagged?",
            "Are there duplicate payments?",
            "Which cases should be reviewed first?",
            "How many invoice relationships are unresolved?",
        ],
    )
    with st.form("analyst_form"):
        question = st.text_input("Question", value=example, max_chars=350, key="question_" + str(example))
        submit = st.form_submit_button("Ask analyst")
    if submit:
        answer = ask(question, key.database, key.config, "llm" if mode == "LLM assisted" else "local")
        st.session_state.answer = (key, mode, answer.replace(str(key.database), key.database.name))
    saved = st.session_state.get("answer")
    if saved and saved[:2] == (key, mode):
        st.subheader("Evidence-backed answer")
        st.text(saved[2])
        cases = sorted(set(re.findall(r"purchase_order:\d+", saved[2])).intersection(case_ids))
        if cases:
            case = st.selectbox("Order in answer", cases)
            st.button("Inspect order timeline", on_click=open_case, args=(case,))
        else:
            st.caption(
                "For further investigation, inspect an order timeline or a rule's source evidence "
                "in Compliance & anomalies."
            )


def simulation(data, key):
    labels = {
        "baseline": "Observed baseline",
        "expedite_approval": "Expedited approvals",
        "accelerate_payments": "Accelerated payments",
    }
    name = st.selectbox(
        "Scenario",
        ["baseline", "expedite_approval", "accelerate_payments"],
        format_func=labels.get,
    )
    st.info("Hypothetical scenario — not an observed business outcome.")
    params = st.columns(2)
    approval = params[0].number_input(
        "Approval cap (hours)",
        min_value=0.01,
        max_value=8760.0,
        value=48.0,
        disabled=name != "expedite_approval",
    )
    payment = params[1].number_input(
        "Payment target (hours)",
        min_value=0.01,
        max_value=8760.0,
        value=24.0,
        disabled=name != "accelerate_payments",
    )
    base, result, new_approval, events, orders, changed = scenario(key, name, approval, payment)
    st.caption(
        f"{events:,} unique events moved · {orders:,} orders affected · "
        f"{changed:,} orders changed variant membership"
    )
    if name == "accelerate_payments":
        st.write(
            "A shared execution gets one time across its order traces. "
            "A goods receipt alone cannot establish invoice readiness."
        )
        measures = [
            "receipt_payment_median_hours",
            "receipt_payment_p90_hours",
            "receipt_payment_above_target_pairs",
            "po_span_median_hours",
        ]
        left, right = base.receipt_payment.hours, result.receipt_payment.hours
        xlabel = "Goods receipt to payment (hours)"
    else:
        st.write("The approval cap assumes timely authorization. Downstream timestamps stay fixed.")
        measures = [
            "approval_median_hours",
            "approval_p90_hours",
            "approval_above_threshold_orders",
            "po_span_median_hours",
        ]
        left, right = data["cases"].approval_hours, new_approval
        xlabel = "Approval elapsed time (hours)"

    comparison = pd.DataFrame(
        [
            {
                "Metric": m.replace("_", " "),
                "Ist · observed": base.metrics[m],
                "Soll · scenario": result.metrics[m],
            }
            for m in measures
        ]
    )
    comparison["Difference"] = comparison["Soll · scenario"] - comparison["Ist · observed"]
    table(comparison)
    st.caption(
        f"{base.metrics['eligible_approvals']:,} eligible orders · Approval threshold {data['threshold']:g} h · "
        f"{base.metrics['receipt_payment_pairs']:,} observed receipt/payment pairs · Payment target {payment:g} h"
    )

    hist = pd.concat(
        [
            pd.DataFrame({"Hours": left, "Timeline": "Ist · observed"}),
            pd.DataFrame({"Hours": right, "Timeline": "Soll · scenario"}),
        ]
    )
    chart(
        px.histogram(
            hist,
            x="Hours",
            color="Timeline",
            barmode="overlay",
            opacity=0.65,
            nbins=40,
            labels={"Hours": xlabel},
            color_discrete_sequence=COLORS,
        )
    )
    with st.expander("Compare process diagrams"):
        for col, title, m in zip(st.columns(2), ["Ist · observed", "Soll · scenario"], [base, result]):
            col.write(title)
            col.image(diagram(m.activities, m.edges, True), width="stretch", alt=title + " performance DFG")


def methodology(data):
    q = data["quality"]
    totals = q["tables"]
    cards(
        [
            (label, f"{totals[k]['imported']:,}", help_text)
            for k, label, help_text in [
                ("event", "Source events", "One recorded completion per event ID."),
                ("object", "Objects", "Registered business object IDs."),
                ("event_object", "Event links", "Qualified event-to-object association rows."),
                ("object_object", "Object links", "Directed object relationship rows."),
            ]
        ]
    )
    st.write(
        "The simulated SAP procurement log was published by Gyunam Park and "
        "Leah Tacke, genannt Unterberg (RWTH Aachen University)."
    )
    st.link_button("Dataset and attribution", "https://zenodo.org/records/8412920")
    st.write(f"Source: {q['source']} · Ingested UTC: {q['ingested_utc']}")
    st.code(q["sha256"], language=None)
    table(pd.DataFrame(q["issues"]))
    st.write(
        f"{q['metrics']['missing_invoice_ids']:,} distinct invoice target IDs are unregistered. "
        "Missing references leave invoice status unknown."
    )
    st.subheader("PM4Py importer reconciliation")
    table(pd.DataFrame(q["pm4py"]["checks"]).T.rename_axis("record").reset_index())
    st.write(
        "Unique events count executions. Associations count links, so a shared payment can appear in several PO cases. "
        "A case follows one registered order. A relationship row links two objects. A finding evaluates one subject under one rule. "
        "Distinct affected orders count each flagged order once across order-grain rules."
    )
    st.write(
        "Milestones use UTC calendar time and source event ID to break ties. Durations include non-working time. "
        "The scenario engine adjusts copies in memory. The analyst explains verified metrics; neither layer establishes misconduct, causes or savings."
    )


def main():
    st.set_page_config(page_title="ProcureAI · Purchasing analysis", layout="wide")
    st.sidebar.title("ProcureAI")
    page = st.sidebar.radio("Purchasing analysis", PAGES, key="page")
    st.sidebar.caption("Simulated SAP data · OCEL 2.0")
    st.title(page)
    try:
        key = source()
        with st.spinner("Loading verified purchasing measures…"):
            data = snapshot(key)
        if page == PAGES[0]:
            overview(data)
        elif page == PAGES[1]:
            explorer(data, Path(os.getenv("PROCUREAI_REPORTS", "reports")))
        elif page == PAGES[2]:
            compliance(data)
        elif page == PAGES[3]:
            analyst(key, data["cases"].index)
        elif page == PAGES[4]:
            simulation(data, key)
        else:
            methodology(data)
    except FileNotFoundError:
        st.warning(
            "The validated database or rule configuration is missing. "
            "Configure PROCUREAI_DB and PROCUREAI_RULES, or build the local snapshot."
        )
        st.code("python -m procureai ingest --input data/raw/ocel2-p2p.sqlite --output data/processed/procureai.duckdb")
    except (ValueError, OSError, KeyError, duckdb.Error):
        st.error(
            "Unable to validate this selection or snapshot. "
            "Check the scenario parameters, rule registry and database using the validate command."
        )
