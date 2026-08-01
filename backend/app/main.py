"""
Application entrypoint.

Wires together: CORS, the runtime-context trust middleware, the versioned
API router, and centralized exception handling. Kept intentionally small --
all real logic lives in app/services and app/api.
"""
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Force correct MIME types for the widget bundle regardless of the host OS's
# system mime database. `mimetypes.guess_type()` (which Starlette's
# StaticFiles uses under the hood) falls back to whatever mapping the local
# machine happens to have -- on some Windows installs, ".js" is registered
# as "text/plain" by unrelated software. A browser refuses to execute a
# `<script type="module">` served with a non-JavaScript MIME type (it fails
# silently in the Network tab with no visible page error), which looks
# exactly like "the chat popup opens but stays completely blank." Calling
# `init()` first forces the system tables to load, then `add_type()`
# overwrites the two entries this app actually serves so they're correct
# everywhere the backend runs.
mimetypes.init()
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

from app.api.crm.router import router as crm_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError, app_error_handler, unhandled_error_handler
from app.core.logging import configure_logging, logger
from app.db.control_db import init_control_db
from app.db.customer_db import customer_db_exists
from app.middleware.runtime_context import RuntimeContextMiddleware

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_control_db()

    if settings.AUTO_SEED_DEMO_DATA and not customer_db_exists("demo-customer"):
        # Convenience path for hosting a public demo where there's no shell
        # access to run `python -m scripts.seed_demo_data` manually. Never
        # runs against a real host-platform deployment unless explicitly opted in.
        logger.info("AUTO_SEED_DEMO_DATA is enabled; seeding demo-customer...")
        from scripts.seed_demo_data import run as seed_demo_data

        seed_demo_data()

        logger.info("Seeding demo CRM login accounts (alice/bob/carol)...")
        from scripts.seed_crm_users import run as seed_crm_users

        seed_crm_users()

    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Embedded, self-hosted AI querying & reporting service for a host platform.",
    version="1.0.0",
    lifespan=lifespan,
)

# Starlette wraps middleware so the LAST one added is OUTERMOST (runs first
# on the way in). RuntimeContextMiddleware is added first so CORSMiddleware
# wraps around it and gets first look at every request -- this lets CORS
# short-circuit preflight OPTIONS requests before our trust-boundary checks
# ever run (see the belt-and-suspenders OPTIONS bypass in the middleware
# itself too).
app.add_middleware(RuntimeContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)

app.include_router(api_router, prefix="/api/v1")
app.include_router(crm_router)


@app.get("/")
def root():
    return {"service": settings.APP_NAME, "status": "running"}


@app.get("/health")
def health():
    return {"status": "ok"}
