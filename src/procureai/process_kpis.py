"""Calendar-hour measures over direct PO event associations."""
import math

CREATE = "Create Purchase Order"
APPROVE = "Approve Purchase Order"


def case_metrics(log):
    groups = log.groupby("case_id")
    cases = groups.timestamp.agg(first="min", last="max")
    cases["observed_hours"] = (cases["last"] - cases["first"]).dt.total_seconds() / 3600
    cases["repeat_occurrences"] = groups.size() - groups.activity.nunique()
    for label, prefix in [(CREATE, "create"), (APPROVE, "approve")]:
        subset = log[log.activity == label].groupby("case_id")
        cases[prefix + "_count"] = subset.size().reindex(cases.index, fill_value=0)
        for col in ["timestamp", "event_id"]:
            cases[prefix + "_" + col] = subset[col].first().where(cases[prefix + "_count"] == 1)
    duration = (cases.approve_timestamp - cases.create_timestamp).dt.total_seconds() / 3600
    cases["approval_hours"] = duration.where(duration >= 0)
    return cases


def distribution(values):
    values = values.dropna()
    if values.empty:
        return dict.fromkeys(["min", "median", "mean", "p90", "p95", "max"])
    return {
        "min": float(values.min()),
        "median": float(values.median()),
        "mean": float(values.mean()),
        "p90": float(values.quantile(0.9)),
        "p95": float(values.quantile(0.95)),
        "max": float(values.max()),
    }


def summarize(log, cases, threshold):
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("Approval threshold must be finite and nonnegative")
    eligible = cases.dropna(subset=["approval_hours"])
    periods = {}
    for month, group in eligible.groupby(eligible.create_timestamp.dt.strftime("%Y-%m")):
        periods[month] = {"eligible": len(group), **distribution(group.approval_hours)}
    above = int((eligible.approval_hours > threshold).sum())
    return {
        "cases": len(cases),
        "unique_events": log.event_id.nunique(),
        "associations": len(log),
        "same_time_adjacent_pairs": int(log.duplicated(["case_id", "timestamp"]).sum()),
        "eligible": len(eligible),
        "excluded": len(cases) - len(eligible),
        "approval_hours": distribution(eligible.approval_hours),
        "approval_threshold_hours": threshold,
        "above_threshold": above,
        "above_percent": 100 * above / len(eligible) if len(eligible) else None,
        "observed_span_hours": distribution(cases.observed_hours),
        "by_creation_month_utc": periods,
        "activities": log.groupby("activity")
        .agg(associations=("event_id", "size"), events=("event_id", "nunique"), cases=("case_id", "nunique"))
        .to_dict("index"),
    }
