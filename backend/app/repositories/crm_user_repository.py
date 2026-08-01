from __future__ import annotations

from sqlalchemy import select

from app.models.crm_models import CrmUser
from app.repositories.base import BaseRepository


class CrmUserRepository(BaseRepository[CrmUser]):
    model = CrmUser

    def get_by_username(self, username: str) -> CrmUser | None:
        stmt = select(CrmUser).where(CrmUser.username == username, CrmUser.is_active.is_(True))
        return self.session.scalar(stmt)

    def get_by_id(self, crm_user_id: str) -> CrmUser | None:
        return self.session.get(CrmUser, crm_user_id)

    def create(
        self,
        *,
        username: str,
        password_hash: str,
        display_name: str,
        customer_id: str,
        user_id: str,
        allowed_tables: list[str],
    ) -> CrmUser:
        user = CrmUser(
            username=username,
            password_hash=password_hash,
            display_name=display_name,
            customer_id=customer_id,
            user_id=user_id,
            allowed_tables_csv=",".join(allowed_tables),
        )
        return self.add(user)

    def update_ai_settings(
        self,
        user: CrmUser,
        *,
        ai_engine: str,
        ai_model: str,
        ai_api_key: str | None,
    ) -> CrmUser:
        """Persist this account's AI provider selection (see /crm/settings).

        `ai_api_key` is optional on purpose: the settings form never
        redisplays a previously-saved key back to the browser, so leaving
        the field blank has to mean "keep the existing key", not "clear it".
        Only a non-blank value overwrites what's stored.
        """
        user.ai_engine = ai_engine
        user.ai_model = ai_model
        if ai_api_key:
            user.ai_api_key = ai_api_key
        self.session.commit()
        self.session.refresh(user)
        return user
