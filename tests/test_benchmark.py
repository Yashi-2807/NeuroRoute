from datetime import date

from benchmark.pricing import estimate_cloud_cost_usd, estimate_result_cost
from benchmark.runner import aggregate_attempt_usage, is_transient_provider_error
from benchmark.scoring import rubric_coverage
from models.model_result import ModelResult


def test_rubric_coverage_counts_alternative_groups():
    rubric = [["retrieval"], ["augmented"], ["generation"]]
    assert rubric_coverage("Retrieval augmented generation", rubric) == 100.0
    assert rubric_coverage("Retrieval and generation", rubric) == 66.67


def test_empty_or_missing_rubric_is_handled():
    assert rubric_coverage("anything", []) is None
    assert rubric_coverage("", [["required phrase"]]) == 0.0


def test_flash_lite_paid_list_price_estimate():
    # Official Google Standard paid-tier list rates: $0.30 input / $2.50 output per 1M tokens.
    cost, basis = estimate_cloud_cost_usd("gemini-3.5-flash-lite", 1000, 1000)
    assert cost == 0.0028
    assert basis == "google_standard_paid_tier_list_price_estimate"


def test_gemini_38_price_changes_by_effective_date():
    old_cost, _ = estimate_cloud_cost_usd("gemini-3.8-flash", 1_000_000, 1_000_000, date(2026, 12, 3))
    new_cost, _ = estimate_cloud_cost_usd("gemini-3.8-flash", 1_000_000, 1_000_000, date(2027, 1, 1))
    assert old_cost == 4.5
    assert new_cost == 9.0


def test_local_cost_is_not_falsely_reported_as_zero():
    cost, basis = estimate_result_cost("ollama", "qwen3.5:4b", 100, 100)
    assert cost is None
    assert basis == "local_compute_cost_not_measured"


def test_unknown_model_price_remains_unknown():
    cost, basis = estimate_cloud_cost_usd("unlisted-model", 100, 100)
    assert cost is None
    assert basis == "model_price_not_configured"


def test_attempt_usage_sums_all_attempts_and_preserves_unknowns():
    attempts = [
        {"input_tokens": 10, "output_tokens": 20},
        {"input_tokens": 5, "output_tokens": 8},
        {"input_tokens": None, "output_tokens": None},
    ]
    assert aggregate_attempt_usage(attempts) == (15, 28)
    assert aggregate_attempt_usage([{"input_tokens": None, "output_tokens": None}]) == (None, None)


def test_transient_provider_error_detection():
    assert is_transient_provider_error(ModelResult(provider="gemini", model="m", success=False, error="ServerError: 503 UNAVAILABLE"))
    assert not is_transient_provider_error(ModelResult(provider="gemini", model="m", success=False, error="BadRequest: invalid argument"))
