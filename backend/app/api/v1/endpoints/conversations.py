"""
Conversation lifecycle endpoints: new / list / get / delete / bulk-delete.

Directly implements JD 2.1 "New Conversation", "Conversation History", and
"Conversation Deletion" -- kept intentionally simple (no separate admin
surface), matching the "part of the normal chat experience" requirement.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_conversation_repo, get_message_repo, get_runtime_context
from app.core.exceptions import ConversationNotFoundError
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.conversation import (
    BulkDeleteRequest,
    ConversationDetailOut,
    ConversationOut,
    MessageOut,
    NewConversationRequest,
)
from app.schemas.runtime import RuntimeContext

router = APIRouter(tags=["conversations"])


@router.post("/conversations", response_model=ConversationOut)
def create_conversation(
    payload: NewConversationRequest,
    context: RuntimeContext = Depends(get_runtime_context),
    repo: ConversationRepository = Depends(get_conversation_repo),
) -> ConversationOut:
    conv = repo.create(context.customer_id, context.user_id, title=payload.title or "New conversation")
    return ConversationOut.model_validate(conv).model_copy(update={"message_count": 0})


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(
    context: RuntimeContext = Depends(get_runtime_context),
    repo: ConversationRepository = Depends(get_conversation_repo),
) -> list[ConversationOut]:
    conversations = repo.list_for_user(context.customer_id, context.user_id)
    return [
        ConversationOut.model_validate(c).model_copy(update={"message_count": repo.message_count(c.id)})
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(
    conversation_id: str,
    context: RuntimeContext = Depends(get_runtime_context),
    repo: ConversationRepository = Depends(get_conversation_repo),
    message_repo: MessageRepository = Depends(get_message_repo),
) -> ConversationDetailOut:
    conv = repo.get(conversation_id, context.customer_id, context.user_id)
    if not conv:
        raise ConversationNotFoundError(f"Conversation '{conversation_id}' was not found.")
    messages = message_repo.history(conversation_id, limit=500)
    return ConversationDetailOut.model_validate(conv).model_copy(
        update={
            "message_count": len(messages),
            "messages": [MessageOut.model_validate(m) for m in messages],
        }
    )


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    context: RuntimeContext = Depends(get_runtime_context),
    repo: ConversationRepository = Depends(get_conversation_repo),
):
    deleted = repo.soft_delete(conversation_id, context.customer_id, context.user_id)
    if not deleted:
        raise ConversationNotFoundError(f"Conversation '{conversation_id}' was not found.")
    return {"deleted": True, "conversation_id": conversation_id}


@router.post("/conversations/bulk-delete")
def bulk_delete_conversations(
    payload: BulkDeleteRequest,
    context: RuntimeContext = Depends(get_runtime_context),
    repo: ConversationRepository = Depends(get_conversation_repo),
):
    count = repo.bulk_soft_delete(payload.conversation_ids, context.customer_id, context.user_id)
    return {"deleted_count": count}
