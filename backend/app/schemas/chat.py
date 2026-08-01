from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    conversation_id: str | None = Field(
        default=None, description="Existing conversation id, or null to start a new one"
    )
    message: str = Field(..., min_length=1, max_length=8000)
    attachment_ids: list[str] = Field(default_factory=list, description="Previously uploaded PDF ids to use as context")


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    sql_used: str | None = None
    row_count: int | None = None
    used_attachments: list[str] = Field(default_factory=list)
