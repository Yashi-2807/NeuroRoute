"""Ollama adapter: sends a prompt to the local model and normalizes its result."""

import json
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config.settings import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS
from models.model_result import ModelResult


def ask_ollama(
    prompt: str,
    model: str = OLLAMA_MODEL,
    timeout: int = OLLAMA_TIMEOUT_SECONDS,
) -> ModelResult:
    """Run a non-streaming chat request against the local Ollama service."""
    started = perf_counter()
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "think": False,
        "stream": False,
        "keep_alive": "10m",
    }
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))

        message = data.get("message") or {}
        answer = (message.get("content") or "").strip()
        elapsed_ms = (perf_counter() - started) * 1000
        if not answer:
            return ModelResult(
                provider="ollama", model=model, latency_ms=elapsed_ms,
                success=False, error="Ollama returned an empty response.",
            )

        return ModelResult(
            provider="ollama",
            model=model,
            text=answer,
            latency_ms=elapsed_ms,
            input_tokens=data.get("prompt_eval_count"),
            output_tokens=data.get("eval_count"),
        )

    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        return ModelResult(
            provider="ollama", model=model,
            latency_ms=(perf_counter() - started) * 1000,
            success=False, error=f"{type(exc).__name__}: {exc}",
        )


if __name__ == "__main__":
    result = ask_ollama("Reply exactly: NeuroRoute local AI is working!")
    print(result.text if result.success else f"Ollama failed: {result.error}")
