"""Route, execute, verify, optionally escalate, and persist telemetry."""

from time import perf_counter
from typing import Callable

from config.settings import GEMINI_ADVANCED_MODEL, GEMINI_FAST_MODEL
from engine.router import RoutePlan, route_and_execute
from engine.verifier import VerificationResult, verify_response
from models.gemini_client import ask_gemini
from models.model_result import ModelResult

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


def _attach_verification(result: ModelResult, verification: VerificationResult) -> None:
    result.verification_status = verification.status
    result.verification_score = verification.score
    result.verification_reasons = list(verification.reasons)
    # Current checks are heuristic; they do not establish factual truth.
    result.factuality_verified = False


def _next_tier(result: ModelResult) -> tuple[str, str] | None:
    """Return one higher cloud tier based on the provider that actually ran."""
    if result.provider == "ollama":
        return "gemini", GEMINI_FAST_MODEL
    if result.provider == "gemini" and result.model == GEMINI_FAST_MODEL:
        return "gemini", GEMINI_ADVANCED_MODEL
    return None


def _persist_telemetry(prompt: str, plan: RoutePlan, result: ModelResult) -> None:
    """Save telemetry without turning a database outage into an AI outage."""
    try:
        from database.logger import save_request_telemetry
        result.request_id = save_request_telemetry(prompt, plan, result)
        result.telemetry_saved = True
        result.telemetry_error = None
    except Exception as exc:
        result.telemetry_saved = False
        result.telemetry_error = f"{type(exc).__name__}: {exc}"


def route_verify_and_execute(
    prompt: str,
    *,
    allow_cloud_escalation: bool = False,
    persist_telemetry: bool = True,
    progress_callback: Callable[[str, dict], None] | None = None,
) -> tuple[RoutePlan, ModelResult, VerificationResult]:
    """Execute, verify, optionally escalate once, and save privacy-conscious logs.

    Cloud escalation defaults to OFF because it may send a local prompt to a
    cloud provider. Database logging is best-effort: a DB outage does not discard
    an otherwise successful AI response.
    """
    request_started = perf_counter()

    _emit_progress(progress_callback, "execution_started")

    if progress_callback is None:
        plan, first_result = route_and_execute(prompt)
    else:
        plan, first_result = route_and_execute(
            prompt,
            progress_callback=progress_callback,
        )

    _emit_progress(
        progress_callback,
        "verification_started",
        provider=first_result.provider,
        model=first_result.model,
    )

    first_verification = verify_response(prompt, first_result)
    _attach_verification(first_result, first_verification)

    _emit_progress(
        progress_callback,
        "verification_finished",
        status=first_verification.status,
        score=first_verification.score,
    )

    attempts_before_escalation = list(first_result.execution_attempts)
    final_result = first_result
    final_verification = first_verification

    if first_verification.status != "PASS" and first_result.success:
        if not allow_cloud_escalation:
            first_result.escalation_error = (
                "Cloud escalation was not enabled. Review the response or retry with permission."
            )
        else:
            next_tier = _next_tier(first_result)
            if next_tier is None:
                first_result.escalation_error = "No higher configured model tier is available."
            else:
                _, escalation_model = next_tier
                first_result.escalation_attempted = True
                first_result.escalation_model = escalation_model
                _emit_progress(
                    progress_callback,
                    "escalation_started",
                    model=escalation_model,
                )                
                upgraded = ask_gemini(prompt, model=escalation_model)
                _emit_progress(
                    progress_callback,
                    "escalation_finished",
                    model=upgraded.model,
                    success=bool(upgraded.success and upgraded.text.strip()),
                    latency_ms=upgraded.latency_ms,
                )                
                error_type = upgraded.error.split(":", 1)[0][:120] if upgraded.error else None
                escalation_attempt = {
                    "attempt_number": len(attempts_before_escalation) + 1,
                    "provider": upgraded.provider,
                    "model": upgraded.model,
                    "success": bool(upgraded.success and upgraded.text.strip()),
                    "latency_ms": upgraded.latency_ms,
                    "input_tokens": upgraded.input_tokens,
                    "output_tokens": upgraded.output_tokens,
                    "estimated_cost_usd": upgraded.estimated_cost_usd,
                    "error_type": error_type,
                }

                if not upgraded.success or not upgraded.text.strip():
                    first_result.execution_attempts = attempts_before_escalation + [escalation_attempt]
                    first_result.escalation_error = upgraded.error or "Escalation returned an empty response."
                else:
                    _emit_progress(
                        progress_callback,
                        "escalated_verification_started",
                        model=upgraded.model,
                    )

                    upgraded_verification = verify_response(prompt, upgraded)

                    _emit_progress(
                        progress_callback,
                        "escalated_verification_finished",
                        status=upgraded_verification.status,
                        score=upgraded_verification.score,
                    )
                    upgraded.initial_route = plan.provider
                    upgraded.route_reason = plan.reason
                    upgraded.complexity = plan.complexity
                    upgraded.complexity_score = plan.score
                    upgraded.fallback_used = True
                    upgraded.escalation_attempted = True
                    upgraded.escalation_model = escalation_model
                    upgraded.quality_escalated = upgraded_verification.score > first_verification.score
                    upgraded.execution_attempts = attempts_before_escalation + [escalation_attempt]
                    _attach_verification(upgraded, upgraded_verification)

                    # A larger model is not automatically better; keep the higher score.
                    if upgraded_verification.score > first_verification.score:
                        final_result = upgraded
                        final_verification = upgraded_verification
                    else:
                        first_result.execution_attempts = upgraded.execution_attempts
                        first_result.escalation_error = (
                            "The higher-tier response did not improve the configured verification score; "
                            "the original response was retained."
                        )

    final_result.total_latency_ms = (perf_counter() - request_started) * 1000

    if persist_telemetry:
        _emit_progress(progress_callback, "telemetry_started")

        _persist_telemetry(prompt, plan, final_result)

        _emit_progress(
            progress_callback,
            "telemetry_finished",
            saved=final_result.telemetry_saved,
        )

    _emit_progress(
        progress_callback,
        "execution_finished",
        success=final_result.success,
        total_latency_ms=final_result.total_latency_ms,
    )

    return plan, final_result, final_verification


if __name__ == "__main__":
    sample_prompt = "What is Python and where is it commonly used?"
    selected, result, verification = route_verify_and_execute(sample_prompt)
    print(f"Selected route: {selected.provider} / {selected.model}")
    print(f"Executed provider: {result.provider} / {result.model}")
    print(f"Execution success: {result.success}")
    print(f"Verification: {verification.status} ({verification.score}/100)")
    print(f"Factuality verified: {result.factuality_verified}")
    print(f"Telemetry saved: {result.telemetry_saved}")
    if result.request_id:
        print(f"Request ID: {result.request_id}")
    if result.telemetry_error:
        print(f"Telemetry warning: {result.telemetry_error}")
    print(f"Answer:\n{result.text if result.success else result.error}")
    if result.escalation_error:
        print(f"Escalation note: {result.escalation_error}")
