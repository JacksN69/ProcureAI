"""Allowlisted evidence queries over the validated local snapshot."""
from functools import cached_property

from .ai_evidence import Evidence
from .bottlenecks import analyze
from .compliance_engine import evaluate
from .compliance_reporting import coverage, shortlist
from .compliance_rules import DELAY, INVOICE, REPEAT, registry
from .process_kpis import case_metrics, summarize
from .process_projection import project


class Analytics:
    def __init__(self, db, path, config):
        self.db = db
        self.path = path
        self.rules = registry(config)
        self.log, self.quality = project(db, allow_unlinked=True)

    def evidence(self, tool, tables):
        reference = (
            f"{self.path} [{tables}]; source SHA-256 {self.quality['sha256']}; "
            f"snapshot {self.quality['ingested_utc']}"
        )
        return Evidence(tool, reference)

    @cached_property
    def cases(self):
        return case_metrics(self.log)

    @cached_property
    def results(self):
        rows, _ = evaluate(self.db, self.rules, projection=(self.log, self.quality))
        return rows

    @cached_property
    def by_rule(self):
        return {key: coverage([r for r in self.results if r["rule_id"] == key]) for key in self.rules}

    def get_process_overview(self):
        from .process_discovery import discover, transitions

        variants, _, _, _ = discover(self.log, self.cases, transitions(self.log))
        e = self.evidence("get_process_overview", "objects, events, event_object_relations")
        e.add(
            "Purchase-order perspective",
            "Direct associations and complete activity sequences",
            registered_orders=self.quality["metrics"]["purchase_orders"],
            represented_orders=len(self.cases),
            unique_events=self.log.event_id.nunique(),
            associations=len(self.log),
            variants=len(variants),
            activities=sorted(self.log.activity.unique()),
        )
        e.add(
            "Graph coverage",
            "Source object graph",
            unresolved_links=self.quality["metrics"]["unresolved_object_links"],
        )
        e.limitation = "A shared execution contributes one occurrence to each linked order trace."
        return e

    def get_approval_performance(self, requested=""):
        threshold = self.rules[DELAY]["threshold_hours"]
        e = self.evidence("get_approval_performance", "events, objects, event_object_relations")
        if requested and float(requested) != threshold:
            e.limitation = (
                "That threshold differs from the configured comparison. "
                "Ask for approval performance or supply the intended rule configuration."
            )
            return e
        kpis = summarize(self.log, self.cases, threshold)
        e.add(
            "Approval elapsed time",
            "UTC completion to completion, one ordered creation/approval pair per eligible PO",
            eligible_orders=kpis["eligible"],
            **{stat + "_hours": kpis["approval_hours"][stat] for stat in ("median", "mean", "p90", "p95")},
        )
        e.add(
            "Configured comparison",
            "Strictly above threshold; denominator is eligible orders",
            "ANALYTICAL FLAG",
            threshold_hours=threshold,
            orders=kpis["above_threshold"],
            percent=kpis["above_percent"],
        )
        e.limitation = "Calendar time includes weekends and scheduled waits. A contractual SLA requires an applicable policy."
        return e

    def get_bottlenecks(self, limit=5):
        from .process_discovery import transitions

        edges, _ = analyze(transitions(self.log), len(self.cases), 0.95)
        e = self.evidence("get_bottlenecks", "events, event_object_relations")
        for r in edges.head(limit).itertuples():
            e.add(
                f"{r.activity} to {r.next_activity}",
                "Consecutive direct PO events; occurrence-weighted; example is longest pair",
                occurrences=r.frequency,
                affected_orders=r.cases,
                median_hours=r.median_hours,
                p90_hours=r.p90_hours,
                example_order=r.example_case,
                events=[r.example_event, r.example_next_event],
            )
        e.limitation = (
            "These gaps include intervening work on other documents. "
            "Their operational causes require queue, calendar or scheduling records."
        )
        return e

    def rule_fact(self, e, key):
        stats, rule = self.by_rule[key], self.rules[key]
        unit = "invoice-target relationship rows" if key == INVOICE else "purchase orders"
        e.add(
            key,
            f"{unit}; {rule['provenance']}",
            "ANALYTICAL FLAG" if key != INVOICE else "OBSERVATION",
            name_en=rule["name"],
            eligible=stats["eligible"],
            evaluable=stats["evaluable"],
            flags=stats["FLAG"],
            unknown=stats["UNKNOWN"],
            coverage_percent=stats["evidence_coverage_pct"],
            flag_percent=stats["flag_rate_pct"],
        )

    def get_compliance_summary(self):
        e = self.evidence(
            "get_compliance_summary",
            "events, event_object_relations, object_edge_status; compliance rule evaluations",
        )
        po_flags = [r for r in self.results if r["unit"] == "purchase_order" and r["status"] == "FLAG"]
        e.add(
            "Screening coverage",
            "All enabled rules; distinct order subjects exclude relationship rows",
            rules=len(self.rules),
            evaluations=len(self.results),
            order_flags=len(po_flags),
            affected_orders=len({r["object_id"] for r in po_flags}),
        )
        for key in sorted(self.rules, key=lambda k: (k == INVOICE, -self.by_rule[k]["FLAG"], k)):
            self.rule_fact(e, key)
        e.limitation = (
            "Overlapping flags can concern one order. "
            "A verified policy, applicability and exceptions are needed to adjudicate a breach."
        )
        return e

    def explain_rule(self, key):
        rule = self.rules[key]
        e = self.evidence("explain_rule", "compliance rule evaluations; compliance_rules.toml")
        self.rule_fact(e, key)
        params = {k: rule[k] for k in ("quantile", "threshold_hours") if k in rule}
        e.add(
            "Rule definition",
            "Validated rule registry",
            label_de=rule["german"],
            logic=rule["logic"],
            eligibility=rule["eligibility"],
            **params,
        )
        e.limitation, e.review = rule["limitations"], rule["review"]
        return e

    def investigate_purchase_order(self, key):
        e = self.evidence(
            "investigate_purchase_order",
            "objects, events, event_object_relations, object_edge_status",
        )
        exists = self.db.execute(
            "SELECT count(*) FROM objects WHERE ocel_type = 'purchase_order' AND ocel_id = ?",
            [key],
        ).fetchone()[0]
        if not exists:
            e.limitation = "No registered purchase order matches that identifier in this snapshot."
            return e

        rows = [r for r in self.results if r["object_id"] == key and r["unit"] == "purchase_order"]
        delay = next(r for r in rows if r["rule_id"] == DELAY)
        e.add(
            "Purchase order",
            "Unique ordered milestone pair; UTC calendar hours",
            order=key,
            approval_hours=delay["observed"],
            milestone_event_ids=[x["event_id"] for x in delay["events"]],
        )
        payments = next(r for r in rows if r["rule_id"] == REPEAT)
        linked = {x["event_id"]: [p["payment_id"] for p in x["payment_links"]] for x in payments["events"]}
        for event in self.log[self.log.case_id == key].itertuples():
            extra = {"payment_objects": linked[event.event_id]} if event.event_id in linked else {}
            e.add(
                event.activity,
                "Direct PO event in timestamp and source ID order",
                event_id=event.event_id,
                utc=event.timestamp.isoformat(),
                qualifier=event.qualifier,
                **extra,
            )
        flags = [r for r in rows if r["status"] == "FLAG"]
        e.add(
            "Order screening",
            "Order-grain evaluations",
            flags=len(flags),
            unknown=sum(r["status"] == "UNKNOWN" for r in rows),
        )
        for r in flags:
            e.add(
                r["rule_id"],
                f"{r['provenance']}; {r['evidence']}",
                "ANALYTICAL FLAG",
                observed=r["observed"],
                comparison=r["comparison"],
                finding_id=r["finding_id"],
                witness_events=[x["event_id"] for x in r["events"]],
            )
        unresolved = self.db.execute(
            "SELECT count(*) FROM unresolved_object_links WHERE ocel_source_id = ?",
            [key],
        ).fetchone()[0]
        e.add("Unresolved outgoing links", "Source relationship rows from this PO", rows=unresolved)
        e.limitation = (
            "A recorded interval or sequence does not establish cause, "
            "settlement identity or breach of an applicable policy."
        )
        e.review = "Review the order history, applicable policy and payment allocations."
        return e

    def get_review_shortlist(self, limit=10):
        e = self.evidence("get_review_shortlist", "compliance rule evaluations; qualified links and events")
        indexed = {r["finding_id"]: r for r in self.results}
        for item in shortlist(self.results)[:limit]:
            r = indexed[item["finding_id"]]
            extra = {k: r[k] for k in ("source_object_id", "target_object_id", "qualifier") if k in r}
            e.add(
                r["rule_id"],
                f"{item['reason']}; {r['provenance']}",
                "RECOMMENDATION",
                subject=r["object_id"],
                finding_id=r["finding_id"],
                observed=r["observed"],
                events=item["event_ids"],
                **extra,
            )
        e.limitation = "Review priority ranks examples by severity and magnitude. Fraud probability is unknown."
        return e

    def get_data_quality_summary(self):
        e = self.evidence("get_data_quality_summary", "unresolved_object_links, ingestion_metadata")
        e.add(
            "Missing invoice references",
            "Source invoice-target paths evaluated by the completeness rule",
            unresolved_rows=self.by_rule[INVOICE]["FLAG"],
            distinct_missing_ids=self.by_rule[INVOICE]["distinct_missing_target_ids"],
            affected_source_orders=self.by_rule[INVOICE]["affected_orders"],
        )
        pm = self.quality["pm4py"]
        for kind in ("objects", "object_object"):
            check = pm["checks"].get(kind)
            if check:
                e.add(
                    "PM4Py " + kind,
                    "Disposable PM4Py importer check",
                    source_rows=check["source"],
                    imported_rows=check["pm4py"],
                    omitted=check["missing"],
                )
        if "resolved_edges_omitted" in pm:
            e.add("Resolved graph coverage", "Importer comparison", omitted_valid_links=pm["resolved_edges_omitted"])
        e.limitation = (
            "Unregistered invoice targets prevent complete traversal. "
            "Their payment and processing status remain unknown."
        )
        return e

    def payment_screen(self):
        e = self.explain_rule(REPEAT)
        e.tool = "payment_screen"
        metrics = self.quality["metrics"]
        e.add(
            "Execution identity",
            "All direct PO links versus distinct source executions",
            unique_executions=metrics["payment_events"],
            order_associations=metrics["payment_po_links"],
            payment_objects=metrics["payment_objects"],
            unique_executions_in_flag_evidence=self.by_rule[REPEAT]["distinct_payment_events_in_flag_evidence"],
        )
        e.limitation = (
            "This simulated log cannot establish fraud or duplicate settlement. "
            "Shared links and repeated activities are review evidence."
        )
        e.review = "Reconcile bank settlement references, reversals and invoice-line allocations."
        return e

    def inspect_relationship(self, rowid):
        e = self.evidence("inspect_relationship", "object_edge_status, raw.object_object")
        row = self.db.execute(
            """SELECT ocel_source_id, ocel_target_id, ocel_qualifier, missing_source, missing_target
            FROM object_edge_status WHERE source_rowid = ?""",
            [int(rowid)],
        ).fetchone()
        if row:
            e.add(
                "Qualified source relationship",
                "Directed registry lookup",
                relationship=f"raw.object_object:{rowid}",
                source=row[0],
                target=row[1],
                qualifier=row[2],
                missing_source=row[3],
                missing_target=row[4],
            )
            e.limitation = "Endpoint registration alone does not determine invoice processing or payment status."
        else:
            e.limitation = "No matching source relationship exists in this snapshot."
        return e
