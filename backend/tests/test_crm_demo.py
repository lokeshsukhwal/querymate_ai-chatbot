"""
Demo CRM host (see docs/CRM_DEMO.md) -- login, session cookie, dashboard
scoping, and logout. This is the "pretend host platform" surface added so a real
username/password login can drive the chatbot embed, instead of URL params
or the client-editable setup screen.
"""
from app.core.config import get_settings
from app.db.customer_db import get_customer_connection, initialize_customer_db
from app.repositories.crm_user_repository import CrmUserRepository
from app.services.crm_auth_service import hash_password


def _stub_widget_built(monkeypatch, tmp_path):
    """The dashboard only embeds window.QueryMateEmbedConfig when the widget
    is actually built (see FRONTEND_DIST_DIR / widget_built in api/crm/router.py)
    -- a bare backend checkout/test run has no `frontend/dist`. Point
    FRONTEND_DIST_DIR at a throwaway directory with a stub asset instead of
    requiring a real `npm run build` just to assert on the embed config JSON.
    get_settings() is process-wide (@lru_cache) so this patches the live
    settings singleton; monkeypatch restores it automatically after the test.
    """
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir(parents=True)
    (assets_dir / "querymate-widget.js").write_text("/* stub */")
    monkeypatch.setattr(get_settings(), "FRONTEND_DIST_DIR", str(tmp_path))


def _seed_crm_customer_data(customer_id: str):
    initialize_customer_db(customer_id)
    conn = get_customer_connection(customer_id)
    try:
        conn.executescript(
            """
            INSERT INTO customers (name, email, region) VALUES ('Test Co', 't@example.com', 'NA');
            INSERT INTO invoices (customer_id, invoice_number, status, total_amount) VALUES
                (1, 'INV-1', 'overdue', 42.50);
            INSERT INTO contacts (customer_id, first_name, last_name) VALUES (1, 'Dana', 'Whitfield');
            """
        )
        conn.commit()
    finally:
        conn.close()


def _create_crm_user(client, *, username, password, display_name, customer_id, user_id, allowed_tables):
    from app.db.control_db import SessionLocal

    session = SessionLocal()
    try:
        repo = CrmUserRepository(session)
        repo.create(
            username=username,
            password_hash=hash_password(password),
            display_name=display_name,
            customer_id=customer_id,
            user_id=user_id,
            allowed_tables=allowed_tables,
        )
    finally:
        session.close()


def test_login_page_loads(client):
    resp = client.get("/crm/login")
    assert resp.status_code == 200
    assert "Sign in" in resp.text


def test_widget_asset_built_after_app_start_is_served(client, monkeypatch, tmp_path):
    """A frontend build must become available without restarting uvicorn."""
    monkeypatch.setattr(get_settings(), "FRONTEND_DIST_DIR", str(tmp_path))
    assert client.get("/crm/widget-assets/querymate-widget.js").status_code == 404

    assets_dir = tmp_path / "assets"
    assets_dir.mkdir(parents=True)
    (assets_dir / "querymate-widget.js").write_text("console.log('widget ready')")

    response = client.get("/crm/widget-assets/querymate-widget.js")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/javascript")
    assert "widget ready" in response.text


def test_widget_asset_route_rejects_unknown_files(client, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "FRONTEND_DIST_DIR", str(tmp_path))
    assert client.get("/crm/widget-assets/secret.txt").status_code == 404


def test_wrong_password_redirects_with_error(client):
    _seed_crm_customer_data("crm-test-1")
    _create_crm_user(
        client, username="wronguser1", password="correct-pw", display_name="Test User",
        customer_id="crm-test-1", user_id="u1", allowed_tables=["customers", "invoices"],
    )
    resp = client.post(
        "/crm/login", data={"username": "wronguser1", "password": "not-the-password"}, follow_redirects=False
    )
    assert resp.status_code == 303
    assert "/crm/login" in resp.headers["location"]
    assert "error" in resp.headers["location"]


def test_unknown_username_redirects_with_error(client):
    resp = client.post(
        "/crm/login", data={"username": "does-not-exist", "password": "whatever"}, follow_redirects=False
    )
    assert resp.status_code == 303
    assert "error" in resp.headers["location"]


def test_successful_login_sets_cookie_and_redirects_to_dashboard(client):
    _seed_crm_customer_data("crm-test-2")
    _create_crm_user(
        client, username="gooduser1", password="correct-pw", display_name="Good User",
        customer_id="crm-test-2", user_id="u2", allowed_tables=["customers", "invoices"],
    )
    resp = client.post(
        "/crm/login", data={"username": "gooduser1", "password": "correct-pw"}, follow_redirects=False
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/crm/dashboard"
    assert resp.cookies.get("querymate_crm_session")


def test_dashboard_requires_login(client):
    resp = client.get("/crm/dashboard", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/crm/login"


def test_dashboard_shows_only_this_users_scoped_tables(client):
    _seed_crm_customer_data("crm-test-3")
    _create_crm_user(
        client, username="carol-like", password="carol-pw", display_name="Carol Reyes",
        customer_id="crm-test-3", user_id="carol", allowed_tables=["customers", "invoices"],
    )
    client.post("/crm/login", data={"username": "carol-like", "password": "carol-pw"}, follow_redirects=False)
    # TestClient persists the Set-Cookie from the login response automatically.
    dashboard = client.get("/crm/dashboard")
    assert dashboard.status_code == 200
    assert "Carol Reyes" in dashboard.text
    assert "invoices" in dashboard.text.lower()
    # "contacts" is NOT in this user's allowed_tables -- must not appear as a
    # preview panel even though the customer DB does have a contacts table.
    assert "<h2>contacts</h2>" not in dashboard.text.lower()


def test_logout_clears_session(client):
    _seed_crm_customer_data("crm-test-4")
    _create_crm_user(
        client, username="logout-user", password="pw123456", display_name="Logout Test",
        customer_id="crm-test-4", user_id="u4", allowed_tables=["customers"],
    )
    client.post("/crm/login", data={"username": "logout-user", "password": "pw123456"}, follow_redirects=False)
    assert client.get("/crm/dashboard").status_code == 200

    logout = client.get("/crm/logout", follow_redirects=False)
    assert logout.status_code == 303
    assert logout.headers["location"] == "/crm/login"


def test_dashboard_defaults_new_accounts_to_mock_provider(client, monkeypatch, tmp_path):
    """Backward-compat check: an account that has never visited /crm/settings
    must still get the zero-cost mock provider (matching every seeded demo
    account and every account created before this feature existed), not an
    empty/broken engine."""
    _stub_widget_built(monkeypatch, tmp_path)
    _seed_crm_customer_data("crm-test-6")
    _create_crm_user(
        client, username="default-engine-user", password="pw123456", display_name="Default Engine",
        customer_id="crm-test-6", user_id="u6", allowed_tables=["customers"],
    )
    client.post("/crm/login", data={"username": "default-engine-user", "password": "pw123456"}, follow_redirects=False)
    dashboard = client.get("/crm/dashboard")
    assert '"aiEngine": "mock"' in dashboard.text
    assert '"apiKey": "mock-key"' in dashboard.text
    # The widget's own "AI settings" link (ChatWidget.jsx) is opt-in via this
    # field -- the CRM dashboard must always supply it so a signed-in user
    # can reach /crm/settings from inside the chat panel itself, not only
    # from the host page's own header link.
    assert '"settingsUrl": "/crm/settings"' in dashboard.text


def test_settings_page_requires_login(client):
    resp = client.get("/crm/settings", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/crm/login"

    resp = client.post(
        "/crm/settings", data={"ai_engine": "openai", "ai_model": "gpt-4o-mini", "ai_api_key": "sk-test"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/crm/login"


def test_settings_update_flows_into_dashboard_embed_config(client, monkeypatch, tmp_path):
    """The actual bug this feature fixes: the dashboard's embed config must
    reflect this account's configured provider/model/key, not a hardcoded
    mock -- otherwise a real API key never actually gets used."""
    _stub_widget_built(monkeypatch, tmp_path)
    _seed_crm_customer_data("crm-test-7")
    _create_crm_user(
        client, username="gemini-user", password="pw123456", display_name="Gemini User",
        customer_id="crm-test-7", user_id="u7", allowed_tables=["customers"],
    )
    client.post("/crm/login", data={"username": "gemini-user", "password": "pw123456"}, follow_redirects=False)

    resp = client.post(
        "/crm/settings",
        data={"ai_engine": "gemini", "ai_model": "gemini-2.5-flash", "ai_api_key": "AIzaTestKey123"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/crm/settings?saved=1"

    dashboard = client.get("/crm/dashboard")
    assert '"aiEngine": "gemini"' in dashboard.text
    assert '"aiModel": "gemini-2.5-flash"' in dashboard.text
    assert '"apiKey": "AIzaTestKey123"' in dashboard.text


def test_settings_blank_api_key_keeps_the_previously_saved_key(client, monkeypatch, tmp_path):
    """The settings form never redisplays a saved key (see crm_settings.html),
    so a blank submission must mean "keep it", not "erase it" -- otherwise
    just changing the model name would silently wipe out a working key."""
    _stub_widget_built(monkeypatch, tmp_path)
    _seed_crm_customer_data("crm-test-8")
    _create_crm_user(
        client, username="keep-key-user", password="pw123456", display_name="Keep Key",
        customer_id="crm-test-8", user_id="u8", allowed_tables=["customers"],
    )
    client.post("/crm/login", data={"username": "keep-key-user", "password": "pw123456"}, follow_redirects=False)

    client.post(
        "/crm/settings",
        data={"ai_engine": "openai", "ai_model": "gpt-4o-mini", "ai_api_key": "sk-original-key"},
        follow_redirects=False,
    )
    # Second save: change the model, leave the key field blank.
    client.post(
        "/crm/settings",
        data={"ai_engine": "openai", "ai_model": "gpt-4o", "ai_api_key": ""},
        follow_redirects=False,
    )

    dashboard = client.get("/crm/dashboard")
    assert '"aiModel": "gpt-4o"' in dashboard.text
    assert '"apiKey": "sk-original-key"' in dashboard.text


def test_settings_rejects_unknown_engine(client, monkeypatch, tmp_path):
    _stub_widget_built(monkeypatch, tmp_path)
    _seed_crm_customer_data("crm-test-9")
    _create_crm_user(
        client, username="bad-engine-user", password="pw123456", display_name="Bad Engine",
        customer_id="crm-test-9", user_id="u9", allowed_tables=["customers"],
    )
    client.post("/crm/login", data={"username": "bad-engine-user", "password": "pw123456"}, follow_redirects=False)

    resp = client.post(
        "/crm/settings",
        data={"ai_engine": "not-a-real-engine", "ai_model": "whatever", "ai_api_key": ""},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert "/crm/settings" in resp.headers["location"]
    assert "error" in resp.headers["location"]

    # Rejected update must not have overwritten the account's actual engine.
    dashboard = client.get("/crm/dashboard")
    assert '"aiEngine": "mock"' in dashboard.text


def test_settings_rejects_api_key_when_mock_is_selected(client, monkeypatch, tmp_path):
    _stub_widget_built(monkeypatch, tmp_path)
    _seed_crm_customer_data("crm-test-mock-key")
    _create_crm_user(
        client, username="mock-key-user", password="pw123456", display_name="Mock Key User",
        customer_id="crm-test-mock-key", user_id="mock-key", allowed_tables=["customers"],
    )
    client.post(
        "/crm/login",
        data={"username": "mock-key-user", "password": "pw123456"},
        follow_redirects=False,
    )

    response = client.post(
        "/crm/settings",
        data={"ai_engine": "mock", "ai_model": "groq-model", "ai_api_key": "gsk-test"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert "Mock+provider+is+selected" in response.headers["location"]
    dashboard = client.get("/crm/dashboard")
    assert '"aiEngine": "mock"' in dashboard.text
    assert '"aiModel": "mock-model"' in dashboard.text


def test_two_crm_users_same_tenant_get_independent_sessions(client):
    """Mirrors the real request: log in as two different end-users at the
    same company and confirm each dashboard reflects its own identity, not
    the other's -- the CRM-login equivalent of test_per_user_isolation.py.

    Uses two separate TestClient instances (each with its own cookie jar) --
    a single shared client would overwrite its one cookie jar entry on the
    second login, which is a test-harness artifact, not something that can
    happen in a real browser (two people never share one cookie jar)."""
    from fastapi.testclient import TestClient

    from app.main import app

    _seed_crm_customer_data("crm-test-5")
    _create_crm_user(
        client, username="alice-like", password="alice-pw", display_name="Alice Chen",
        customer_id="crm-test-5", user_id="alice", allowed_tables=["customers", "invoices"],
    )
    _create_crm_user(
        client, username="bob-like", password="bob-pw", display_name="Bob Nakamura",
        customer_id="crm-test-5", user_id="bob", allowed_tables=["customers", "invoices"],
    )

    client_a = TestClient(app)
    client_b = TestClient(app)

    login_a = client_a.post("/crm/login", data={"username": "alice-like", "password": "alice-pw"}, follow_redirects=False)
    login_b = client_b.post("/crm/login", data={"username": "bob-like", "password": "bob-pw"}, follow_redirects=False)
    assert login_a.cookies.get("querymate_crm_session") != login_b.cookies.get("querymate_crm_session")

    dash_a = client_a.get("/crm/dashboard")
    dash_b = client_b.get("/crm/dashboard")
    assert "Alice Chen" in dash_a.text and "Bob Nakamura" not in dash_a.text
    assert "Bob Nakamura" in dash_b.text and "Alice Chen" not in dash_b.text
