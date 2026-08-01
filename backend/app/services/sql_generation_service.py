"""
Natural-language -> SQL generation, constrained to the allowed schema scope.

Flow:
  1. Build a compact schema description for only the allowed tables/views.
  2. Ask the LLM for a single SELECT statement answering the user's question,
     given that schema and recent conversation context.
  3. Validate the returned SQL with `sql_safety.validate_and_cap_select`
     before it is ever executed (see that module for the enforced rules).
"""
from __future__ import annotations

import re
import sqlite3

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.schemas.runtime import RuntimeContext
from app.services.llm_provider_factory import build_chat_model
from app.services.schema_introspection_service import SchemaIntrospectionService
from app.services.sql_safety import validate_and_cap_select

SQL_SYSTEM_PROMPT = """You are a careful SQL analyst working with a SQLite database.
Rules you MUST follow:
- Only write a single SELECT statement. Never write INSERT/UPDATE/DELETE/DDL.
- Only reference the tables/columns given in the schema below. Never invent columns.
- If the question cannot be answered with the given schema, respond with exactly: NO_QUERY
- Return ONLY the raw SQL (or NO_QUERY). No markdown fences, no explanation.

Schema (allowed scope only):
{schema}
"""


class SqlGenerationService:
    def __init__(self):
        self.schema_service = SchemaIntrospectionService()
        self.settings = get_settings()

    def generate_sql(
        self,
        *,
        context: RuntimeContext,
        conn: sqlite3.Connection,
        question: str,
        recent_history: list[tuple[str, str]],
    ) -> tuple[str | None, str]:
        """Returns (validated_sql_or_None, schema_context_used)."""
        tables = self.schema_service.describe_allowed_scope(conn, context.allowed_tables)
        schema_context = self.schema_service.to_prompt_context(tables)

        if not tables:
            return None, schema_context

        model = build_chat_model(context)
        history_text = "\n".join(f"{role}: {content}" for role, content in recent_history[-6:])

        messages = [
            SystemMessage(content=SQL_SYSTEM_PROMPT.format(schema=schema_context)),
            HumanMessage(
                content=(
                    f"Conversation so far:\n{history_text}\n\n"
                    f"New question: {question}\n"
                    "Write the SQL now."
                )
            ),
        ]
        raw_sql = model.invoke(messages).content.strip()
        raw_sql = re.sub(r"^```sql|```$|^```", "", raw_sql, flags=re.IGNORECASE | re.MULTILINE).strip()

        if raw_sql.upper() == "NO_QUERY" or not raw_sql:
            return None, schema_context

        validated = validate_and_cap_select(
            raw_sql, context.allowed_tables, self.settings.MAX_SQL_ROWS_RETURNED
        )
        return validated, schema_context
