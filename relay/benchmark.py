"""Load a benchmark run, score answers, and compare model tiers."""

import json
import math
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from statistics import median

from .models import ARCHIVE, MODELS, PREVIOUS_OPENAI, tiers_for

UNITS = {
    "USD": ("currency", Decimal(1)),
    "USD thousand": ("currency", Decimal(1000)),
    "USD million": ("currency", Decimal(1000000)),
    "USD billion": ("currency", Decimal(1000000000)),
    "%": ("percent", Decimal(1)),
    "bp": ("percent", Decimal("0.01")),
    "pp": ("percentage-point", Decimal(1)),
    "count": ("count", Decimal(1)),
    "x": ("multiple", Decimal(1)),
}
STEPS = ("One step", "Multi-step", "Unclassified")


def reject_constant(token: str):
    raise ValueError(f"Invalid JSON constant: {token}")


def read_json(value: str | bytes):
    return json.loads(value, parse_constant=reject_constant)


def number(value) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError("Expected a finite number")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Expected a finite number") from exc
    if not result.is_finite() or abs(result.adjusted()) > 20 or len(result.as_tuple().digits) > 30:
        raise ValueError("Numeric value is outside the supported range")
    return result


@dataclass(frozen=True)
class Question:
    id: str
    report_id: str
    steps: str
    excerpt: str
    question: str
    value: str
    unit: str
    decimals: int | None

    def __post_init__(self):
        fields = (self.id, self.report_id, self.excerpt, self.question)
        if any(not isinstance(item, str) or not item.strip() for item in fields):
            raise ValueError("Question IDs, report IDs, excerpts and questions must be nonempty strings")
        if self.steps not in STEPS or self.unit not in UNITS:
            raise ValueError(f"Invalid step label or unit for {self.id}")
        if self.decimals is not None and (type(self.decimals) is not int or not 0 <= self.decimals <= 8):
            raise ValueError(f"Invalid decimal precision for {self.id}")
        expected = number(self.value)
        if self.unit == "count" and (self.decimals is not None or expected != expected.to_integral_value()):
            raise ValueError(f"Counts must have an integer answer and exact scoring for {self.id}")


@dataclass(frozen=True)
class Attempt:
    question_id: str
    tier: str
    model_id: str
    response: str
    elapsed_ms: float
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None
    error: str | None = None
    request_id: str | None = None
    stop_reason: str | None = None
    reused: bool = False
    cached_tokens: int | None = None
    cache_write_tokens: int | None = None

    def __post_init__(self):
        if self.tier not in (*MODELS, *PREVIOUS_OPENAI, *ARCHIVE) or not isinstance(self.response, str):
            raise ValueError("Invalid model tier or response")
        if not isinstance(self.model_id, str) or not self.model_id:
            raise ValueError("Missing model ID")
        for value in (self.elapsed_ms, self.cost_usd):
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                raise ValueError("Latency and cost must be finite, nonnegative numbers")
        if self.elapsed_ms is None:
            raise ValueError("Missing latency")
        for value in (self.input_tokens, self.output_tokens):
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError("Token counts must be nonnegative integers")

    @classmethod
    def from_record(cls, record: dict):
        data = dict(record)
        for old, current in (("cached_input_tokens", "cached_tokens"),
                             ("cache_write_input_tokens", "cache_write_tokens")):
            if old in data:
                data.setdefault(current, data.pop(old))
        return cls(**data)


@dataclass(frozen=True)
class Run:
    mode: str
    questions: list[Question]
    attempts: list[Attempt]
    settings: dict


def load_questions(rows: list) -> list[Question]:
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of questions")
    questions = [Question(**row) for row in rows]
    if len({item.id for item in questions}) != len(questions):
        raise ValueError("Question IDs must be unique")
    return questions


def load_run(value: str | bytes) -> Run:
    data = read_json(value)
    if not isinstance(data, dict) or data.get("schema_version") != 1 or data.get("mode") != "live":
        raise ValueError("Expected a version 1 Relay run")
    questions = load_questions(data["questions"])
    known_questions = {item.id for item in questions}
    attempts = [Attempt.from_record(row) for row in data["attempts"]]
    if any(attempt.question_id not in known_questions for attempt in attempts):
        raise ValueError("An attempt refers to an unknown question ID")
    return Run(data["mode"], questions, attempts, data["settings"])


def score(question: Question, attempt: Attempt) -> str:
    if attempt.error:
        return "API error"
    if attempt.stop_reason in ("max_tokens", "refusal"):
        return "Incomplete response"
    try:
        answer = json.loads(attempt.response, parse_float=Decimal, parse_int=Decimal, parse_constant=reject_constant)
        if not isinstance(answer, dict) or answer.keys() != {"value", "unit"}:
            return "Malformed answer"
        value = number(answer["value"])
    except (ValueError, RecursionError):
        return "Malformed answer"
    unit = answer["unit"]
    if not isinstance(unit, str) or unit not in UNITS or UNITS[unit][0] != UNITS[question.unit][0]:
        return "Wrong unit"
    return numeric_verdict(value, unit, question.value, question.unit,
                           precision_tolerance(question.decimals, question.unit))


SCORING_POLICY = "inclusive-absolute-tolerance-v2"


def precision_tolerance(decimals, unit):
    """Half of the last declared place, with inclusive endpoints; counts are exact."""
    if decimals is None or unit == "count":
        return Decimal(0)
    if type(decimals) is not int or not 0 <= decimals <= 8:
        raise ValueError("Decimal precision must be between 0 and 8")
    return Decimal(5).scaleb(-decimals - 1)


def typed_precision(value):
    """Preserve trailing zeros: 33.30 declares two decimal places."""
    decimals = max(0, -number(value).as_tuple().exponent)
    if decimals > 8:
        raise ValueError("Use at most eight decimal places or specify an explicit tolerance")
    return decimals


def numeric_verdict(value, unit, expected, expected_unit, tolerance):
    """Shared unit-aware scoring rule for published keys and human labels."""
    expected, tolerance = number(expected), number(tolerance)
    if expected_unit not in UNITS or tolerance < 0:
        raise ValueError("Choose a valid unit and a nonnegative tolerance")
    if expected_unit == "count" and (tolerance != 0 or expected != expected.to_integral_value()):
        raise ValueError("Counts require integer references and zero tolerance")
    if unit not in UNITS or UNITS[unit][0] != UNITS[expected_unit][0]:
        return "Wrong unit"
    with localcontext() as context:
        context.prec = 80
        actual = number(value) * UNITS[unit][1] / UNITS[expected_unit][1]
        return "Correct" if abs(actual - expected) <= tolerance else "Wrong value"



@dataclass(frozen=True)
class ModelSummary:
    tier: str
    total: int
    answered: int
    correct: int
    estimated_cost: float
    unknown_costs: int
    median_ms: float | None
    p95_ms: float | None

    @property
    def accuracy(self) -> float:
        return self.correct / self.total

    @property
    def cost_per_1000(self) -> float | None:
        if self.correct and not self.unknown_costs:
            return 1000 * self.estimated_cost / self.correct
        return None


def compare(run: Run, questions: list[Question]):
    """Use the latest result for scoring, with all attempts included in spend."""
    selected = {question.id for question in questions}
    histories = defaultdict(list)
    for attempt in run.attempts:
        if attempt.question_id in selected:
            histories[attempt.question_id, attempt.tier].append(attempt)

    outcomes = {}
    summaries = {}
    for tier in tiers_for(run.attempts):
        tier_attempts = []
        latencies = []
        correct = 0
        for question in questions:
            history = histories[question.id, tier]
            tier_attempts.extend(history)
            attempt = history[-1] if history else None
            result = score(question, attempt) if attempt else "Pending"
            outcomes[question.id, tier] = (attempt, result)
            if attempt and not attempt.error:
                latencies.append(attempt.elapsed_ms)
            correct += result == "Correct"

        latencies.sort()
        summaries[tier] = ModelSummary(
            tier, len(questions), len(latencies), correct,
            sum(attempt.cost_usd or 0 for attempt in tier_attempts),
            sum(attempt.cost_usd is None for attempt in tier_attempts),
            median(latencies) if latencies else None,
            latencies[math.ceil(0.95 * len(latencies)) - 1] if latencies else None,
        )
    return summaries, outcomes


def suggest(summaries: dict[str, ModelSummary], floor: float, max_loss: float) -> tuple[str, str]:
    *candidates, reference = summaries
    baseline = summaries[reference]
    if any(summary.answered < summary.total for summary in summaries.values()):
        return "Comparison incomplete", "Complete the paired benchmark before comparing the tiers."
    if not baseline.correct or baseline.accuracy < floor:
        return "Review the workflow", f"{reference} falls below the accuracy floor."
    if any(summary.unknown_costs for summary in summaries.values()):
        return "Cost evidence incomplete", "Some requests lack usage data."
    minimum = max(floor, baseline.accuracy - max_loss)
    for tier in candidates:
        candidate = summaries[tier]
        if candidate.accuracy + 1e-12 >= minimum and candidate.cost_per_1000 is not None:
            if baseline.cost_per_1000 is not None and candidate.cost_per_1000 < baseline.cost_per_1000:
                return f"Try {tier} in the next pilot", f"{tier} clears the sample thresholds at lower cost per correct answer."
    return f"Keep {reference} for now", "The cheaper tiers missed the sample quality or cost thresholds."
