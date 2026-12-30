from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
import sqlite3

from flask import current_app


@contextmanager
def connection():
    """Yield a database connection and commit writes only after success."""
    driver = current_app.config["DATABASE_DRIVER"]
    if driver == "sqlite":
        path = Path(current_app.config["SQLITE_PATH"])
        if str(path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
    elif driver == "mysql":
        import mysql.connector

        conn = mysql.connector.connect(**current_app.config["MYSQL_CONFIG"])
    else:
        raise RuntimeError(f"Unsupported database driver: {driver}")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _cursor(conn):
    if current_app.config["DATABASE_DRIVER"] == "mysql":
        return conn.cursor(dictionary=True)
    return conn.cursor()


def _parameters(params):
    if current_app.config["DATABASE_DRIVER"] == "sqlite":
        return tuple(str(value) if isinstance(value, Decimal) else value for value in params)
    return params


def query_all(sql, params=()):
    with connection() as conn:
        cursor = _cursor(conn)
        try:
            statement = sql.replace("?", "%s") if current_app.config["DATABASE_DRIVER"] == "mysql" else sql
            cursor.execute(statement, _parameters(params))
            rows = cursor.fetchall()
            return [dict(row) if isinstance(row, sqlite3.Row) else row for row in rows]
        finally:
            cursor.close()


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    with connection() as conn:
        cursor = _cursor(conn)
        try:
            statement = sql.replace("?", "%s") if current_app.config["DATABASE_DRIVER"] == "mysql" else sql
            cursor.execute(statement, _parameters(params))
            return cursor.lastrowid, cursor.rowcount
        finally:
            cursor.close()


def initialize_sqlite():
    """Create the isolated local/test schema and a fictional demo household."""
    schema = Path(__file__).resolve().parents[2] / "sql" / "schema.sqlite.sql"
    seed = Path(__file__).resolve().parents[2] / "sql" / "sample_data.sqlite.sql"
    with connection() as conn:
        conn.executescript(schema.read_text(encoding="utf-8"))
        demo_user = conn.execute(
            "SELECT id FROM users WHERE id = 1 AND email = 'demo@hearth.example'"
        ).fetchone()
        if not demo_user:
            conn.executescript(seed.read_text(encoding="utf-8"))
