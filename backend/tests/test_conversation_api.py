from tests.conftest import VALID_HEADERS


def test_new_conversation_then_list_then_get(client):
    create_resp = client.post("/api/v1/conversations", json={}, headers=VALID_HEADERS)
    assert create_resp.status_code == 200
    conv_id = create_resp.json()["id"]

    list_resp = client.get("/api/v1/conversations", headers=VALID_HEADERS)
    assert list_resp.status_code == 200
    assert any(c["id"] == conv_id for c in list_resp.json())

    get_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=VALID_HEADERS)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == conv_id
    assert get_resp.json()["messages"] == []


def test_get_nonexistent_conversation_returns_404(client):
    resp = client.get("/api/v1/conversations/does-not-exist", headers=VALID_HEADERS)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "conversation_not_found"


def test_delete_conversation(client):
    create_resp = client.post("/api/v1/conversations", json={}, headers=VALID_HEADERS)
    conv_id = create_resp.json()["id"]

    del_resp = client.delete(f"/api/v1/conversations/{conv_id}", headers=VALID_HEADERS)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    get_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=VALID_HEADERS)
    assert get_resp.status_code == 404


def test_bulk_delete_conversations(client):
    ids = []
    for _ in range(3):
        resp = client.post("/api/v1/conversations", json={}, headers=VALID_HEADERS)
        ids.append(resp.json()["id"])

    bulk_resp = client.post(
        "/api/v1/conversations/bulk-delete", json={"conversation_ids": ids}, headers=VALID_HEADERS
    )
    assert bulk_resp.status_code == 200
    assert bulk_resp.json()["deleted_count"] == 3

    list_resp = client.get("/api/v1/conversations", headers=VALID_HEADERS)
    remaining_ids = {c["id"] for c in list_resp.json()}
    assert remaining_ids.isdisjoint(set(ids))


def test_conversations_are_scoped_per_customer(client):
    other_headers = dict(VALID_HEADERS)
    other_headers["X-QueryMate-Customer-Id"] = "another-customer"

    resp_a = client.post("/api/v1/conversations", json={}, headers=VALID_HEADERS)
    conv_id = resp_a.json()["id"]

    resp_b = client.get(f"/api/v1/conversations/{conv_id}", headers=other_headers)
    assert resp_b.status_code == 404
