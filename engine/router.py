"""Explainable baseline router for local and cloud model providers.

This version uses transparent rules, not a trained complexity model. Benchmark
results will guide later improvements to the estimator.
"""

from dataclasses import dataclass
from typing import Callable

from config.settings import (
    GEMINI_ADVANCED_MODEL,
    GEMINI_FAST_MODEL,
    OLLAMA_MODEL,
    OLLAMA_FALLBACK_TIMEOUT_SECONDS,
)
from benchmark.pricing import estimate_result_cost
from models.gemini_client import ask_gemini
from models.model_result import ModelResult
from models.ollama_client import ask_ollama


@dataclass(frozen=True)
class RoutePlan:
    complexity: str
    score: int
    provider: str
    model: str
    reason: str


_COMPLEX_INDICATORS = (
    "compare", "design", "architecture", "debug", "implement", "optimize",
    "optimise", "evaluate", "analyze", "analyse", "step-by-step", "multi-step",
    "trade-off", "root cause", "code review", "security assessment", "derive",
    "strategy", "failure modes", "scalable",
)
_MEDIUM_INDICATORS = (
    "explain", "summarize", "summarise", "give an example", "practical example",
    "how does", "how do", "why does", "why do",
)

# Context cues for broad, multi-control enterprise system-design requests.
# These are transparent heuristic signals, not a trained classifier.
_ENTERPRISE_INDICATORS = (
    "enterprise", "platform", "failure recovery", "privacy controls",
    "performance benchmarking", "model orchestration", "high availability",
    "governance", "multi-tenant", "deployment architecture",
)

def _emit_progress(
    callback: Callable[[str, dict], None] | None,
    event: str,
    **details,
) -> None:
    """Send progress updates without interrupting inference."""
    if callback is None:
        return

    try:
        callback(event, details)
    except Exception:
        pass

def choose_route(prompt: str) -> RoutePlan:
    """Estimate request complexity and select a model tier using explainable rules."""
    clean = (prompt or "").strip()
    if not clean:
        return RoutePlan(
            "low", 0, "ollama", OLLAMA_MODEL,
            "Empty/short input baseline; validation should reject empty prompts before execution.",
        )

    lower = clean.lower()
    words = lower.split()
    score = 0
    reasons: list[str] = []

    if len(words) >= 80:
        score += 15
        reasons.append("long prompt")
    if len(words) >= 180:
        score += 15
        reasons.append("very long prompt")

    complex_hits = [term for term in _COMPLEX_INDICATORS if term in lower]
    if complex_hits:
        score += min(45, len(complex_hits) * 15)
        reasons.append("advanced task indicators: " + ", ".join(complex_hits[:3]))

    medium_hits = [term for term in _MEDIUM_INDICATORS if term in lower]
    if medium_hits:
        score += min(25, len(medium_hits) * 10)
        reasons.append("explanation/retrieval-style request")

    enterprise_hits = [term for term in _ENTERPRISE_INDICATORS if term in lower]
    if enterprise_hits:
        score += min(35, len(enterprise_hits) * 7)
        reasons.append("enterprise/system-design indicators: " + ", ".join(enterprise_hits[:4]))

    if lower.count("?") >= 2:
        score += 10
        reasons.append("multiple questions")

    score = min(score, 100)
    reason = "; ".join(reasons)
    if score >= 45:
        return RoutePlan("high", score, "gemini_advanced", GEMINI_ADVANCED_MODEL,
                         reason or "High complexity score; use the advanced cloud model.")
    if score >= 20:
        return RoutePlan("medium", score, "gemini_fast", GEMINI_FAST_MODEL,
                         reason or "Medium complexity score; use the efficient cloud model.")
    return RoutePlan("low", score, "ollama", OLLAMA_MODEL,
                     reason or "Short/simple request; try local inference first.")


def _attempt_record(result: ModelResult, attempt_number: int, route_key: str) -> dict:
    """Create a privacy-conscious execution record; never include prompt/answer."""
    error_type = None
    if result.error:
        error_type = result.error.split(":", 1)[0][:120]
    return {
        "attempt_number": attempt_number,
        "route_key": route_key,
        "provider": result.provider,
        "model": result.model,
        "success": bool(result.success and result.text.strip()),
        "latency_ms": result.latency_ms,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "estimated_cost_usd": result.estimated_cost_usd,
        "error_type": error_type,
    }


def route_and_execute(
    prompt: str,
    *,
    route_plan: RoutePlan | None = None,
    fallback_order: tuple[str, ...] | None = None,
    progress_callback: Callable[[str, dict], None] | None = None,
) -> tuple[RoutePlan, ModelResult]:
    """Execute the selected route and record every provider/fallback attempt."""
    
    _emit_progress(progress_callback, "routing_started")

    plan = route_plan or choose_route(prompt)

    _emit_progress(
        progress_callback,
        "route_selected",
        complexity=plan.complexity,
        score=plan.score,
        provider=plan.provider,
        model=plan.model,
    )
    providers = {
        "ollama": lambda: ask_ollama(prompt, model=OLLAMA_MODEL),
        "gemini_fast": lambda: ask_gemini(prompt, model=GEMINI_FAST_MODEL),
        "gemini_advanced": lambda: ask_gemini(prompt, model=GEMINI_ADVANCED_MODEL),
    }
    fallback_orders = {
        "ollama": ("ollama", "gemini_fast", "gemini_advanced"),
        "gemini_fast": ("gemini_fast", "gemini_advanced", "ollama"),
        "gemini_advanced": ("gemini_advanced", "gemini_fast", "ollama"),
    }

    errors: list[str] = []
    attempts: list[dict] = []

    selected_fallback_order = fallback_order or fallback_orders[plan.provider]
    for index, provider_key in enumerate(selected_fallback_order):
        if index > 0:
            _emit_progress(
                progress_callback,
                "fallback_started",
                provider=provider_key,
            )

        _emit_progress(
            progress_callback,
            "provider_attempt_started",
            provider=provider_key,
            attempt=index + 1,
        )

        if provider_key == "ollama" and index > 0:
            result = ask_ollama(
                prompt,
                model=OLLAMA_MODEL,
                timeout=OLLAMA_FALLBACK_TIMEOUT_SECONDS,
            )
        else:
            result = providers[provider_key]()

        result.estimated_cost_usd, cost_status = estimate_result_cost(
            provider=result.provider,
            model=result.model,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
        )

        attempt_record = _attempt_record(result, index + 1, provider_key)
        attempt_record["cost_estimation_status"] = cost_status
        attempts.append(attempt_record)

        _emit_progress(
            progress_callback,
            "provider_attempt_finished",
            provider=provider_key,
            model=result.model,
            success=bool(result.success and result.text.strip()),
            latency_ms=result.latency_ms,
        )
        
        result.execution_attempts = list(attempts)
        result.initial_route = plan.provider
        result.route_reason = plan.reason
        result.complexity = plan.complexity
        result.complexity_score = plan.score
        result.fallback_used = index > 0

        if result.success and result.text.strip():
            return plan, result
        errors.append(f"{provider_key}: {result.error or 'empty response'}")

    failed = ModelResult(
        provider="none", model="none", success=False,
        initial_route=plan.provider, route_reason=plan.reason,
        complexity=plan.complexity, complexity_score=plan.score,
        fallback_used=True, error=" | ".join(errors),
        execution_attempts=attempts,
    )
    return plan, failed


if __name__ == "__main__":
    sample = "What is Python?"
    selected = choose_route(sample)
    print(f"Complexity: {selected.complexity} ({selected.score}/100)")
    print(f"Selected: {selected.provider} / {selected.model}")
    print(f"Reason: {selected.reason}")
