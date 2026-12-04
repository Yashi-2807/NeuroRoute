# NeuroRoute benchmarking v1

## What is compared

- **Fixed baseline:** every prompt is sent to the configured advanced Gemini model.
- **Adaptive:** the current NeuroRoute router chooses local Ollama or a Gemini tier.
- Both paths use the same prompt and the same heuristic verifier. Cloud quality-escalation is disabled for the adaptive benchmark so this first comparison isolates the routing policy.

## Run

```bash
python -m benchmark.init_db
python -m benchmark.runner --limit 3 --repeats 1
```

The runner makes real model calls. `--limit 3` runs the three v1 cases once under each strategy. Repeats increase API usage and runtime.

## Metrics and limitations

- Latency is measured end-to-end around inference plus the common heuristic verifier. Ollama is warmed once before scored runs to avoid including initial model load time.
- Token counts come from provider usage metadata where available.
- Gemini cost is an estimate using Google's published paid Standard-tier list rates, not an invoice. Free-tier calls may be unbilled. Rates must be reviewed and updated when providers change them.
- Local Ollama energy/hardware cost is not measured and remains NULL; it is never represented as zero.
- Rubric coverage measures presence of required keyword groups. It is not semantic grading or proof of factual correctness. Human review remains necessary before making answer-quality claims.
- Benchmark records live in `benchmark_experiments` and `benchmark_results`, separate from production-style `request_logs` and `model_runs`.
- The benchmark dataset uses synthetic, non-confidential prompts. Do not add client secrets or personal data.

## Pricing source checked 2026-12-03

Google Gemini API Standard paid-tier list prices per 1 million text tokens:

- `gemini-3.5-flash-lite`: input USD 0.30; output USD 2.50.
- `gemini-3.8-flash`: input USD 0.75 and output USD 3.75 through 2026-12-31; USD 1.50 and USD 7.50 from 2027-01-01.

Official source: https://ai.google.dev/gemini-api/docs/pricing

## Interpretation

A single run is a pilot, not statistically strong evidence. For more dependable comparisons, use multiple repeats, report medians and failure rates, review answer pairs, and keep the dataset fixed across versions.
