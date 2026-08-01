"""Exportable output endpoints (JD 2.1 "Exportable Output" -> PDF / Word)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.api.deps import get_conversation_repo, get_export_service, get_message_repo, get_runtime_context
from app.core.exceptions import ConversationNotFoundError
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.runtime import RuntimeContext
from app.services.export_service import ExportService

router = APIRouter(tags=["export"])


@router.get("/conversations/{conversation_id}/export")
def export_conversation(
    conversation_id: str,
    format: str = Query("pdf", pattern="^(pdf|docx)$"),
    context: RuntimeContext = Depends(get_runtime_context),
    conv_repo: ConversationRepository = Depends(get_conversation_repo),
    message_repo: MessageRepository = Depends(get_message_repo),
    export_service: ExportService = Depends(get_export_service),
):
    conv = conv_repo.get(conversation_id, context.customer_id, context.user_id)
    if not conv:
        raise ConversationNotFoundError(f"Conversation '{conversation_id}' was not found.")

    messages = message_repo.history(conversation_id, limit=1000)
    pairs = [(m.role, m.content) for m in messages]

    if format == "docx":
        path = export_service.export_conversation_docx(conv.title, pairs)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        path = export_service.export_conversation_pdf(conv.title, pairs)
        media_type = "application/pdf"

    return FileResponse(path=str(path), media_type=media_type, filename=path.name)
