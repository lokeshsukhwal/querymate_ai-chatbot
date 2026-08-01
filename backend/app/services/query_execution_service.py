"""Executes a validated read-only SQL statement against the customer DB."""
from __future__ import annotations

import sqlite3


class QueryExecutionService:
    def execute(self, conn: sqlite3.Connection, sql: str) -> tuple[list[dict], int]:
        cursor = conn.execute(sql)
        columns = [d[0] for d in cursor.description] if cursor.description else []
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return rows, len(rows)
