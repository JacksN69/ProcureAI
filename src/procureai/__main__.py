"""Command-line interface for ProcureAI."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys

import duckdb

from .compliance_rules import DEFAULT
from .ingestion import ingest
from .reporting import write_reports
from .scenario_config import SCENARIOS, ScenarioConfig
from .validation import validate


def build_parser():
    parser = argparse.ArgumentParser(prog="python -m procureai")
    cmds = parser.add_subparsers(dest="command", required=True)

    build = cmds.add_parser("ingest")
    build.add_argument("--input", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)

    check = cmds.add_parser("validate")
    check.add_argument("--db", type=Path, required=True)

    for cmd in (build, check):
        cmd.add_argument("--reports", type=Path, default=Path("reports"))

    for name in ("discover", "kpis", "bottlenecks"):
        cmd = cmds.add_parser(name)
        cmd.add_argument("--db", type=Path, required=True)
        cmd.add_argument("--reports", type=Path, default=Path("reports/process_mining"))
        if name == "kpis":
            cmd.add_argument("--threshold-hours", type=float, default=72)
        if name == "bottlenecks":
            cmd.add_argument("--percentile", type=float, default=0.95)

    screen = cmds.add_parser("compliance", aliases=["anomalies"])
    screen.add_argument("--db", type=Path, required=True)
    screen.add_argument("--config", type=Path, default=DEFAULT)
    screen.add_argument("--reports", type=Path, default=Path("reports/compliance"))

    analyst = cmds.add_parser("ask")
    analyst.add_argument("--question", required=True)
    analyst.add_argument("--db", type=Path, default=Path("data/processed/procureai.duckdb"))
    analyst.add_argument("--config", type=Path, default=DEFAULT)
    analyst.add_argument(
        "--mode",
        choices=["local", "llm"],
        default=os.getenv("PROCUREAI_AI_MODE", "local"),
    )

    simulation = cmds.add_parser("simulate")
    simulation.add_argument("--scenario", choices=["baseline", *SCENARIOS, "all"], required=True)
    simulation.add_argument("--db", type=Path, required=True)
    simulation.add_argument("--reports", type=Path, default=Path("reports/simulation"))
    simulation.add_argument("--approval-hours", type=float, default=ScenarioConfig.approval_hours)
    simulation.add_argument("--payment-hours", type=float, default=ScenarioConfig.payment_hours)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "simulate":
            from .simulation import run

            config = ScenarioConfig(args.approval_hours, args.payment_hours)
            print(run(args.db, args.scenario, config, args.reports))
            return 0
        if args.command == "ask":
            from .ai_analyst import ask

            print(ask(args.question, args.db, args.config, args.mode))
            return 0
        if args.command in ("compliance", "anomalies"):
            from .compliance_reporting import run

            print(run(args.db, args.reports, args.config))
            return 0
        if args.command in ("discover", "kpis", "bottlenecks"):
            from .process_reports import run

            print(
                run(
                    args.command,
                    args.db,
                    args.reports,
                    getattr(args, "threshold_hours", 72),
                    getattr(args, "percentile", 0.95),
                )
            )
            return 0
        if args.command == "ingest":
            report = ingest(args.input, args.output)
        else:
            with duckdb.connect(str(args.db.resolve(strict=True)), read_only=True) as db:
                report = validate(db)
        write_reports(report, args.reports)
        print(f"{report['status']} | source: {report['source']} | reports: {args.reports}")
        for issue in report["issues"]:
            print(issue["severity"], issue["finding"], issue["count"])
        return int(report["status"] == "error")
    except (OSError, ValueError, KeyError, sqlite3.Error, duckdb.Error) as exc:
        print(f"{args.command} failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
