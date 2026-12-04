"""Versioned paid-tier list-price estimates for supported Gemini text models.

These are estimates, not provider invoices. Free-tier calls may be unbilled.
Local Ollama electricity/hardware costs are not estimated and remain NULL.
Pricing source checked 2026-12-03: https://ai.google.dev/gemini-api/docs/pricing
"""
from datetime import date

PRICING_VERSION = "google-standard-list-rates-2026-12-03"


def estimate_cloud_cost_usd(model: str, input_tokens: int | None,
                            output_tokens: int | None,
                            on_date: date | None = None) -> tuple[float | None, str]:
    """Return (USD estimate, basis); None means a defensible estimate is unavailable."""
    if input_tokens is None or output_tokens is None:
        return None, "token_usage_unavailable"

    model_key = (model or "").strip().lower()
    if model_key == "gemini-3.5-flash-lite":
        input_rate, output_rate = 0.30, 2.50
    elif model_key == "gemini-3.8-flash":
        today = on_date or date.today()
        if today < date(2027, 1, 1):
            input_rate, output_rate = 0.75, 3.75
        else:
            input_rate, output_rate = 1.50, 7.50
    else:
        return None, "model_price_not_configured"

    amount = (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000
    return round(amount, 10), "google_standard_paid_tier_list_price_estimate"


def estimate_result_cost(provider: str, model: str, input_tokens: int | None,
                         output_tokens: int | None) -> tuple[float | None, str]:
    if provider == "ollama":
        return None, "local_compute_cost_not_measured"
    if provider == "gemini":
        return estimate_cloud_cost_usd(model, input_tokens, output_tokens)
    return None, "provider_cost_not_configured"
