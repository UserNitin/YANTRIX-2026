"""Read-only SQLite access for the university intelligence database."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "university_intelligence.db"


def get_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def run_query(sql: str, params: tuple | list | None = None) -> pd.DataFrame:
    """Execute a SELECT query and return a DataFrame."""
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params or [])


def run_query_dicts(sql: str, params: tuple | list | None = None) -> list[dict[str, Any]]:
    with get_connection() as conn:
        cur = conn.execute(sql, params or [])
        rows = cur.fetchall()
        return [dict(r) for r in rows]


def get_schema_text() -> str:
    """Human-readable schema for the agent prompt."""
    with get_connection() as conn:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        lines: list[str] = []
        for (table,) in tables:
            cols = conn.execute(f"PRAGMA table_info([{table}])").fetchall()
            col_bits = ", ".join(
                f"{c['name']} {c['type']}" + (" PRIMARY KEY" if c["pk"] else "")
                for c in cols
            )
            count = conn.execute(f"SELECT COUNT(*) FROM [{table}]").fetchone()[0]
            lines.append(f"TABLE {table} ({count} rows): {col_bits}")
        lines.append(
            "\nRelationships:\n"
            "- students.student_id -> enrollments, attendance, assessments, fee_payments\n"
            "- courses.course_id -> enrollments, attendance, assessments\n"
            "- students.department / courses.department link academic programmes\n"
            "- attendance percentage = 100.0 * classes_attended / total_classes\n"
            "- total assessment score = internal_marks + exam_marks + assignment_score\n"
            "- fee balance = total_fees - amount_paid; payment_status in ('Paid','Partial')"
        )
        return "\n".join(lines)
