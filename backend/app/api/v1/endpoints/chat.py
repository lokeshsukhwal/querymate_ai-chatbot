"""
Core conversational querying endpoint.

Implements the JD's Request/Response Flow steps 5-9: accepts the user's
natural-language question plus runtime context, and returns a final answer
after schema-aware SQL generation/execution and RAG-style response
synthesis. See docs/API.md for the full contract.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_access_control_service, get_client_ip, get_orchestration_service, get_runtime_context
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.runtime import RuntimeContext
from app.services.access_control_service import AccessControlService
from app.services.conversation_orchestration_service import ConversationOrchestrationService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def send_message(
    payload: ChatRequest,
    request: Request,
    context: RuntimeContext = Depends(get_runtime_context),
    orchestrator: ConversationOrchestrationService = Depends(get_orchestration_service),
    access_control: AccessControlService = Depends(get_access_control_service),
    client_ip: str = Depends(get_client_ip),
) -> ChatResponse:
    access_control.enforce_ip_policy(context.customer_id, client_ip)

    response = orchestrator.handle_message(
        context=context,
        conversation_id=payload.conversation_id,
        question=payload.message,
        attachment_ids=payload.attachment_ids,
    )

    access_control.log(
        customer_id=context.customer_id,
        user_id=context.user_id,
        ip_address=client_ip,
        path=str(request.url.path),
        method=request.method,
        status_code=200,
        outcome="allowed",
    )
    return response
