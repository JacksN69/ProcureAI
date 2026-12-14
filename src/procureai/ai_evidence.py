"""Typed, reproducible local evidence. Only the formatter emits factual values."""
from dataclasses import asdict, dataclass, field
import json

KINDS = {"OBSERVATION", "ANALYTICAL FLAG", "HYPOTHESIS", "RECOMMENDATION", "LIMITATION"}


@dataclass(frozen=True)
class Fact:
    kind: str
    name: str
    values: dict
    basis: str

    def __post_init__(self):
        if self.kind not in KINDS or not self.name or not self.basis or not self.values:
            raise ValueError("Incomplete evidence")
        json.dumps(self.values, allow_nan=False)


@dataclass
class Evidence:
    tool: str
    reference: str
    facts: list[Fact] = field(default_factory=list)
    limitation: str = ""
    review: str = ""

    def add(self, name, basis, kind="OBSERVATION", **values):
        self.facts.append(Fact(kind, name, values, basis))

    def structured(self):
        return asdict(self)

    def render(self):
        def format_value(value):
            if value is None:
                return "unavailable"
            if isinstance(value, float):
                return f"{value:,.2f}"
            if isinstance(value, list):
                return ", ".join(str(x) for x in value) or "none"
            return str(value)

        lines = ["Scope: simulated SAP procure-to-pay log."]
        for fact in self.facts:
            data = " | ".join(f"{k.replace('_', ' ')} {format_value(v)}" for k, v in fact.values.items())
            lines.append(f"{fact.kind} — {fact.name}: {data}. [{fact.basis}]")
        if self.limitation:
            lines.append("LIMITATION — " + self.limitation)
        if self.review:
            lines.append("RECOMMENDATION — " + self.review)
        lines.append("Evidence: " + self.reference)
        return "\n".join(lines)
