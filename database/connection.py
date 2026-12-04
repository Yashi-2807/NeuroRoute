"""Connection helpers for NeuroRoute's MySQL database."""

import mysql.connector
from mysql.connector import MySQLConnection

from config.settings import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME


def get_connection() -> MySQLConnection:
    """Open a new MySQL connection using credentials from the local .env file."""
    if not DB_PASSWORD:
        raise RuntimeError("DB_PASSWORD is missing. Add it to the project's .env file.")

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        connection_timeout=10,
        autocommit=False,
    )


def test_connection() -> str:
    """Run a small health check and return the selected database and DB user."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE(), CURRENT_USER()")
        database_name, current_user = cursor.fetchone()
        cursor.close()
        return f"Connected to database '{database_name}' as '{current_user}'."
    finally:
        connection.close()


if __name__ == "__main__":
    print(test_connection())
