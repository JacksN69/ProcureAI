"""Process discovery, KPI, and bottleneck report generation from a validated snapshot."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pm4py

from .bottlenecks import analyze
from .process_discovery import discover, transitions
from .process_kpis import case_metrics, summarize
from .process_projection import perspectives, project
from .process_visualization import diagram


def md_table(frame):
    columns = [str(c) for c in frame.columns]

    def cell(value):
        rendered = f"{value:,.2f}" if isinstance(value, float) else str(value)
        return rendered.replace("|", "\\|")

    header = "| " + " | ".join(columns) + " |"
    divider = "|" + "---|" * len(columns)
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)]
    return "\n".join([header, divider, *body])


def run(command, path, folder, threshold=72, percentile=0.95):
    with duckdb.connect(str(Path(path).resolve(strict=True)), read_only=True) as db:
        log, quality = project(db)
        scope = perspectives(db)
    cases = case_metrics(log)
    kpis = summarize(log, cases, threshold)
    pairs = transitions(log)
    variants, assignment, starts, ends = discover(log, cases, pairs)
    if kpis["eligible"] != quality["metrics"]["valid_po_pairs"]:
        raise ValueError("Approval eligibility disagrees with independent SQL check")
    cases["variant_id"] = assignment
    edges, tails = analyze(pairs, len(cases), percentile)

    provenance = f"Source {quality['source']} · SHA-256 `{quality['sha256']}` · snapshot {quality['ingested_utc']}."
    kpis.update(
        source=quality["source"],
        sha256=quality["sha256"],
        ingested_utc=quality["ingested_utc"],
        variants=len(variants),
        transitions=len(pairs),
        starts=starts,
        ends=ends,
    )
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as temp:
        out = Path(temp)
        if command == "discover":
            log.to_csv(out / "purchase_order_projection.csv", index=False)
            variants.to_csv(out / "process_variants.csv", index=False)
            scope.to_csv(out / "perspectives.csv", index=False)
            edges.drop(
                columns=["tail_percentile", "cutoff_hours", "tail_occurrences", "tail_cases"],
                errors="ignore",
            ).to_csv(out / "directly_follows.csv", index=False)
            for name, performance in [("purchase_order_dfg.svg", False), ("performance_dfg.svg", True)]:
                (out / name).write_text(diagram(kpis["activities"], edges, performance), encoding="utf-8")
            report = [
                "# Ist-Prozess | Direct purchase-order events",
                provenance,
                f"PM4Py {pm4py.__version__} discover_dfg, frequency variant, case_id, activity and timestamp keys. "
                f"All {len(cases):,} cases and {len(log):,} associations included. "
                f"Independent grouping verified all {len(pairs):,} adjacent pairs.",
                "![Frequency DFG](purchase_order_dfg.svg)",
                "![Performance DFG](performance_dfg.svg)",
                "Ordering uses UTC completion time then lexical event ID. "
                f"{kpis['same_time_adjacent_pairs']} adjacent pairs have equal timestamps. "
                "Their internal order is conventional.",
                f"Trace starts: {starts}. Trace ends: {ends}. These are observed sequences, with no inferred gateways.",
                f"## Most frequent variants ({variants.head(5).percent.sum():.2f}% in the first five)",
                md_table(variants.head(5)),
                "## Direct coverage by object type",
                md_table(scope),
                f"{quality['metrics']['unresolved_object_links']:,} object links have unresolved endpoints. "
                "They remain in DuckDB. All projections here use direct event links. "
                "Cross-document durations require an explicit allocation rule.",
            ]
            (out / "process_discovery.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")
        elif command == "kpis":
            cases.to_csv(out / "purchase_order_cases.csv")
            (out / "process_kpis.json").write_text(
                json.dumps(kpis, indent=2, allow_nan=False) + "\n",
                encoding="utf-8",
            )
            milestone_rows = "\n".join(
                f"| {activity} | {v['associations']} | {v['events']} | {v['cases']} |"
                for activity, v in kpis["activities"].items()
            )
            text = [
                "# Purchase-order KPIs",
                provenance,
                f"{len(cases):,} purchase orders · {kpis['unique_events']:,} unique events · "
                f"{len(log):,} associations · {len(variants)} variants.",
                f"## Approval elapsed time ({kpis['eligible']:,} eligible orders, {kpis['excluded']} excluded)",
                "Exactly one creation and one approval in timestamp order. "
                "All durations use calendar hours. Quantiles use linear interpolation.",
                "\n".join(
                    f"- {k}: {v:.2f} h" if v is not None else f"- {k}: unavailable"
                    for k, v in kpis["approval_hours"].items()
                ),
                f"{kpis['above_threshold']} eligible orders exceed {threshold:g} hours ({kpis['above_percent']}%).",
                "## Direct milestones",
                "| Activity | Case occurrences | Unique events | Orders |\n|---|---:|---:|---:|\n"
                + milestone_rows,
                "Case spans run from first to last direct event. "
                "A repeat is an occurrence after the first of that activity within the same case. "
                "Monthly distributions in the JSON group eligible orders by UTC creation month. "
                "Per-case evidence is in purchase_order_cases.csv.",
            ]
            (out / "process_kpis.md").write_text("\n\n".join(text) + "\n", encoding="utf-8")
        elif command == "bottlenecks":
            edges.to_csv(out / "bottlenecks.csv", index=False)
            tails.to_csv(out / "long_intervals.csv", index=False)
        else:
            raise ValueError("Unknown process command")
        for file in out.iterdir():
            file.replace(folder / file.name)
    return (
        f"{command}: {len(cases)} orders, {kpis['unique_events']} events, "
        f"{len(log)} associations, {len(variants)} variants | {folder}"
    )
