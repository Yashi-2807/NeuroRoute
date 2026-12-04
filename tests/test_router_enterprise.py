"""Regression tests for broad enterprise/system-design routing."""

from engine.router import choose_route


def test_enterprise_orchestration_design_routes_to_advanced_tier():
    prompt = (
        "Design an enterprise AI orchestration platform. "
        "Compare local and cloud inference, explain dynamic routing, failure recovery, "
        "privacy controls and performance benchmarking."
    )
    plan = choose_route(prompt)
    assert plan.complexity == "high"
    assert plan.provider == "gemini_advanced"
    assert plan.score >= 45
    assert "enterprise/system-design indicators" in plan.reason


def test_single_enterprise_word_does_not_force_advanced_tier():
    plan = choose_route("What does enterprise mean?")
    assert plan.complexity != "high"


def test_existing_simple_request_still_routes_locally():
    plan = choose_route("What is Python?")
    assert plan.provider == "ollama"
    assert plan.complexity == "low"
