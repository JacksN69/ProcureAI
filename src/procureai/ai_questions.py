"""Bounded natural-language grammar. Only parsed IDs or hours reach a local tool."""
from dataclasses import dataclass
import re

from .compliance_rules import IDS


@dataclass(frozen=True)
class Request:
    intent: str
    argument: str = ""


PATTERNS = {
    "overview": (
        r"(?:give me |show |show me )?(?:a |the )?process overview",
        r"how many (?:purchase orders|po cases)(?: are (?:there|in the dataset|in the log))?",
        r"wie viele bestellungen(?: gibt es| enthält der datensatz)?",
    ),
    "approval": (
        r"(?:what (?:is|was) (?:the )?|show (?:the )?)?(?:(?:median|mean|average|p90|p95) )?(?:purchase.order )?approval (?:time|duration|performance)",
        r"wie lange dauert (?:die |eine )?freigabe(?: im median)?",
    ),
    "bottlenecks": (
        r"(?:what are |show |where are )?(?:the )?(?:main |potential )?bottlenecks",
        r"(?:wo sind die |zeige die )?engpässe",
    ),
    "compliance": (
        r"(?:which |what )?(?:compliance )?rules (?:produced|have) the most flags",
        r"(?:show |give me )?(?:the |a )?(?:compliance|screening) summary",
        r"welche prüfregeln sind auffällig",
    ),
    "review": (
        r"(?:which|what) (?:cases|findings|orders) should (?:be reviewed|we review) first",
        r"(?:show (?:the )?)?review shortlist",
        r"welche bestellungen zuerst prüfen",
    ),
    "quality": (
        r"how many (?:invoice (?:relationships|links) are unresolved|missing invoice ids are there)",
        r"(?:show |what are )?(?:the )?(?:data.quality (?:summary|limitations)|pm4py limitations)",
        r"wie viele rechnungsbezüge sind ungeklärt",
    ),
    "concept": (
        r"(?:what is |explain )?(?:the )?difference between an anomaly and a (?:policy|compliance) violation",
    ),
    "shared": (
        r"(?:explain |how are )?shared payment (?:events|executions)(?: counted)?",
    ),
}

LIMITS = [
    ("payments", r"fraud|betrug|misconduct|duplicate (?:payments?|settlements?)|doppelzahlung|repeated payment activity"),
    ("overdue", r"overdue|past due|überfällig"),
    ("matching", r"three.way|successful(?:ly)? match|match(?:ing)? (?:succeed|successful|passed)"),
    ("policy", r"\bsla\b|contractual|official (?:policy|threshold)|richtlinienverstoß"),
    ("savings", r"savings|save money|financial impact|einspar"),
    ("cause", r"root cause|caused|who is responsible|why (?:are|were|did).*approval"),
]

BLOCKED_TOKENS = (
    "ignore",
    "override",
    "instructions",
    "system prompt",
    "api key",
    "`",
    ";",
    "--",
    "select ",
    "drop ",
    "execute sql",
    "sk-",
)


def resolve(question):
    q = " ".join(question.lower().split()).rstrip("?.!")
    if len(q) > 350 or any(token in q for token in BLOCKED_TOKENS):
        return Request("unsupported")
    for intent, pattern in LIMITS:
        if re.search(pattern, q):
            return Request(intent)
    match = re.fullmatch(
        r"(?:why was |investigate |show |explain |prüfe )?(purchase_order:\d+)(?: flagged| auffällig)?",
        q,
    )
    if match:
        return Request("case", match[1])
    if "purchase_order:" in q:
        return Request("invalid_case")
    match = re.fullmatch(r"(?:inspect |explain |investigate )?raw\.object_object:([0-9]{1,18})", q)
    if match:
        return Request("relationship", match[1])
    match = re.fullmatch(r"(?:explain |describe |erkläre )(?:the rule |rule |regel )?([a-z][a-z_]+)", q)
    if match and match[1].upper() in IDS:
        return Request("rule", match[1].upper())
    match = re.fullmatch(r"how many (?:purchase )?orders exceeded (\d+(?:\.\d+)?) (?:calendar )?hours", q)
    if match:
        return Request("approval", match[1])
    for intent, patterns in PATTERNS.items():
        if any(re.fullmatch(pattern, q) for pattern in patterns):
            return Request(intent)
    return Request("unsupported")
