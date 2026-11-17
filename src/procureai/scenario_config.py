"""Public assumptions for the independent Phase 5 counterfactuals."""
from dataclasses import dataclass
import math

SCENARIOS = ("expedite_approval", "accelerate_payments")


@dataclass(frozen=True)
class ScenarioConfig:
    approval_hours: float = 48
    payment_hours: float = 24

    def __post_init__(self):
        for value in (self.approval_hours, self.payment_hours):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Scenario caps must be positive finite hours.")
