from __future__ import annotations

from sqlalchemy import select

from app.models.control_models import Attachment
from app.repositories.base import BaseRepository


class AttachmentRepository(BaseRepository[Attachment]):
    model = Attachment

    def get_many(self, attachment_ids: list[str]) -> list[Attachment]:
        if not attachment_ids:
            return []
        stmt = select(Attachment).where(Attachment.id.in_(attachment_ids))
        return list(self.session.scalars(stmt))
