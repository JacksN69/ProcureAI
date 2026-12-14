"""Rank elapsed gaps and retain traceable examples and all tail observations."""
import pandas as pd


def analyze(pairs, case_count, percentile):
    if not 0 < percentile < 1:
        raise ValueError("Tail percentile must be between zero and one")
    rows, tails = [], []
    for (activity, successor), group in pairs.groupby(["activity", "next_activity"]):
        hours = group.hours
        longest = group.sort_values(
            ["hours", "case_id", "event_id"],
            ascending=[False, True, True],
        ).iloc[0]
        cutoff = hours.quantile(percentile)
        tail = group[group.hours > cutoff].copy()
        tail["cutoff_hours"] = cutoff
        tails.append(tail)
        distinct_cases = group.case_id.nunique()
        rows.append(
            {
                "activity": activity,
                "next_activity": successor,
                "frequency": len(group),
                "cases": distinct_cases,
                "percent_cases": 100 * distinct_cases / case_count,
                "median_hours": hours.median(),
                "p90_hours": hours.quantile(0.9),
                "min_hours": hours.min(),
                "max_hours": hours.max(),
                "iqr_hours": hours.quantile(0.75) - hours.quantile(0.25),
                "tail_percentile": percentile,
                "cutoff_hours": cutoff,
                "tail_occurrences": len(tail),
                "tail_cases": tail.case_id.nunique(),
                "example_case": longest.case_id,
                "example_event": longest.event_id,
                "example_next_event": longest.next_event_id,
            }
        )
    if not rows:
        return pd.DataFrame(), pairs.assign(cutoff_hours=None)
    ranked = pd.DataFrame(rows).sort_values(["p90_hours", "activity"], ascending=[False, True])
    return ranked, pd.concat(tails, ignore_index=True)
