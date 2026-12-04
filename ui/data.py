"""Read-only data access helpers for NeuroRoute dashboards.

Raw prompts and generated answers are not selected from telemetry tables.
"""

from __future__ import annotations

import pandas as pd

from database.connection import get_connection


def fetch_dataframe(sql: str, params: tuple | list | None = None) -> pd.DataFrame:
    """Run a parameterized, read-only dashboard query and return its rows."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(sql, tuple(params or ()))
        rows = cursor.fetchall()
        return pd.DataFrame(rows)
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def database_is_available() -> tuple[bool, str]:
    """Check database connectivity without exposing credentials."""
    try:
        frame = fetch_dataframe("SELECT 1 AS ok")
        return (not frame.empty and int(frame.iloc[0]["ok"]) == 1, "Connected")
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def load_request_history(limit: int = 100) -> pd.DataFrame:
    """Load recent request metadata, excluding raw prompt and answer content."""
    safe_limit = max(1, min(int(limit), 500))
    return fetch_dataframe(
        f"""SELECT request_id, complexity, complexity_score,
                   selected_provider, selected_model, final_provider, final_model,
                   success, fallback_used, total_latency_ms,
                   verification_status, verification_score, created_at
            FROM request_logs
            ORDER BY created_at DESC
            LIMIT {safe_limit}"""
    )


def load_request_summary() -> pd.DataFrame:
    return fetch_dataframe(
        """SELECT COUNT(*) AS total_requests,
                  COALESCE(SUM(success = 1), 0) AS successful_requests,
                  COALESCE(ROUND(100 * AVG(success = 1), 2), 0) AS success_rate,
                  ROUND(AVG(total_latency_ms), 2) AS avg_latency_ms
           FROM request_logs"""
    )


def load_provider_summary() -> pd.DataFrame:
    return fetch_dataframe(
        """SELECT COALESCE(final_provider, 'unknown') AS provider,
                  COUNT(*) AS requests,
                  SUM(success = 1) AS successful_requests,
                  ROUND(AVG(total_latency_ms), 2) AS avg_latency_ms
           FROM request_logs
           GROUP BY final_provider
           ORDER BY requests DESC"""
    )


def load_complexity_summary() -> pd.DataFrame:
    return fetch_dataframe(
        """SELECT complexity, COUNT(*) AS requests,
                  ROUND(AVG(total_latency_ms), 2) AS avg_latency_ms,
                  ROUND(100 * AVG(success = 1), 2) AS success_rate
           FROM request_logs
           GROUP BY complexity
           ORDER BY FIELD(complexity, 'low', 'medium', 'high')"""
    )


def load_benchmark_experiments() -> pd.DataFrame:
    return fetch_dataframe(
        """SELECT experiment_id, dataset_version, baseline_model, repeats,
                  pricing_version, started_at, completed_at
           FROM benchmark_experiments
           ORDER BY started_at DESC
           LIMIT 20"""
    )


def load_benchmark_results(experiment_id: str) -> pd.DataFrame:
    return fetch_dataframe(
        """SELECT result_id, case_id, expected_complexity, strategy,
                  selected_provider, selected_model, final_provider, final_model,
                  success, latency_ms, input_tokens, output_tokens,
                  estimated_cost_usd, cost_basis, verification_status,
                  verification_score, rubric_coverage, fallback_used,
                  attempt_count, error_type, created_at
           FROM benchmark_results
           WHERE experiment_id = %s
           ORDER BY case_id, strategy""",
        (experiment_id,),
    )
