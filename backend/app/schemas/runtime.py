"""
RuntimeContext: the trusted per-request configuration passed by the host platform.

Per the JD, the host platform (not this service) owns: end-user authentication,
AI engine/model selection, API key issuance, and the allowed table/view
scope for the session. This model is the single source of truth for that
contract inside the backend -- every downstream service depends on it
instead of re-deriving trust decisions.
"""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class RuntimeContext(BaseModel):
    customer_id: str = Field(..., description="Host-platform customer/tenant identifier")
    session_token: str = Field(..., description="Opaque trusted token issued by the host platform for this session")
    user_id: str = Field(..., description="Host-platform end-user identifier (for logging/attribution only)")
    ai_engine: str = Field(..., description="AI provider, e.g. 'openai', 'azure_openai', 'anthropic', 'gemini', 'groq'")
    ai_model: str = Field(..., description="Model name for the chosen engine")
    api_key: str = Field(..., description="Runtime API key for the chosen provider (never persisted)")
    allowed_tables: list[str] = Field(default_factory=list, description="Tables/views permitted for this session")
    user_scope: str = Field(default="read", description="Data access scope, e.g. 'read' / 'read_limited'")
    request_id: str | None = Field(default=None, description="Optional host-supplied correlation id")

    @field_validator("allowed_tables")
    @classmethod
    def _normalize_tables(cls, v: list[str]) -> list[str]:
        return [t.strip().lower() for t in v if t.strip()]

    @field_validator("customer_id", "session_token", "user_id", "ai_engine", "ai_model", "api_key")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must not be blank")
        return v.strip()
