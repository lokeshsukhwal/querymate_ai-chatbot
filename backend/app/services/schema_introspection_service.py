"""
Schema-first introspection.

Instead of ever feeding raw customer rows into the LLM, we describe the
*structure* (tables, columns, types, and a small sample where safe) of only
the tables/views the host platform allowed for this session. This directly implements
the JD's "Structure-First Query Approach" and "Schema Awareness" requirements
and is what keeps token usage / cost practical for invoice- or
transaction-heavy customers.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field


@dataclass
class ColumnInfo:
    name: str
    type: str
    nullable: bool
    primary_key: bool


@dataclass
class TableInfo:
    name: str
    columns: list[ColumnInfo] = field(default_factory=list)
    sample_rows: list[dict] = field(default_factory=list)


class SchemaIntrospectionService:
    def __init__(self, max_sample_rows: int = 3):
        self.max_sample_rows = max_sample_rows

    def describe_allowed_scope(
        self, conn: sqlite3.Connection, allowed_tables: list[str]
    ) -> list[TableInfo]:
        if not allowed_tables:
            return []

        existing = self._existing_table_names(conn)
        scoped = [t for t in allowed_tables if t in existing]

        tables: list[TableInfo] = []
        for table_name in scoped:
            columns = self._columns_for(conn, table_name)
            samples = self._safe_samples(conn, table_name)
            tables.append(TableInfo(name=table_name, columns=columns, sample_rows=samples))
        return tables

    def _existing_table_names(self, conn: sqlite3.Connection) -> set[str]:
        cur = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'"
        )
        return {row[0].lower() for row in cur.fetchall()}

    def _columns_for(self, conn: sqlite3.Connection, table_name: str) -> list[ColumnInfo]:
        cur = conn.execute(f"PRAGMA table_info('{table_name}')")
        return [
            ColumnInfo(name=row[1], type=row[2] or "TEXT", nullable=not row[3], primary_key=bool(row[5]))
            for row in cur.fetchall()
        ]

    def _safe_samples(self, conn: sqlite3.Connection, table_name: str) -> list[dict]:
        try:
            cur = conn.execute(f"SELECT * FROM '{table_name}' LIMIT {self.max_sample_rows}")
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]
        except sqlite3.Error:
            return []

    def to_prompt_context(self, tables: list[TableInfo]) -> str:
        """Render a compact schema description suitable for an LLM prompt."""
        lines: list[str] = []
        for t in tables:
            col_desc = ", ".join(f"{c.name} {c.type}" for c in t.columns)
            lines.append(f"TABLE {t.name} ({col_desc})")
        return "\n".join(lines)
