"""
Final answer generation.

Combines: the user's question, SQL query results (if any), PDF context (if
any), and recent conversation history, per the JD's "PDF + Database Context
Combination" and "Multi-Turn Conversation Continuity" requirements. This is
the last step of the pipeline -- the model only ever sees *query results*,
never the raw table contents, which keeps token usage bounded.
"""
from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.schemas.runtime import RuntimeContext
from app.services.llm_provider_factory import build_chat_model

ANSWER_SYSTEM_PROMPT = """You are a business data assistant embedded inside a host platform.
Answer the user's question using ONLY the information given below (query results, PDF context,
and conversation history). Be concise, use plain business language, and format numbers/tables
clearly using markdown when helpful. If the provided data does not answer the question, say so
honestly rather than guessing. Never mention SQL, table names, or internal system details unless
the user explicitly asks about the query.
"""


class RagResponseService:
    def generate_answer(
        self,
        *,
        context: RuntimeContext,
        question: str,
        query_rows: list[dict] | None,
        pdf_context: str | None,
        recent_history: list[tuple[str, str]],
    ) -> str:
        model = build_chat_model(context, temperature=0.2)

        parts = [f"User question: {question}"]
        if query_rows is not None:
            parts.append(f"Database query results (JSON, may be empty):\n{json.dumps(query_rows, default=str)}")
        if pdf_context:
            parts.append(f"Relevant PDF context:\n{pdf_context}")
        if recent_history:
            history_text = "\n".join(f"{role}: {content}" for role, content in recent_history[-6:])
            parts.append(f"Recent conversation:\n{history_text}")

        messages = [
            SystemMessage(content=ANSWER_SYSTEM_PROMPT),
            HumanMessage(content="\n\n".join(parts)),
        ]
        return model.invoke(messages).content.strip()
