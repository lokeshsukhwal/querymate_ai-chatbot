"""
Central lightweight control database.

Per the JD ("Central Lightweight Control Store"), this DB is intentionally
kept separate from customer business databases. It stores only operational
records: access logs, IP allow/block lists, conversation + message metadata.
It is a single SQLite file -- no separate admin UI is built on top of it.
"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base

settings = get_settings()
_engine = create_engine(
    f"sqlite:///{settings.CONTROL_DB_PATH}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


def init_control_db() -> None:
    from app.models import control_models  # noqa: F401 (register models on Base)
    from app.models import crm_models  # noqa: F401 (register models on Base)

    Base.metadata.create_all(bind=_engine)


def get_control_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
