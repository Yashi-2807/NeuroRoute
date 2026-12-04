"""Privacy-conscious persistence of NeuroRoute request and model-run telemetry."""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from database.connection import get_connection


def hash_prompt(prompt: str) -> str:
    """Return a SHA-256 digest; raw prompt content is never stored."""
    return hashlib.sha256((prompt or "").encode("utf-8")).hexdigest()


def build_model_run_rows(result) -> list[tuple[Any, ...]]:
    """Convert recorded provider attempts into rows matching database/schema.sql."""
    attempts = list(getattr(result, "execution_attempts", []) or [])
    if not attempts:
        error_type = result.error.split(":", 1)[0][:120] if result.error else None
        attempts = [{
            "attempt_number": 1,
            "provider": result.provider,
            "model": result.model,
            "success": result.success,
            "latency_ms": result.latency_ms,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "estimated_cost_usd": result.estimated_cost_usd,
            "error_type": error_type,
        }]

    rows = []
    for index, attempt in enumerate(attempts, start=1):
        rows.append((
            attempt.get("provider") or "unknown",
            attempt.get("model") or "unknown",
            int(attempt.get("attempt_number") or index),
            bool(attempt.get("success", False)),
            attempt.get("latency_ms"),
            attempt.get("input_tokens"),
            attempt.get("output_tokens"),
            attempt.get("estimated_cost_usd"),
            (attempt.get("error_type") or None),
        ))
    return rows


def save_request_telemetry(prompt: str, plan, result) -> str:
    """Atomically save one request summary and all model attempts.

    The schema deliberately stores a prompt hash and length, not the raw prompt
    or generated answer. Returns the generated request UUID on success.
    """
    request_id = str(uuid.uuid4())
    run_rows = build_model_run_rows(result)
    total_latency = result.total_latency_ms
    if total_latency is None:
        total_latency = sum(float(row[4] or 0.0) for row in run_rows)

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO request_logs (
                request_id, prompt_hash, prompt_length, complexity,
                complexity_score, selected_provider, selected_model, route_reason,
                final_provider, final_model, success, fallback_used,
                total_latency_ms, verification_status, verification_score
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                request_id,
                hash_prompt(prompt),
                len(prompt or ""),
                plan.complexity,
                int(plan.score),
                plan.provider,
                plan.model,
                (plan.reason or "")[:500] or None,
                result.provider,
                result.model,
                bool(result.success),
                bool(result.fallback_used),
                total_latency,
                result.verification_status,
                result.verification_score,
            ),
        )
        cursor.executemany(
            """INSERT INTO model_runs (
                request_id, provider, model, attempt_number, success,
                latency_ms, input_tokens, output_tokens, estimated_cost_usd, error_type
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            [(
                request_id, provider, model, attempt_number, success,
                latency_ms, input_tokens, output_tokens, estimated_cost, error_type,
            ) for (provider, model, attempt_number, success, latency_ms,
                  input_tokens, output_tokens, estimated_cost, error_type) in run_rows],
        )
        connection.commit()
        cursor.close()
        return request_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
