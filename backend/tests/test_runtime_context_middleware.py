from tests.conftest import VALID_HEADERS


def test_missing_runtime_headers_returns_400(client):
    resp = client.post("/api/v1/conversations", json={"title": "test"})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "missing_runtime_context"


def test_health_endpoint_exempt_from_runtime_context(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_valid_headers_allow_conversation_creation(client):
    resp = client.post("/api/v1/conversations", json={"title": "My first chat"}, headers=VALID_HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["title"] == "My first chat"
    assert body["customer_id"] == "demo-customer"


def test_invalid_allowed_tables_json_falls_back_to_csv_parsing(client):
    headers = dict(VALID_HEADERS)
    headers["X-QueryMate-Allowed-Tables"] = "customers,invoices"
    resp = client.post("/api/v1/conversations", json={"title": "csv scope"}, headers=headers)
    assert resp.status_code == 200
