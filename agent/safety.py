"""Validate that generated SQL is read-only and safe to execute."""

from __future__ import annotations

import re

FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|"
    r"PRAGMA|VACUUM|REINDEX|TRUNCATE|GRANT|REVOKE|INTO|EXEC|EXECUTE|"
    r"TRIGGER|VIEW|INDEX)\b",
    re.IGNORECASE,
)

MULTI_STATEMENT = re.compile(r";\s*\S")


def sanitize_sql(sql: str) -> str:
    cleaned = sql.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = cleaned.strip().rstrip(";").strip()
    return cleaned


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    cleaned = sanitize_sql(sql)
    if not cleaned:
        return False, "Empty SQL statement."
    if MULTI_STATEMENT.search(cleaned + ";x"):
        # Reject multiple statements
        if ";" in cleaned:
            return False, "Multiple SQL statements are not allowed."
    if FORBIDDEN.search(cleaned):
        return False, "Only read-only SELECT queries are permitted."
    if not re.match(r"^\s*(WITH|SELECT)\b", cleaned, re.IGNORECASE):
        return False, "Query must start with SELECT or WITH (CTE)."
    return True, cleaned
