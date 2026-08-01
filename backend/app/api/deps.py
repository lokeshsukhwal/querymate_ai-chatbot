"""FastAPI dependency-injection wiring (constructor injection, not globals)."""
from __future__ import annotations

from fastapi import Request
from sqlalchemy.orm import Session

from app.core.exceptions import MissingRuntimeContextError
from app.db.control_db import get_control_session
from app.repositories.access_control_repository import AccessControlRepository
from app.repositories.attachment_repository import AttachmentRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.runtime import RuntimeContext
from app.services.access_control_service import AccessControlService
from app.services.conversation_orchestration_service import ConversationOrchestrationService
from app.services.export_service import ExportService
from app.services.pdf_service import PdfService

from fastapi import Depends


def get_runtime_context(request: Request) -> RuntimeContext:
    context = getattr(request.state, "runtime_context", None)
    if context is None:
        raise MissingRuntimeContextError("Runtime context was not attached to the request.")
    return context


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_conversation_repo(session: Session = Depends(get_control_session)) -> ConversationRepository:
    return ConversationRepository(session)


def get_message_repo(session: Session = Depends(get_control_session)) -> MessageRepository:
    return MessageRepository(session)


def get_attachment_repo(session: Session = Depends(get_control_session)) -> AttachmentRepository:
    return AttachmentRepository(session)


def get_access_control_repo(session: Session = Depends(get_control_session)) -> AccessControlRepository:
    return AccessControlRepository(session)


def get_access_control_service(
    repo: AccessControlRepository = Depends(get_access_control_repo),
) -> AccessControlService:
    return AccessControlService(repo)


def get_orchestration_service(
    conversation_repo: ConversationRepository = Depends(get_conversation_repo),
    message_repo: MessageRepository = Depends(get_message_repo),
    attachment_repo: AttachmentRepository = Depends(get_attachment_repo),
) -> ConversationOrchestrationService:
    return ConversationOrchestrationService(conversation_repo, message_repo, attachment_repo)


def get_pdf_service() -> PdfService:
    return PdfService()


def get_export_service() -> ExportService:
    return ExportService()
