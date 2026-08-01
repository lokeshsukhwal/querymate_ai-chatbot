"""
SQL safety validation.

The JD requires "Controlled SQL Generation" that stays within the permitted
data scope. We enforce this independent of whatever the LLM produces:

  1. Only a single SELECT statement is allowed (no INSERT/UPDATE/DELETE/DDL/
     PRAGMA/ATTACH/multi-statement injection).
  2. Every table referenced in the parsed query must be in the allowed-tables
     set sent by the host platform for this session.
  3. A LIMIT is enforced/injected to keep result sets and token usage bounded.

This is belt-and-suspenders on top of prompting the model to only use
allowed tables -- the model output is never trusted blindly.
"""
from __future__ import annotations

import sqlglot
from sqlglot import exp

from app.core.exceptions import UnsafeSqlError

FORBIDDEN_KEYWORDS = {
    "insert", "update", "delete", "drop", "alter", "create", "attach",
    "detach", "pragma", "vacuum", "replace", "reindex", "truncate",
}


def validate_and_cap_select(sql: str, allowed_tables: list[str], max_rows: int) -> str:
    if not sql or not sql.strip():
        raise UnsafeSqlError("Generated SQL was empty.")

    lowered = sql.strip().lower()
    if ";" in sql.strip().rstrip(";"):
        raise UnsafeSqlError("Multiple SQL statements are not permitted.")

    for kw in FORBIDDEN_KEYWORDS:
        if kw in lowered.split():
            raise UnsafeSqlError(f"Statement type '{kw}' is not permitted; only SELECT is allowed.")

    try:
        parsed = sqlglot.parse_one(sql, read="sqlite")
    except Exception as exc:  # sqlglot.errors.ParseError
        raise UnsafeSqlError(f"Could not parse generated SQL: {exc}") from exc

    if not isinstance(parsed, exp.Select):
        raise UnsafeSqlError("Only SELECT statements are permitted.")

    allowed = {t.lower() for t in allowed_tables}
    referenced_tables = {t.name.lower() for t in parsed.find_all(exp.Table)}
    disallowed = referenced_tables - allowed
    if disallowed:
        raise UnsafeSqlError(
            f"Query references tables outside the permitted scope: {', '.join(sorted(disallowed))}"
        )

    existing_limit = parsed.args.get("limit")
    if existing_limit is None:
        parsed = parsed.limit(max_rows)
    else:
        try:
            current = int(existing_limit.expression.this)
            if current > max_rows:
                parsed = parsed.limit(max_rows)
        except Exception:
            parsed = parsed.limit(max_rows)

    return parsed.sql(dialect="sqlite")
