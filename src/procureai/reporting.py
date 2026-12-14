"""Publish aggregate JSON and Markdown data-quality reports."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def write_reports(report, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ProcureAI ingestion quality",
        "",
        f"**{report['status']}**",
        "",
        f"Source `{report['source']}` · SHA-256 `{report['sha256']}`",
        "",
        f"Ingested {report['ingested_utc']}",
        "",
        "## Findings",
        "",
    ]
    for item in report["issues"]:
        lines.append(f"- {item['severity']} — {item['finding']} ({item['count']})")

    def table(title, headers, rows):
        lines.extend(
            [
                "",
                "## " + title,
                "",
                "| " + " | ".join(headers) + " |",
                "|" + "---|" * len(headers),
            ]
        )
        lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)

    table(
        "SQLite to DuckDB reconciliation",
        ["Table", "Source", "Imported", "Content matches"],
        [(k, v["source"], v["imported"], v["exact_match"]) for k, v in report["tables"].items()],
    )
    for kind, distribution in report["distributions"].items():
        table(f"{kind.title()} types", ["Type", "Count"], distribution.items())
    table("Relationship and milestone checks", ["Check", "Rows"], report["metrics"].items())
    table("Objects without direct events", ["Type", "Objects"], report["indirect_only_by_type"].items())
    table("Duplicate checks", ["Table", "Extra rows"], report["duplicate_rows"].items())
    table("Structural errors", ["Check", "Count"], report["structural_errors"].items())
    table(
        "Columns with missing values",
        ["Column", "NULL", "Blank"],
        [(k, v["nulls"], v["blanks"]) for k, v in report["missing_values"].items()],
    )

    pm = report["pm4py"]
    table(
        f"PM4Py {pm['version']} — {pm['status']}",
        ["Comparison", "Source", "Reader", "Missing", "Extra"],
        [(k, v["source"], v["pm4py"], v["missing"], v["extra"]) for k, v in pm["checks"].items()],
    )
    lines.extend(
        [
            "",
            pm.get("detail", ""),
            f"Unresolved edges retained by reader: {pm.get('unresolved_retained', 'unknown')}.",
            "",
            "Object history includes sparse updates. Missing references limit invoice traversal. "
            "Use resolved_object_links for paths and the source-shaped tables for coverage.",
        ]
    )

    with TemporaryDirectory(dir=folder) as temp:
        for name, content in [
            ("data_quality.md", "\n".join(lines)),
            ("data_quality.json", json.dumps(report, indent=2)),
        ]:
            path = Path(temp) / name
            path.write_text(content + "\n", encoding="utf-8")
            path.replace(folder / name)
