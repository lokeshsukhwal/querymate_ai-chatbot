"""
Per-user conversation isolation.

The JD's trust model has the host platform pass a `customer_id` (tenant) AND a
`user_id` (the individual end-user within that tenant) on every request.
A conversation belongs to one specific end-user, not to the tenant as a
whole -- two different people who both work at the same customer must
never be able to read, continue, or delete each other's conversations,
even if one of them learns (or guesses) the other's conversation id.

This covers a real bug found during manual testing: ConversationRepository
originally scoped `get` / `soft_delete` / `bulk_soft_delete` by customer_id
only, so any user_id under the same customer_id could see and manipulate
any other user's conversations.
"""


def _headers(customer_id: str, user_id: str) -> dict:
    return {
        "X-QueryMate-Customer-Id": customer_id,
        "X-QueryMate-Session-Token": "trusted-session-token",
        "X-QueryMate-User-Id": user_id,
        "X-QueryMate-AI-Engine": "mock",
        "X-QueryMate-AI-Model": "mock-model",
        "X-QueryMate-API-Key": "mock-key",
        "X-QueryMate-Allowed-Tables": '["customers", "invoices"]',
    }


def _seed(customer_id: str):
    from app.db.customer_db import get_customer_connection, initialize_customer_db

    initialize_customer_db(customer_id)
    conn = get_customer_connection(customer_id)
    try:
        conn.executescript(
            """
            INSERT INTO customers (name, email, region) VALUES ('Test Co', 't@example.com', 'NA');
            INSERT INTO invoices (customer_id, invoice_number, status, total_amount) VALUES
                (1, 'INV-1', 'overdue', 42.50);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _create_conversation(client, customer_id: str, user_id: str) -> str:
    resp = client.post(
        "/api/v1/chat",
        json={"conversation_id": None, "message": "List customers", "attachment_ids": []},
        headers=_headers(customer_id, user_id),
    )
    assert resp.status_code == 200
    return resp.json()["conversation_id"]


def test_user_cannot_get_another_users_conversation(client):
    customer_id = "isolation-customer-1"
    _seed(customer_id)
    conv_id = _create_conversation(client, customer_id, "user-a")

    # user-a can read it back fine.
    own = client.get(f"/api/v1/conversations/{conv_id}", headers=_headers(customer_id, "user-a"))
    assert own.status_code == 200

    # user-b, same customer, must NOT be able to read user-a's conversation.
    other = client.get(f"/api/v1/conversations/{conv_id}", headers=_headers(customer_id, "user-b"))
    assert other.status_code == 404

    # It also must not show up in user-b's conversation list.
    listing = client.get("/api/v1/conversations", headers=_headers(customer_id, "user-b"))
    assert conv_id not in [c["id"] for c in listing.json()]


def test_user_cannot_delete_another_users_conversation(client):
    customer_id = "isolation-customer-2"
    _seed(customer_id)
    conv_id = _create_conversation(client, customer_id, "user-a")

    resp = client.delete(f"/api/v1/conversations/{conv_id}", headers=_headers(customer_id, "user-b"))
    assert resp.status_code == 404

    # Conversation must still exist and be readable by its actual owner.
    still_there = client.get(f"/api/v1/conversations/{conv_id}", headers=_headers(customer_id, "user-a"))
    assert still_there.status_code == 200


def test_bulk_delete_excludes_other_users_conversations(client):
    customer_id = "isolation-customer-3"
    _seed(customer_id)
    a_conv = _create_conversation(client, customer_id, "user-a")
    b_conv = _create_conversation(client, customer_id, "user-b")

    resp = client.post(
        "/api/v1/conversations/bulk-delete",
        json={"conversation_ids": [a_conv, b_conv]},
        headers=_headers(customer_id, "user-b"),
    )
    assert resp.status_code == 200
    # Only user-b's own conversation should have been deleted.
    assert resp.json()["deleted_count"] == 1

    a_still_there = client.get(f"/api/v1/conversations/{a_conv}", headers=_headers(customer_id, "user-a"))
    assert a_still_there.status_code == 200

    b_gone = client.get(f"/api/v1/conversations/{b_conv}", headers=_headers(customer_id, "user-b"))
    assert b_gone.status_code == 404


def test_cross_user_chat_continuation_creates_new_conversation_instead_of_hijacking(client):
    customer_id = "isolation-customer-4"
    _seed(customer_id)
    a_conv = _create_conversation(client, customer_id, "user-a")

    # user-b tries to "continue" user-a's conversation id.
    resp = client.post(
        "/api/v1/chat",
        json={"conversation_id": a_conv, "message": "What invoices exist?", "attachment_ids": []},
        headers=_headers(customer_id, "user-b"),
    )
    assert resp.status_code == 200
    # A brand-new conversation must have been created for user-b instead of
    # silently appending to user-a's thread.
    assert resp.json()["conversation_id"] != a_conv

    # user-a's original conversation must be untouched (still just 2 messages).
    a_detail = client.get(f"/api/v1/conversations/{a_conv}", headers=_headers(customer_id, "user-a"))
    assert len(a_detail.json()["messages"]) == 2


def test_export_endpoint_is_also_scoped_by_user(client):
    customer_id = "isolation-customer-5"
    _seed(customer_id)
    conv_id = _create_conversation(client, customer_id, "user-a")

    resp = client.get(
        f"/api/v1/conversations/{conv_id}/export",
        params={"format": "pdf"},
        headers=_headers(customer_id, "user-b"),
    )
    assert resp.status_code == 404
