"""
End-to-end orchestration for a single chat turn.

This is the "conductor" the JD's Request/Response flow describes (steps 4-10
of docs/ARCHITECTURE.md): resolve conversation, prepare allowed schema scope,
generate + validate + execute SQL, pull PDF context, generate the final
answer, then persist everything.
"""
from __future__ import annotations

import sqlite3

from app.core.logging import logger
from app.db.customer_db import get_customer_connection
from app.models.control_models import Attachment
from app.repositories.attachment_repository import AttachmentRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.chat import ChatResponse
from app.schemas.runtime import RuntimeContext
from app.services.pdf_service import PdfService
from app.services.query_execution_service import QueryExecutionService
from app.services.rag_response_service import RagResponseService
from app.services.sql_generation_service import SqlGenerationService


class ConversationOrchestrationService:
    def __init__(
        self,
        conversation_repo: ConversationRepository,
        message_repo: MessageRepository,
        attachment_repo: AttachmentRepository,
    ):
        self.conversation_repo = conversation_repo
        self.message_repo = message_repo
        self.attachment_repo = attachment_repo
        self.sql_service = SqlGenerationService()
        self.query_service = QueryExecutionService()
        self.rag_service = RagResponseService()
        self.pdf_service = PdfService()

    def handle_message(
        self,
        *,
        context: RuntimeContext,
        conversation_id: str | None,
        question: str,
        attachment_ids: list[str],
    ) -> ChatResponse:
        conversation = self._resolve_conversation(context, conversation_id)

        history_msgs = self.message_repo.history(conversation.id, limit=12)
        recent_history = [(m.role, m.content) for m in history_msgs]

        self.message_repo.add_message(conversation.id, "user", question)

        sql_used: str | None = None
        row_count: int | None = None
        query_rows: list[dict] | None = None

        try:
            conn: sqlite3.Connection = get_customer_connection(context.customer_id)
            try:
                sql_used, _schema_ctx = self.sql_service.generate_sql(
                    context=context, conn=conn, question=question, recent_history=recent_history
                )
                if sql_used:
                    query_rows, row_count = self.query_service.execute(conn, sql_used)
            finally:
                conn.close()
        except Exception:
            # Customer DB may not exist yet, generated SQL may have failed
            # sql_safety validation, or execution hit a real error (e.g. a
            # stale local customer_dbs/<id>.db with an outdated schema from
            # an older checkout). We still try to answer using PDF context /
            # conversation only -- but this is logged (not swallowed) so it's
            # visible in the terminal / storage/service.log instead of
            # silently degrading with no clue why.
            logger.exception(
                "SQL generation/execution failed for customer_id={} question={!r}; "
                "falling back to a data-less answer. If this keeps happening, check "
                "whether backend/storage/customer_dbs/{}.db is stale (schema mismatch) "
                "and needs to be deleted + re-seeded.",
                context.customer_id,
                question,
                context.customer_id,
            )
            sql_used, query_rows, row_count = None, None, None

        attachments: list[Attachment] = self.attachment_repo.get_many(attachment_ids)
        pdf_context = None
        if attachments:
            texts = [a.extracted_text for a in attachments if a.extracted_text]
            pdf_context = self.pdf_service.build_relevant_context(texts, question)

        answer = self.rag_service.generate_answer(
            context=context,
            question=question,
            query_rows=query_rows,
            pdf_context=pdf_context,
            recent_history=recent_history,
        )

        assistant_msg = self.message_repo.add_message(conversation.id, "assistant", answer, sql_used=sql_used)
        self.conversation_repo.touch(conversation.id)
        self.conversation_repo.set_title_if_default(conversation.id, question)

        return ChatResponse(
            conversation_id=conversation.id,
            message_id=assistant_msg.id,
            answer=answer,
            sql_used=sql_used,
            row_count=row_count,
            used_attachments=[a.id for a in attachments],
        )

    def _resolve_conversation(self, context: RuntimeContext, conversation_id: str | None):
        if conversation_id:
            # Scoped by user_id as well as customer_id: if conversation_id belongs
            # to a different end-user under the same tenant, this returns None and
            # we fall through to creating a brand-new conversation for THIS user,
            # rather than silently hijacking someone else's thread.
            existing = self.conversation_repo.get(conversation_id, context.customer_id, context.user_id)
            if existing:
                return existing
        return self.conversation_repo.create(context.customer_id, context.user_id)
