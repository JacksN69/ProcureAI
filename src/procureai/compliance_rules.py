"""Read the compliance rule registry and allow only supported evaluator configurations."""
import math
from pathlib import Path
import tomllib

DEFAULT = Path(__file__).with_name("compliance_rules.toml")
(
    DELAY,
    MILESTONE,
    RECEIPT_FIRST,
    PAY_FIRST,
    RECEIPT_AFTER,
    OUTLIER,
    REPEAT,
    INVOICE,
) = (
    "PO_APPROVAL_DELAY",
    "PO_MILESTONE_INTEGRITY",
    "GOODS_RECEIPT_BEFORE_APPROVAL",
    "PAYMENT_BEFORE_APPROVAL",
    "GOODS_RECEIPT_AFTER_PAYMENT",
    "APPROVAL_DURATION_OUTLIER",
    "REPEATED_PAYMENT_ACTIVITY",
    "INVOICE_RELATIONSHIP_COMPLETENESS",
)
IDS = {DELAY, MILESTONE, RECEIPT_FIRST, PAY_FIRST, RECEIPT_AFTER, OUTLIER, REPEAT, INVOICE}


def registry(path=DEFAULT):
    with DEFAULT.open("rb") as f:
        defaults = {r["id"]: r for r in tomllib.load(f)["rules"]}
    with Path(path).open("rb") as f:
        data = tomllib.load(f)
    if set(data) != {"rules"} or not isinstance(data["rules"], list):
        raise ValueError("Expected a TOML array of rules")
    result = {}
    for rule in data["rules"]:
        if not isinstance(rule, dict) or not isinstance(rule.get("id"), str):
            raise ValueError("Each rule needs a string ID")
        key = rule["id"]
        if key not in IDS or key in result or set(rule) != set(defaults[key]):
            raise ValueError(f"Unknown, duplicate or malformed rule: {key}")
        for field, value in rule.items():
            if field in ("threshold_hours", "quantile"):
                if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"Invalid {field}")
                if field == "quantile" and not 0 < value < 1:
                    raise ValueError("quantile must be between 0 and 1")
            elif field == "severity":
                if value not in ("low", "medium", "high"):
                    raise ValueError("Invalid severity")
            elif value != defaults[key][field]:
                raise ValueError(f"Registry field {key}.{field} must match its evaluator")
        result[key] = rule
    if result.keys() != IDS:
        raise ValueError("Missing required rule")
    return result
