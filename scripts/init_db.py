"""Create NeuroRoute telemetry tables in the configured MySQL database."""

from pathlib import Path

from database.connection import get_connection


def initialize_database() -> None:
    schema_path = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
    schema = schema_path.read_text(encoding="utf-8")
    statements = [statement.strip() for statement in schema.split(";") if statement.strip()]

    connection = get_connection()
    try:
        cursor = connection.cursor()
        for statement in statements:
            if statement and not statement.startswith("--"):
                cursor.execute(statement)
            elif statement:
                # Remove leading SQL comment lines before executing the statement.
                lines = [line for line in statement.splitlines() if not line.lstrip().startswith("--")]
                cleaned = "\n".join(lines).strip()
                if cleaned:
                    cursor.execute(cleaned)
        connection.commit()
        cursor.close()
        print("NeuroRoute database tables created/verified successfully.")
        print("  - request_logs: one summary per request")
        print("  - model_runs: one record per model execution attempt")
        print("Raw prompts and generated answers are not stored.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
