"""
Demo CRM host user accounts.

Kept deliberately separate from control_models.py: those tables serve the
*real* JD architecture (conversations/messages/access control, all trusted
via the host-platform header contract). CrmUser exists only for this project's
local demo CRM (see docs/CRM_DEMO.md) -- a stand-in "pretend host platform"
with actual username/password login, so you can log in as different
end-users and see the chatbot behave accordingly (per-user isolation, data
scope) instead of editing URL params or the setup screen by hand.

Still stored in the same lightweight control DB (one SQLite file, per the
JD's "central lightweight control store" -- no separate database needed for
this either).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class CrmUser(Base):
    __tablename__ = "crm_users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)

    # The host-platform-style identity this login maps to -- this is exactly what
    # a real host platform would already know about the signed-in user
    # and would pass to the chatbot as trusted headers/embed config. Two
    # CrmUsers can share the same customer_id (same tenant, different
    # end-users) to exercise per-user conversation isolation.
    customer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    allowed_tables_csv: Mapped[str] = mapped_column(Text, default="")

    # Per-account AI provider selection -- the piece of "the host platform
    # selects engine/model/key at runtime" that this demo CRM previously
    # skipped by hardcoding aiEngine=mock in the dashboard route. Defaults to
    # the zero-cost mock provider so existing seeded demo accounts keep
    # working unchanged until someone visits /crm/settings and configures a
    # real provider. `ai_api_key` is only ever written from the settings form
    # and never rendered back to the browser (see crm_settings.html) -- same
    # spirit as never persisting a real end-user's password in plaintext,
    # even though this is a demo control DB, not a production secrets store.
    ai_engine: Mapped[str] = mapped_column(String(32), default="mock")
    ai_model: Mapped[str] = mapped_column(String(128), default="mock-model")
    ai_api_key: Mapped[str] = mapped_column(String(512), default="mock-key")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    @property
    def allowed_tables(self) -> list[str]:
        return [t.strip() for t in self.allowed_tables_csv.split(",") if t.strip()]
