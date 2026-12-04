from engine.router import RoutePlan
from engine.verifier import VerificationResult
from models.model_result import ModelResult
import engine.orchestrator as orchestrator


def test_cloud_escalation_is_opt_in(monkeypatch):
    plan = RoutePlan("low", 0, "ollama", "qwen3.5:4b", "simple request")
    weak = ModelResult(
        provider="ollama", model="qwen3.5:4b",
        text="Bananas grow in warm tropical climates and are harvested throughout the year.",
        success=True,
    )
    monkeypatch.setattr(orchestrator, "route_and_execute", lambda prompt: (plan, weak))

    def should_not_call(*args, **kwargs):
        raise AssertionError("Cloud escalation must stay disabled by default")

    monkeypatch.setattr(orchestrator, "ask_gemini", should_not_call)
    _, result, verification = orchestrator.route_verify_and_execute("What is Python?", persist_telemetry=False)
    assert result.provider == "ollama"
    assert result.escalation_attempted is False
    assert verification.status != "PASS"


def test_low_quality_local_response_can_escalate(monkeypatch):
    plan = RoutePlan("low", 0, "ollama", "qwen3.5:4b", "simple request")
    weak = ModelResult(
        provider="ollama", model="qwen3.5:4b",
        text="Bananas grow in warm tropical climates and are harvested throughout the year.",
        success=True,
    )
    stronger = ModelResult(
        provider="gemini", model="gemini-fast",
        text=("Python is a programming language used for automation, web development, "
              "data analysis and artificial intelligence. It is known for readable syntax."),
        success=True,
    )
    monkeypatch.setattr(orchestrator, "route_and_execute", lambda prompt: (plan, weak))
    monkeypatch.setattr(orchestrator, "ask_gemini", lambda prompt, model: stronger)

    _, result, verification = orchestrator.route_verify_and_execute(
        "What is Python?", allow_cloud_escalation=True, persist_telemetry=False
    )
    assert result.provider == "gemini"
    assert result.quality_escalated is True
    assert verification.status == "PASS"


def test_already_advanced_model_does_not_escalate(monkeypatch):
    plan = RoutePlan("high", 60, "gemini_advanced", "gemini-advanced", "complex request")
    advanced = ModelResult(
        provider="gemini", model="gemini-advanced",
        text="The answer is unclear and requires source evidence.", success=True,
    )
    monkeypatch.setattr(orchestrator, "route_and_execute", lambda prompt: (plan, advanced))

    _, result, _ = orchestrator.route_verify_and_execute(
        "Compare the two proposed architectures and evaluate their failure modes.",
        allow_cloud_escalation=True, persist_telemetry=False,
    )
    assert result.escalation_attempted is False


def test_persistence_can_be_disabled_for_unit_tests(monkeypatch):
    """A test execution must not touch the real telemetry database."""
    plan = RoutePlan("low", 0, "ollama", "qwen3.5:4b", "simple request")
    result = ModelResult(
        provider="ollama", model="qwen3.5:4b",
        text="Python is a programming language used for automation and data analysis.",
        success=True,
    )
    monkeypatch.setattr(orchestrator, "route_and_execute", lambda prompt: (plan, result))

    def database_write_must_not_happen(*args, **kwargs):
        raise AssertionError("Telemetry persistence should be disabled in this test")

    monkeypatch.setattr(orchestrator, "_persist_telemetry", database_write_must_not_happen)
    orchestrator.route_verify_and_execute(
        "What is Python?", persist_telemetry=False
    )

