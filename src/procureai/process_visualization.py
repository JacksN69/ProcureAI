"""Standalone SVG for the directly linked purchasing activities."""
from html import escape


def diagram(activity_counts, edges, performance):
    labels = [
        "Create Purchase Order",
        "Approve Purchase Order",
        "Create Goods Receipt",
        "Execute Payment",
    ]
    nodes = [a for a in labels if a in activity_counts] + sorted(set(activity_counts) - set(labels))
    y_pos = {node: 140 + 145 * i for i, node in enumerate(nodes)}
    height = 230 + 145 * (len(nodes) - 1)
    title = "Elapsed time between events" if performance else "Purchase-order event flow"
    subtitle = (
        "Edge labels show median and P90 calendar hours."
        if performance
        else "Edge labels count adjacent event pairs across order traces."
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
        f'viewBox="0 0 880 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title}</title><desc id="desc">{subtitle} Nodes show case-event occurrences.</desc>',
        '<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10Z" fill="#176e70"/></marker></defs>',
        "<style>text{font-family:Arial,sans-serif;fill:#17354a}.title{font-size:28px;font-weight:bold}"
        ".label{font-size:16px}.sub{font-size:14px}.node{font-size:18px;font-weight:bold}</style>",
        '<rect width="100%" height="100%" fill="#fafbf7"/>',
    ]

    def text(x, yy, value, kind="label", align="start"):
        svg.append(f'<text x="{x}" y="{yy}" class="{kind}" text-anchor="{align}">{escape(str(value))}</text>')

    text(32, 42, title, "title")
    text(32, 69, subtitle, "sub")

    for row in edges.itertuples(index=False):
        a, b = y_pos[row.activity], y_pos[row.next_activity]
        label = f"{row.median_hours:.1f} / {row.p90_hours:.1f} h" if performance else f"{row.frequency:,} pairs"
        if a == b:
            path = f"M530 {a - 12} C645 {a - 64} 645 {a + 64} 530 {a + 12}"
            tx, ty = 625, a + 5
        elif b < a:
            path = f"M270 {a} C165 {a} 165 {b} 270 {b}"
            tx, ty = 44, (a + b) / 2
        else:
            path = f"M400 {a + 30} L400 {b - 30}"
            tx, ty = 415, (a + b) / 2 + 5
        svg.append(f'<path d="{path}" fill="none" stroke="#176e70" stroke-width="2.5" marker-end="url(#tip)"/>')
        text(tx, ty, label)

    for node, yy in y_pos.items():
        svg.append(
            f'<rect x="270" y="{yy - 29}" width="260" height="58" rx="8" fill="#e2f0eb" stroke="#61938f"/>'
        )
        text(400, yy - 2, node, "node", "middle")
        text(400, yy + 18, f"{activity_counts[node]['associations']:,} occurrences", "sub", "middle")

    text(32, height - 14, "Direct purchase-order links · completion timestamps · simulated SAP log", "sub")
    return "\n".join(svg + ["</svg>"])
