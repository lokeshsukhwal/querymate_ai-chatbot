"""
Central application configuration.

All values are sourced from environment variables (see .env.example). Nothing
secret is hard-coded. This keeps the service a lightweight, self-hosted
component that can be reconfigured per customer deployment without code
changes, matching the JD requirement that the host platform owns keys/certs and the AI
service simply consumes runtime configuration.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "QueryMate Service"
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    CORS_ALLOWED_ORIGINS: str = "*"

    QUERYMATE_SHARED_SECRET: str = "change-me-in-production"
    ENFORCE_REQUEST_SIGNATURE: bool = False

    CONTROL_DB_PATH: str = "./storage/control.db"
    CUSTOMER_DB_DIR: str = "./storage/customer_dbs"
    UPLOAD_DIR: str = "./storage/uploads"
    EXPORT_DIR: str = "./storage/exports"
    CUSTOMER_DB_TEMPLATE_PATH: str = "./scripts/customer_db_template.sql"

    DEFAULT_AI_ENGINE: str = "openai"
    DEFAULT_AI_MODEL: str = "gpt-4o-mini"
    AI_REQUEST_TIMEOUT_SECONDS: int = 45
    MAX_SQL_ROWS_RETURNED: int = 200

    ACCESS_LOG_RETENTION_DAYS: int = 90
    MAX_FAILED_ATTEMPTS_BEFORE_BLOCK: int = 10
    FAILED_ATTEMPT_WINDOW_MINUTES: int = 15

    # Convenience-only flag for hosting a public demo (see docs/DEPLOYMENT.md
    # "Hosting a public demo"). When true, the service seeds "demo-customer"
    # with sample invoice + CRM data on first startup if it doesn't already
    # exist -- useful on hosting platforms with no interactive shell access.
    # Leave false for any real host-platform deployment; customer data there is
    # owned and provisioned by the host platform, not this service.
    AUTO_SEED_DEMO_DATA: bool = False

    # ---- Demo CRM host (test/demo-only, see docs/CRM_DEMO.md) ----
    # This is a standalone "pretend host platform" built for local testing:
    # real username/password login, so you can log in as different end-users
    # and confirm the chatbot actually behaves per-user (isolation, data
    # scope) instead of trusting whatever a URL param or the setup screen
    # says. Its session cookie secret is intentionally separate from
    # QUERYMATE_SHARED_SECRET above -- that one is the trust boundary with
    # a *real* host platform; this one only signs this demo CRM's own login cookie.
    CRM_SESSION_SECRET: str = "change-me-in-production-crm"
    CRM_SESSION_MAX_AGE_SECONDS: int = 28800  # 8 hours
    # Where the built widget assets live, for the CRM dashboard to embed the
    # chatbot the same way a real host page would. Run `npm run build` in
    # frontend/ first; if this directory doesn't exist yet, the dashboard
    # still works but shows a "widget not built" notice instead of crashing.
    # Anchor the default to the repository, not the shell's current working
    # directory. This keeps the CRM embed working whether uvicorn is started
    # from backend/, the repository root, an IDE, or a process manager.
    FRONTEND_DIST_DIR: str = str(_PROJECT_ROOT / "frontend" / "dist")

    @property
    def cors_origins(self) -> list[str]:
        if self.CORS_ALLOWED_ORIGINS == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]

    def ensure_directories(self) -> None:
        for path in (self.CUSTOMER_DB_DIR, self.UPLOAD_DIR, self.EXPORT_DIR):
            Path(path).mkdir(parents=True, exist_ok=True)
        Path(self.CONTROL_DB_PATH).parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
