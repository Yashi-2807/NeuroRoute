"""Unit tests for privacy-conscious telemetry row preparation."""

from database.logger import build_model_run_rows, hash_prompt
from models.model_result import ModelResult


def test_hash_prompt_is_stable_and_sha256_sized():
    first = hash_prompt("company secret prompt")
    second = hash_prompt("company secret prompt")
    assert first == second
    assert len(first) == 64
    assert "company secret prompt" not in first


def test_model_run_rows_preserve_fallback_attempts():
    result = ModelResult(
        provider="gemini", model="gemini-fast", success=True,
        execution_attempts=[
            {"attempt_number": 1, "provider": "ollama", "model": "qwen", "success": False,
             "latency_ms": 10.0, "error_type": "TimeoutError"},
            {"attempt_number": 2, "provider": "gemini", "model": "gemini-fast", "success": True,
             "latency_ms": 20.0, "input_tokens": 7, "output_tokens": 9},
        ],
    )
    rows = build_model_run_rows(result)
    assert len(rows) == 2
    assert rows[0][0:5] == ("ollama", "qwen", 1, False, 10.0)
    assert rows[1][0:5] == ("gemini", "gemini-fast", 2, True, 20.0)


def test_model_run_rows_fall_back_to_final_result_when_no_attempt_history():
    result = ModelResult(provider="ollama", model="qwen", success=True, latency_ms=12.5)
    rows = build_model_run_rows(result)
    assert rows == [("ollama", "qwen", 1, True, 12.5, None, None, None, None)]
