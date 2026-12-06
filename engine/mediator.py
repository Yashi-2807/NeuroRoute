
"""NeuroRoute AI Mediator: analyses requests and creates execution plans."""

from dataclasses import dataclass, field


@dataclass
class MediatorPlan:
    task_type: str
    complexity: str
    complexity_score: int
    risk: str
    selected_provider: str
    selected_model: str
    required_tools: list[str] = field(default_factory=list)
    fallback_order: tuple[str, ...] = ()
    allow_cloud: bool = True
    reason: str = ""


def analyze_task(prompt: str) -> tuple[str, list[str]]:
    """Identify the broad task category and required capabilities."""
    text = (prompt or "").lower()

    if any(word in text for word in ("calculate", "average", "mean", "multiply", "divide")):
        task_type = "calculation"
        tools = ["calculator"]
    elif any(word in text for word in (
        "write code", "write a program", "debug", "program",
        "implement", "fix this code", "code review",
        "python code", "javascript code"
    )):
        task_type = "coding"
        tools = []
    elif any(word in text for word in ("image", "picture", "photo", "visual")):
        task_type = "visual"
        tools = ["vision"]
    elif any(word in text for word in ("summarize", "summarise", "document", "report")):
        task_type = "summarization"
        tools = []
    else:
        task_type = "general"
        tools = []

    return task_type, tools


def create_mediator_plan(prompt: str) -> MediatorPlan:
    """Analyse a request and choose an explainable initial execution strategy."""
    from config.settings import (
        GEMINI_ADVANCED_MODEL,
        GEMINI_FAST_MODEL,
        OLLAMA_MODEL,
    )
    from engine.router import choose_route

    task_type, tools = analyze_task(prompt)
    baseline = choose_route(prompt)

    text = (prompt or "").lower()
    risk_terms = (
        "medical", "diagnosis", "legal advice", "financial advice",
        "emergency", "safety-critical", "security vulnerability",
    )
    risk = "high" if any(term in text for term in risk_terms) else "normal"

    
    if risk == "high" or baseline.complexity == "high":
        provider, model = "gemini_advanced", GEMINI_ADVANCED_MODEL

    elif task_type == "calculation":
        provider, model = "ollama", OLLAMA_MODEL

    elif task_type in ("coding", "summarization"):
        provider, model = "gemini_fast", GEMINI_FAST_MODEL

    elif task_type == "visual":
        provider, model = "gemini_advanced", GEMINI_ADVANCED_MODEL

    else:
        provider, model = baseline.provider, baseline.model


    fallback_orders = {
        "ollama": ("ollama", "gemini_fast", "gemini_advanced"),
        "gemini_fast": ("gemini_fast", "gemini_advanced", "ollama"),
        "gemini_advanced": ("gemini_advanced", "gemini_fast", "ollama"),
    }

    reason = (
        f"Task identified as {task_type}. "
        f"Complexity estimated as {baseline.complexity} "
        f"({baseline.score}/100). "
        f"Risk level: {risk}. "
        f"Initial provider selected: {provider}."
    )

    return MediatorPlan(
        task_type=task_type,
        complexity=baseline.complexity,
        complexity_score=baseline.score,
        risk=risk,
        selected_provider=provider,
        selected_model=model,
        required_tools=tools,
        fallback_order=fallback_orders[provider],
        reason=reason,
    )
