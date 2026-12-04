"""Offline unit tests for routing and provider fallback."""

import engine.router as router
from config.settings import OLLAMA_FALLBACK_TIMEOUT_SECONDS
from models.model_result import ModelResult
from engine.router import choose_route, RoutePlan


def test_simple_request_routes_to_local_ollama():
    plan = choose_route("What is Python?")
    assert plan.complexity == "low"
    assert plan.provider == "ollama"


def test_explanation_request_routes_to_fast_cloud_model():
    plan = choose_route("Explain how RAG works and give a practical example.")
    assert plan.complexity == "medium"
    assert plan.provider == "gemini_fast"


def test_advanced_architecture_request_routes_to_advanced_model():
    prompt = (
        "Design a scalable AI architecture, compare the trade-offs, evaluate "
        "failure modes, and provide a step-by-step implementation strategy."
    )
    plan = choose_route(prompt)
    assert plan.complexity == "high"
    assert plan.provider == "gemini_advanced"


def test_advanced_route_falls_back_to_fast_then_ollama(monkeypatch):
    plan = RoutePlan("high", 60, "gemini_advanced", "advanced", "test route")
    monkeypatch.setattr(router, "choose_route", lambda prompt: plan)

    calls = []

    def fake_gemini(prompt, model):
        calls.append(model)
        return ModelResult(
            provider="gemini",
            model=model,
            success=False,
            error="Temporary provider failure",
        )

    ollama_kwargs = {}

    def fake_ollama(prompt, **kwargs):
        ollama_kwargs.update(kwargs)
        return ModelResult(
            provider="ollama",
            model="qwen",
            text="Recovered locally",
            success=True,
        )

    monkeypatch.setattr(router, "ask_gemini", fake_gemini)
    monkeypatch.setattr(router, "ask_ollama", fake_ollama)

    _, result = router.route_and_execute("test prompt")

    assert calls == [router.GEMINI_ADVANCED_MODEL, router.GEMINI_FAST_MODEL]
    assert ollama_kwargs["timeout"] == OLLAMA_FALLBACK_TIMEOUT_SECONDS
    assert result.success is True
    assert result.fallback_used is True
    assert len(result.execution_attempts) == 3


def test_all_failed_attempts_are_recorded(monkeypatch):
    plan = RoutePlan("high", 60, "gemini_advanced", "advanced", "test route")
    monkeypatch.setattr(router, "choose_route", lambda prompt: plan)

    def failed_gemini(prompt, model):
        return ModelResult(
            provider="gemini",
            model=model,
            success=False,
            error="Provider unavailable",
        )

    def failed_ollama(prompt, **kwargs):
        return ModelResult(
            provider="ollama",
            model="qwen",
            success=False,
            error="Local timeout",
        )

    monkeypatch.setattr(router, "ask_gemini", failed_gemini)
    monkeypatch.setattr(router, "ask_ollama", failed_ollama)

    _, result = router.route_and_execute("test prompt")

    assert result.success is False
    assert len(result.execution_attempts) == 3
    assert result.fallback_used is True


def test_initial_ollama_route_keeps_normal_timeout(monkeypatch):
    plan = RoutePlan("low", 5, "ollama", "qwen", "test route")
    monkeypatch.setattr(router, "choose_route", lambda prompt: plan)

    captured_kwargs = {}

    def successful_ollama(prompt, **kwargs):
        captured_kwargs.update(kwargs)
        return ModelResult(
            provider="ollama",
            model="qwen",
            text="Local response",
            success=True,
        )

    monkeypatch.setattr(router, "ask_ollama", successful_ollama)

    _, result = router.route_and_execute("test prompt")

    assert result.success is True
    assert "timeout" not in captured_kwargs