from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.control_models import Conversation, Message
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    model = Conversation

    def create(self, customer_id: str, user_id: str, title: str = "New conversation") -> Conversation:
        conv = Conversation(customer_id=customer_id, user_id=user_id, title=title)
        return self.add(conv)

    def get(self, conversation_id: str, customer_id: str, user_id: str) -> Conversation | None:
        """
        Scoped by BOTH customer_id and user_id -- a conversation belongs to
        one specific end-user, not to the tenant as a whole. Two
        different end-users under the same customer must never be able to
        read, continue, or delete each other's conversations even if they
        somehow learn the conversation id (see tests/test_per_user_isolation.py).
        """
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.customer_id == customer_id,
            Conversation.user_id == user_id,
            Conversation.is_deleted.is_(False),
        )
        return self.session.scalar(stmt)

    def list_for_user(self, customer_id: str, user_id: str) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(
                Conversation.customer_id == customer_id,
                Conversation.user_id == user_id,
                Conversation.is_deleted.is_(False),
            )
            .order_by(Conversation.updated_at.desc())
        )
        return list(self.session.scalars(stmt))

    def message_count(self, conversation_id: str) -> int:
        stmt = select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
        return self.session.scalar(stmt) or 0

    def soft_delete(self, conversation_id: str, customer_id: str, user_id: str) -> bool:
        conv = self.get(conversation_id, customer_id, user_id)
        if not conv:
            return False
        conv.is_deleted = True
        self.session.commit()
        return True

    def bulk_soft_delete(self, conversation_ids: list[str], customer_id: str, user_id: str) -> int:
        stmt = select(Conversation).where(
            Conversation.id.in_(conversation_ids),
            Conversation.customer_id == customer_id,
            Conversation.user_id == user_id,
        )
        conversations = list(self.session.scalars(stmt))
        for conv in conversations:
            conv.is_deleted = True
        self.session.commit()
        return len(conversations)

    def touch(self, conversation_id: str) -> None:
        from datetime import datetime, timezone

        conv = self.session.get(Conversation, conversation_id)
        if conv:
            conv.updated_at = datetime.now(timezone.utc)
            self.session.commit()

    def set_title_if_default(self, conversation_id: str, candidate_title: str) -> None:
        conv = self.session.get(Conversation, conversation_id)
        if conv and conv.title == "New conversation":
            conv.title = candidate_title[:255]
            self.session.commit()
