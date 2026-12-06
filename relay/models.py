"""Model order and standard token rates in USD per million, checked 2026-12-05."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Model:
    id: str
    input_rate: float
    cached_rate: float
    output_rate: float

MODELS = {
    "Luna": Model("gpt-6-luna", 0.10, 0.01, 0.50),
    "Sol": Model("gpt-6.2-sol", 2.00, 0.10, 10.00),
    "Astra": Model("gpt-6.2-astra", 8.00, 0.40, 40.00),
}
REFERENCE = tuple(MODELS)[-1]
PREVIOUS_OPENAI = {
    "Luna": Model("gpt-5.6-luna", 0.20, 0.02, 1.20),
    "Terra": Model("gpt-5.6-terra", 2.00, 0.20, 12.00),
    "Sol": Model("gpt-5.6-sol", 5.00, 0.50, 30.00),
}
# Keep support for opening earlier exported comparisons.
ARCHIVE = ("Haiku", "Sonnet", "Opus")


def tiers_for(attempts):
    names = {a["tier"] if isinstance(a, dict) else a.tier for a in attempts}
    model_ids = {a["model_id"] if isinstance(a, dict) else a.model_id for a in attempts}
    openai_lineups = (tuple(MODELS), tuple(PREVIOUS_OPENAI))
    if "Terra" in names or any(isinstance(model, str) and model.startswith("gpt-5.6-") for model in model_ids):
        openai_lineups = openai_lineups[::-1]
    for trio in (*openai_lineups, ARCHIVE):
        if names and names.issubset(trio):
            return trio
    raise ValueError("Expected one supported model lineup per run")
