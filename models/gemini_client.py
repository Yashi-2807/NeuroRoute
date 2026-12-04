"""Google Gemini adapter using the official google-genai Python SDK."""

from time import perf_counter

from google import genai
from google.genai import types

from config.settings import (
    GEMINI_API_KEY,
    GEMINI_ADVANCED_MODEL,
    GEMINI_FAST_MODEL,
    GEMINI_TIMEOUT_SECONDS,
)
from models.model_result import ModelResult


def ask_gemini(prompt: str, model: str = GEMINI_FAST_MODEL) -> ModelResult:
    """Generate one response and return the same result shape as the Ollama adapter."""
    if not GEMINI_API_KEY:
        return ModelResult(
            provider="gemini", model=model, success=False,
            error="GEMINI_API_KEY is missing. Check the local .env file.",
        )

    started = perf_counter()
    try:
        client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=GEMINI_TIMEOUT_SECONDS * 1000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        response = client.models.generate_content(model=model, contents=prompt)
        elapsed_ms = (perf_counter() - started) * 1000
        usage = getattr(response, "usage_metadata", None)
        answer = (getattr(response, "text", None) or "").strip()

        if not answer:
            return ModelResult(
                provider="gemini", model=model, latency_ms=elapsed_ms,
                success=False, error="Gemini returned no text. The response may have been blocked or empty.",
                input_tokens=getattr(usage, "prompt_token_count", None) if usage else None,
                output_tokens=getattr(usage, "candidates_token_count", None) if usage else None,
            )

        return ModelResult(
            provider="gemini",
            model=model,
            text=answer,
            latency_ms=elapsed_ms,
            input_tokens=getattr(usage, "prompt_token_count", None) if usage else None,
            output_tokens=getattr(usage, "candidates_token_count", None) if usage else None,
        )

    except Exception as exc:  # SDK raises provider-specific exceptions for API failures.
        return ModelResult(
            provider="gemini", model=model,
            latency_ms=(perf_counter() - started) * 1000,
            success=False, error=f"{type(exc).__name__}: {exc}",
        )


if __name__ == "__main__":
    result = ask_gemini("Reply exactly: NeuroRoute cloud AI is working!")
    print(result.text if result.success else f"Gemini failed: {result.error}")
