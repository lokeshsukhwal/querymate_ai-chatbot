"""
Demo CRM host -- see docs/CRM_DEMO.md.

This is the "pretend host platform" for local testing: a small, real-login web app
that, once you're signed in, embeds the QueryMate widget exactly the way a
real host platform would -- setting `window.QueryMateEmbedConfig` server-side
from YOUR actual session, not from a URL param or a client-editable setup
screen. It's how you verify "does the chatbot actually respond according to
who's logged in" end-to-end, matching the JD's real integration model.

Deliberately not mounted under /api/v1 and exempted from
RuntimeContextMiddleware (see app/main.py) -- it's a browser-facing,
cookie-authenticated surface, not a host-to-service API call.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi import APIRouter, Cookie, Depends, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.control_db import get_control_session
from app.db.customer_db import customer_db_exists, get_customer_connection
from app.repositories.crm_user_repository import CrmUserRepository
from app.services.crm_auth_service import create_session_cookie, read_session_cookie, verify_password
from app.services.llm_provider_factory import SUPPORTED_ENGINES

router = APIRouter(prefix="/crm", tags=["crm-demo"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[2] / "templates"))

COOKIE_NAME = "querymate_crm_session"
_SAFE_IDENTIFIER = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
_WIDGET_ASSETS = {
    "querymate-widget.js": "application/javascript",
    "querymate-widget.css": "text/css",
    "querymate-widget.js.map": "application/json",
}


def _get_crm_user_repo(session: Session = Depends(get_control_session)) -> CrmUserRepository:
    return CrmUserRepository(session)


def _current_crm_user(
    crm_repo: CrmUserRepository,
    session_cookie: str | None,
):
    crm_user_id = read_session_cookie(session_cookie)
    if not crm_user_id:
        return None
    return crm_repo.get_by_id(crm_user_id)


@router.get("/widget-assets/{asset_name}", include_in_schema=False)
def widget_asset(asset_name: str):
    """Serve the current widget build even when it was built after startup.

    The dashboard checks for the bundle on every request. Registering a
    ``StaticFiles`` mount only when the backend process starts made those two
    decisions disagree: a later ``npm run build`` made the dashboard show the
    launcher, but the already-running backend still returned 404 for its JS,
    leaving a completely white chat panel. Keep this route deliberately
    constrained to the three known build artifacts (no arbitrary file access).
    """
    media_type = _WIDGET_ASSETS.get(asset_name)
    if media_type is None:
        raise HTTPException(status_code=404, detail="Widget asset not found")

    asset_path = Path(get_settings().FRONTEND_DIST_DIR, "assets", asset_name)
    if not asset_path.is_file():
        raise HTTPException(status_code=404, detail="Widget has not been built yet")
    return FileResponse(asset_path, media_type=media_type)


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, error: str | None = None):
    return templates.TemplateResponse(request, "crm_login.html", {"error": error})


@router.post("/login")
def login_submit(
    username: str = Form(...),
    password: str = Form(...),
    crm_repo: CrmUserRepository = Depends(_get_crm_user_repo),
):
    user = crm_repo.get_by_username(username.strip())
    if not user or not verify_password(password, user.password_hash):
        return RedirectResponse(url="/crm/login?error=Invalid+username+or+password", status_code=303)

    response = RedirectResponse(url="/crm/dashboard", status_code=303)
    response.set_cookie(
        COOKIE_NAME,
        create_session_cookie(user.id),
        httponly=True,
        samesite="lax",
        max_age=get_settings().CRM_SESSION_MAX_AGE_SECONDS,
    )
    return response


@router.get("/logout")
def logout():
    response = RedirectResponse(url="/crm/login", status_code=303)
    response.delete_cookie(COOKIE_NAME)
    return response


@router.get("/settings", response_class=HTMLResponse)
def settings_form(
    request: Request,
    saved: str | None = None,
    error: str | None = None,
    crm_repo: CrmUserRepository = Depends(_get_crm_user_repo),
    querymate_crm_session: str | None = Cookie(default=None),
):
    user = _current_crm_user(crm_repo, querymate_crm_session)
    if not user:
        return RedirectResponse(url="/crm/login", status_code=303)

    return templates.TemplateResponse(
        request,
        "crm_settings.html",
        {
            "user": user,
            "engines": sorted(SUPPORTED_ENGINES - {"mock"}) + ["mock"],
            "saved": saved,
            "error": error,
        },
    )


@router.post("/settings")
def settings_submit(
    ai_engine: str = Form(...),
    ai_model: str = Form(...),
    ai_api_key: str = Form(""),
    crm_repo: CrmUserRepository = Depends(_get_crm_user_repo),
    querymate_crm_session: str | None = Cookie(default=None),
):
    user = _current_crm_user(crm_repo, querymate_crm_session)
    if not user:
        return RedirectResponse(url="/crm/login", status_code=303)

    ai_engine = ai_engine.strip().lower()
    ai_model = ai_model.strip()
    if ai_engine not in SUPPORTED_ENGINES:
        return RedirectResponse(
            url=f"/crm/settings?error=Unknown+AI+engine+%27{ai_engine}%27", status_code=303
        )
    if ai_engine == "mock" and ai_api_key.strip():
        return RedirectResponse(
            url="/crm/settings?error=An+API+key+was+entered+but+the+Mock+provider+is+selected.+Select+Groq+to+use+a+Groq+key",
            status_code=303,
        )
    if ai_engine != "mock" and not ai_model:
        return RedirectResponse(url="/crm/settings?error=Model+name+is+required", status_code=303)

    crm_repo.update_ai_settings(
        user,
        ai_engine=ai_engine,
        ai_model=ai_model or "mock-model",
        ai_api_key=ai_api_key.strip() or None,
    )
    return RedirectResponse(url="/crm/settings?saved=1", status_code=303)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    crm_repo: CrmUserRepository = Depends(_get_crm_user_repo),
    querymate_crm_session: str | None = Cookie(default=None),
):
    user = _current_crm_user(crm_repo, querymate_crm_session)
    if not user:
        return RedirectResponse(url="/crm/login", status_code=303)

    settings = get_settings()

    preview_tables = []
    if customer_db_exists(user.customer_id):
        conn = get_customer_connection(user.customer_id)
        try:
            existing = {
                row[0].lower()
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            for table in user.allowed_tables:
                if table not in existing or not _SAFE_IDENTIFIER.match(table):
                    continue
                cur = conn.execute(f"SELECT * FROM '{table}' LIMIT 5")
                cols = [d[0] for d in cur.description]
                rows = [dict(zip(cols, row)) for row in cur.fetchall()]
                preview_tables.append({"name": table, "columns": cols, "rows": rows})
        finally:
            conn.close()

    # This is exactly what a real host page would set before loading the
    # widget bundle -- built here from the CRM's own trusted session, never
    # from anything the browser/user supplied directly. aiEngine/aiModel/
    # apiKey come from THIS account's own settings (see /crm/settings), not
    # a hardcoded value -- a real host platform picks the provider per
    # signed-in account/tenant, it doesn't force everyone onto one engine.
    embed_config = {
        "customerId": user.customer_id,
        "userId": user.user_id,
        "sessionToken": f"crm-session-{user.id}",
        "aiEngine": user.ai_engine,
        "aiModel": user.ai_model,
        "apiKey": user.ai_api_key,
        "allowedTables": user.allowed_tables,
        "apiBaseUrl": "/api/v1",
        # Opt-in extension point read by ChatWidget.jsx: when a host supplies
        # this, the widget shows an "AI settings" link in its own header
        # instead of forcing you back out to a separate host page to change
        # providers. Real host platforms simply omit this field and get the
        # original behavior (no in-widget settings control at all).
        "settingsUrl": "/crm/settings",
    }

    widget_built = Path(settings.FRONTEND_DIST_DIR, "assets", "querymate-widget.js").exists()

    return templates.TemplateResponse(
        request,
        "crm_dashboard.html",
        {
            "user": user,
            "preview_tables": preview_tables,
            "embed_config_json": json.dumps(embed_config),
            "widget_built": widget_built,
        },
    )
