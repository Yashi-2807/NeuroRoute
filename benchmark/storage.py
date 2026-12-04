"""Persistence for isolated benchmark experiments and per-attempt detail."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from database.connection import get_connection


def initialize_benchmark_tables() -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    statements = [part.strip() for part in schema_path.read_text(encoding="utf-8").split(";") if part.strip()]
    connection = get_connection()
    try:
        cursor = connection.cursor()
        for statement in statements:
            cursor.execute(statement)
        # Safe additive migrations for databases created by benchmark v1.0.
        cursor.execute("SHOW COLUMNS FROM benchmark_experiments LIKE 'random_seed'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE benchmark_experiments ADD COLUMN random_seed INT NULL")
        cursor.execute("SHOW COLUMNS FROM benchmark_results LIKE 'attempt_details_json'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE benchmark_results ADD COLUMN attempt_details_json JSON NULL")
        cursor.execute("SHOW COLUMNS FROM benchmark_results LIKE 'cost_basis'")
        row = cursor.fetchone()
        if row and len(row) > 1 and "varchar(255)" not in str(row[1]).lower():
            cursor.execute("ALTER TABLE benchmark_results MODIFY COLUMN cost_basis VARCHAR(255) NOT NULL")
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_experiment(dataset_version: str, baseline_model: str, repeats: int,
                      random_seed: int = 42) -> str:
    experiment_id = str(uuid.uuid4())
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO benchmark_experiments
               (experiment_id, dataset_version, baseline_model, repeats, pricing_version, random_seed)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (experiment_id, dataset_version, baseline_model, repeats,
             "google-standard-list-rates-2026-12-03", random_seed),
        )
        connection.commit()
        cursor.close()
        return experiment_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def save_benchmark_result(experiment_id: str, row: dict) -> None:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO benchmark_results (
                experiment_id, case_id, expected_complexity, strategy,
                selected_provider, selected_model, final_provider, final_model,
                success, latency_ms, input_tokens, output_tokens,
                estimated_cost_usd, cost_basis, verification_status,
                verification_score, rubric_coverage, fallback_used,
                attempt_count, error_type, attempt_details_json
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )""",
            (
                experiment_id, row["case_id"], row["expected_complexity"], row["strategy"],
                row["selected_provider"], row["selected_model"], row["final_provider"],
                row["final_model"], row["success"], row["latency_ms"],
                row["input_tokens"], row["output_tokens"], row["estimated_cost_usd"],
                row["cost_basis"], row["verification_status"], row["verification_score"],
                row["rubric_coverage"], row["fallback_used"], row["attempt_count"],
                row["error_type"], json.dumps(row.get("attempt_details", []), ensure_ascii=False),
            ),
        )
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def complete_experiment(experiment_id: str) -> None:
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE benchmark_experiments SET completed_at = CURRENT_TIMESTAMP(6) WHERE experiment_id = %s",
            (experiment_id,),
        )
        connection.commit()
        cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
