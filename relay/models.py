"""Model order and standard token rates in USD per million, checked 2026-12-05."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Model:
    id: str
    input_rate: float
    cached_rate: float
    output_rate: float

MODELS = {
    "Luna": Model("gpt-5.6-luna", 0.20, 0.02, 1.20),
    "Terra": Model("gpt-5.6-terra", 2.00, 0.20, 12.00),
    "Sol": Model("gpt-5.6-sol", 5.00, 0.50, 30.00),
}
DEMO = ("Budget", "Standard", "Premium")
# Keep support for opening earlier exported comparisons.
ARCHIVE = ("Haiku", "Sonnet", "Opus")


def tiers_for(attempts):
    names = {a["tier"] if isinstance(a, dict) else a.tier for a in attempts}
    for trio in (tuple(MODELS), DEMO, ARCHIVE):
        if names and names.issubset(trio):
            return trio
    raise ValueError("Expected one supported model lineup per run")
