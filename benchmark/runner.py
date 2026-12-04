"""Paired fixed-vs-adaptive benchmark with retries and per-attempt accounting.

Example: python -m benchmark.runner --limit 3 --repeats 1 --seed 42
This makes real model calls and may consume API quota. Rubric coverage is a
reference-keyword proxy, not factuality verification or a complete quality score.
"""
from __future__ import annotations

import argparse
import random
import time
from time import perf_counter

from benchmark.dataset import CASES, DATASET_VERSION
from benchmark.pricing import estimate_result_cost
from benchmark.scoring import rubric_coverage
from benchmark.storage import (
    complete_experiment, create_experiment, initialize_benchmark_tables,
    save_benchmark_result,
)
from config.settings import GEMINI_ADVANCED_MODEL
from engine.orchestrator import route_verify_and_execute
from engine.router import RoutePlan
from engine.verifier import verify_response
from models.gemini_client import ask_gemini
from models.model_result import ModelResult


def is_transient_provider_error(result: ModelResult) -> bool:
    """Identify temporary provider/transport errors that are safe to retry once."""
    message = (result.error or "").casefold()
    markers = ("429", "500", "502", "503", "504", "unavailable", "temporarily",
               "high demand", "timeout", "timed out", "rate limit", "resource exhausted")
    return any(marker in message for marker in markers)


def _attempt_record(result: ModelResult, attempt_number: int) -> dict:
    error_type = result.error.split(":", 1)[0][:120] if result.error else None
    return {
        "attempt_number": attempt_number,
        "provider": result.provider,
        "model": result.model,
        "success": bool(result.success and result.text.strip()),
        "latency_ms": result.latency_ms,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "estimated_cost_usd": result.estimated_cost_usd,
        "error_type": error_type,
    }


def aggregate_attempt_usage(attempts: list[dict]) -> tuple[int | None, int | None]:
    """Sum known token usage across all attempts; preserve None when wholly unknown."""
    inputs = [int(a["input_tokens"]) for a in attempts if a.get("input_tokens") is not None]
    outputs = [int(a["output_tokens"]) for a in attempts if a.get("output_tokens") is not None]
    return (sum(inputs) if inputs else None, sum(outputs) if outputs else None)


def _fixed_baseline(case: dict, retries: int = 1):
    """Fixed-model baseline; retry transient errors but never switch model tiers."""
    started = perf_counter()
    attempts: list[dict] = []
    result = None
    for attempt_no in range(1, retries + 2):
        result = ask_gemini(case["prompt"], model=GEMINI_ADVANCED_MODEL)
        attempts.append(_attempt_record(result, attempt_no))
        if result.success and result.text.strip():
            break
        if attempt_no > retries or not is_transient_provider_error(result):
            break
        time.sleep(min(2 ** (attempt_no - 1), 4))

    assert result is not None
    result.execution_attempts = attempts
    result.total_latency_ms = (perf_counter() - started) * 1000
    verification = verify_response(case["prompt"], result)
    plan = RoutePlan(
        complexity=case["complexity"], score=0, provider="gemini_fixed",
        model=GEMINI_ADVANCED_MODEL,
        reason="Fixed-model baseline: every request uses the same advanced Gemini model; transient retries do not change the model.",
    )
    return plan, result, verification, result.total_latency_ms


def _adaptive(case: dict):
    started = perf_counter()
    plan, result, verification = route_verify_and_execute(
        case["prompt"], allow_cloud_escalation=False, persist_telemetry=False
    )
    elapsed = (perf_counter() - started) * 1000
    return plan, result, verification, elapsed


def _all_attempts(result: ModelResult) -> list[dict]:
    attempts = list(getattr(result, "execution_attempts", []) or [])
    if attempts:
        return attempts
    return [_attempt_record(result, 1)]


def _aggregate_cost(attempts: list[dict]) -> tuple[float | None, str]:
    known_costs: list[float] = []
    bases: set[str] = set()
    has_local = False
    has_unpriced_cloud = False
    for attempt in attempts:
        provider = attempt.get("provider") or ""
        model = attempt.get("model") or ""
        if provider == "ollama":
            has_local = True
            bases.add("local_compute_cost_not_measured")
            continue
        cost, basis = estimate_result_cost(
            provider, model, attempt.get("input_tokens"), attempt.get("output_tokens")
        )
        if cost is not None:
            known_costs.append(float(cost))
        elif provider == "gemini":
            has_unpriced_cloud = True
            bases.add(basis)
    if not known_costs:
        if has_local and not has_unpriced_cloud:
            return None, "local_compute_cost_not_measured"
        return None, ";".join(sorted(bases)) or "cost_unavailable"
    basis = "gemini_paid_list_price_estimate_all_known_cloud_attempts"
    if has_local:
        basis += ";local_compute_not_measured"
    if has_unpriced_cloud:
        basis += ";some_cloud_attempt_usage_unavailable"
    return round(sum(known_costs), 10), basis[:255]


def _make_row(case: dict, strategy: str, plan, result: ModelResult,
              verification, elapsed_ms: float) -> dict:
    attempts = _all_attempts(result)
    input_tokens, output_tokens = aggregate_attempt_usage(attempts)
    cost, cost_basis = _aggregate_cost(attempts)
    error_type = result.error.split(":", 1)[0][:120] if result.error else None
    return {
        "case_id": case["case_id"],
        "expected_complexity": case["complexity"],
        "strategy": strategy,
        "selected_provider": plan.provider,
        "selected_model": plan.model,
        "final_provider": result.provider,
        "final_model": result.model,
        "success": bool(result.success and result.text.strip()),
        "latency_ms": round(elapsed_ms, 3),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
        "cost_basis": cost_basis,
        "verification_status": verification.status,
        "verification_score": verification.score,
        "rubric_coverage": rubric_coverage(result.text, case["rubric_groups"]),
        "fallback_used": bool(result.fallback_used or len(attempts) > 1),
        "attempt_count": len(attempts),
        "attempt_details": attempts,
        "error_type": error_type,
    }


def _print_summary(rows: list[dict]) -> None:
    print("\nSUMMARY (descriptive only; small samples are not statistically conclusive)")
    for strategy in ("fixed", "adaptive"):
        group = [r for r in rows if r["strategy"] == strategy]
        successful = [r for r in group if r["success"]]
        success_rate = (100 * len(successful) / len(group)) if group else 0.0
        latencies = sorted(r["latency_ms"] for r in successful)
        median_latency = latencies[len(latencies) // 2] if latencies else None
        known_costs = [r["estimated_cost_usd"] for r in group if r["estimated_cost_usd"] is not None]
        cost_text = f"${sum(known_costs):.8f} known cloud estimate" if known_costs else "not available"
        latency_text = f"{median_latency:.1f} ms median successful latency" if median_latency is not None else "no successful latency"
        print(f"  {strategy:8} success={success_rate:.1f}% ({len(successful)}/{len(group)}); {latency_text}; {cost_text}")
    paired = {}
    for row in rows:
        paired.setdefault(row["case_id"], {})[row["strategy"]] = row
    both = [v for v in paired.values() if v.get("fixed", {}).get("success") and v.get("adaptive", {}).get("success")]
    print(f"  paired successful cases: {len(both)}/{len(paired)} (compare rubric/quality only on these pairs)")


def run_benchmark(limit: int = 3, repeats: int = 1, seed: int = 42, retries: int = 1) -> str:
    if limit < 1 or repeats < 1 or retries < 0:
        raise ValueError("limit/repeats must be >= 1 and retries must be >= 0")
    selected_cases = CASES[:min(limit, len(CASES))]
    initialize_benchmark_tables()
    experiment_id = create_experiment(DATASET_VERSION, GEMINI_ADVANCED_MODEL, repeats, random_seed=seed)
    print(f"Experiment: {experiment_id}")
    print(f"Dataset: {DATASET_VERSION}; cases: {len(selected_cases)}; repeats: {repeats}; seed: {seed}")
    print(f"Strategies: fixed {GEMINI_ADVANCED_MODEL} baseline (max {retries + 1} attempts) vs NeuroRoute adaptive")
    print("Warming local Ollama model once; warm-up is excluded from scored results...")
    try:
        from models.ollama_client import ask_ollama
        ask_ollama("Reply with the single word ready.")
    except Exception as exc:
        print(f"Local warm-up warning: {type(exc).__name__}: {exc}")

    rng = random.Random(seed)
    rows: list[dict] = []
    try:
        for repeat in range(1, repeats + 1):
            for case in selected_cases:
                print(f"\n[{repeat}/{repeats}] {case['case_id']} ({case['complexity']})")
                strategies = [("fixed", lambda c=case: _fixed_baseline(c, retries)),
                              ("adaptive", lambda c=case: _adaptive(c))]
                rng.shuffle(strategies)
                print("  paired order: " + " -> ".join(name for name, _ in strategies))
                for strategy, executor in strategies:
                    try:
                        plan, result, verification, elapsed = executor()
                        row = _make_row(case, strategy, plan, result, verification, elapsed)
                        save_benchmark_result(experiment_id, row)
                        rows.append(row)
                        cost_text = (f"${row['estimated_cost_usd']:.8f}*"
                                     if row["estimated_cost_usd"] is not None else "not fully priced")
                        print(f"  {strategy:8} success={row['success']} model={row['final_model']} "
                              f"latency={row['latency_ms']:.1f}ms tokens={row['input_tokens']}/{row['output_tokens']} "
                              f"cost={cost_text} attempts={row['attempt_count']} "
                              f"rubric={row['rubric_coverage']}% verification={row['verification_status']}")
                        if not row["success"]:
                            print(f"    Error: {result.error}")
                    except Exception as exc:
                        print(f"  {strategy:8} ERROR {type(exc).__name__}: {exc}")
        complete_experiment(experiment_id)
    except Exception:
        complete_experiment(experiment_id)
        raise

    print("\nBenchmark saved in benchmark_results.")
    _print_summary(rows)
    print("\nInterpretation notes:")
    print("* Transient fixed-baseline retries remain on the same model; no model-tier fallback is used.")
    print("* Adaptive usage/cost sums all recorded attempts, including failed/fallback attempts when usage is available.")
    print("* Gemini cost is a paid Standard-tier list-price estimate, not an invoice; free-tier use may be unbilled.")
    print("* Ollama hardware/electricity cost is not measured and is not treated as $0.")
    print("* Rubric coverage is keyword-based only; it is not factuality verification.")
    print("* Review paired answers; only cases where both strategies succeeded are quality-comparable.")
    return experiment_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paired fixed-vs-adaptive NeuroRoute benchmark")
    parser.add_argument("--limit", type=int, default=3, help=f"Number of leading cases to run (max {len(CASES)})")
    parser.add_argument("--repeats", type=int, default=1, help="Repeated paired trials per case")
    parser.add_argument("--seed", type=int, default=42, help="Seed for reproducible strategy ordering")
    parser.add_argument("--retries", type=int, default=1, help="Transient fixed-baseline retries (0 disables retries)")
    args = parser.parse_args()
    run_benchmark(args.limit, args.repeats, args.seed, args.retries)
