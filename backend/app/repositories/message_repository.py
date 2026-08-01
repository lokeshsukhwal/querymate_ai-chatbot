from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.control_models import Message
from app.repositories.base import BaseRepository


class MessageRepository(BaseRepository[Message]):
    model = Message

    def add_message(
        self, conversation_id: str, role: str, content: str, sql_used: str | None = None
    ) -> Message:
        msg = Message(conversation_id=conversation_id, role=role, content=content, sql_used=sql_used)
        return self.add(msg)

    def history(self, conversation_id: str, limit: int = 20) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return list(reversed(list(self.session.scalars(stmt))))
