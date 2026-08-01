"""
Zero-cost, fully offline stand-in for a real LLM.

Selected via `X-QueryMate-AI-Engine: mock`. Lets the full pipeline -- schema
introspection, SQL generation, execution against the real customer SQLite
DB, and answer synthesis -- be exercised end-to-end with no external API
key, no network access, and no cost. Useful for local demos/CI when no LLM
provider credits are available, and for automated testing of the
orchestration flow without mocking every LangChain call individually.

It duck-types the two methods the rest of the codebase actually calls on a
chat model (`invoke(messages) -> object_with_.content`), so it's a drop-in
replacement for a real `BaseChatModel` from the caller's point of view --
see `llm_provider_factory.build_chat_model`.

IMPORTANT: this is intentionally a simple heuristic, NOT a real NL-to-SQL
engine. The actual dynamic SQL generation the JD requires lives in
`sql_generation_service.py` and is fully driven by a real LLM (OpenAI /
Azure OpenAI / Anthropic / Gemini / Groq) once a funded API key is configured -- that path
sends the real question + schema + conversation history to the model and
lets it write arbitrary SELECT statements. This mock exists purely so the
rest of the pipeline (scope enforcement, execution, persistence, UI) can be
exercised without paying for LLM calls. To keep the offline demo honest
about that difference, it does a bit more than "SELECT * always": it
recognizes a handful of common question shapes (aggregates, status filters)
so different questions visibly produce different SQL.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_NUMERIC_COLUMN_HINTS = ("amount", "price", "total", "value", "cost")
_AGGREGATE_SUM_PHRASES = ("total", "sum", "how much")
_AGGREGATE_COUNT_PHRASES = ("count", "how many", "number of")
# Common status-like values worth detecting directly in the question text.
# A real LLM infers these from general knowledge of the domain; the mock
# just checks for literal mentions.
_STATUS_VALUE_CANDIDATES = ("overdue", "paid", "draft", "pending", "won", "lost", "open", "closed")


@dataclass
class _MockResult:
    content: str


class MockChatModel:
    def invoke(self, messages) -> _MockResult:
        system_content = ""
        human_content = ""
        for m in messages:
            msg_type = getattr(m, "type", "") or m.__class__.__name__.lower()
            if "system" in msg_type:
                system_content = m.content
            elif "human" in msg_type:
                human_content = m.content

        if "SQL analyst" in system_content:
            return _MockResult(content=self._mock_sql(system_content, human_content))
        return _MockResult(content=self._mock_answer(human_content))

    def _mock_sql(self, system_content: str, human_content: str) -> str:
        tables = re.findall(r"TABLE (\w+) \(([^)]*)\)", system_content)
        if not tables:
            return "NO_QUERY"

        # Only look at the new question, not the whole conversation transcript
        # baked into human_content, so table/intent selection reacts to what
        # was actually just asked.
        question_match = re.search(r"New question:\s*(.+)", human_content)
        question = (question_match.group(1) if question_match else human_content).lower().strip()
        question_words = set(re.findall(r"\w+", question))

        def score(table_name: str, columns: str) -> int:
            haystack = f"{table_name} {columns}".lower()
            return sum(1 for w in question_words if len(w) > 3 and w in haystack)

        best_table, best_columns_raw = max(tables, key=lambda t: score(t[0], t[1]))
        columns = [c.strip().split(" ")[0].lower() for c in best_columns_raw.split(",") if c.strip()]

        where_clause = self._infer_where_clause(question, columns)

        if any(p in question for p in _AGGREGATE_SUM_PHRASES):
            numeric_col = next((c for c in columns if any(h in c for h in _NUMERIC_COLUMN_HINTS)), None)
            if numeric_col:
                sql = f"SELECT SUM({numeric_col}) AS total FROM {best_table}"
                return sql + where_clause

        if any(p in question for p in _AGGREGATE_COUNT_PHRASES):
            sql = f"SELECT COUNT(*) AS count FROM {best_table}"
            return sql + where_clause

        return f"SELECT * FROM {best_table}{where_clause} LIMIT 5"

    def _infer_where_clause(self, question: str, columns: list[str]) -> str:
        if "status" not in columns:
            return ""
        for value in _STATUS_VALUE_CANDIDATES:
            if value in question:
                return f" WHERE status = '{value}'"
        return ""

    def _mock_answer(self, human_content: str) -> str:
        return (
            "**[MOCK MODE]** No real AI provider was called (`X-QueryMate-AI-Engine: mock`). "
            "This response is generated locally so you can verify the pipeline end-to-end "
            "without an LLM API key. Below is the exact context a real model would have "
            "received (query results / PDF context / conversation history):\n\n"
            f"```\n{human_content[:2000]}\n```"
        )
