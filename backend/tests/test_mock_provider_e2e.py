"""
End-to-end chat flow test using the zero-cost mock AI provider.

Unlike test_conversation_api.py (which only exercises conversation CRUD),
this hits the real /chat endpoint and drives the full pipeline -- schema
introspection, SQL generation, execution against a real seeded customer
SQLite DB, and answer synthesis -- with no external LLM call at all. This
is exactly what a developer without LLM API credits should run to verify
the core JD flow (natural-language question -> scoped SQL -> data-backed
answer) actually works.
"""
from app.db.customer_db import get_customer_connection, initialize_customer_db


def _mock_headers(customer_id: str) -> dict:
    return {
        "X-QueryMate-Customer-Id": customer_id,
        "X-QueryMate-Session-Token": "trusted-session-token",
        "X-QueryMate-User-Id": "user-1",
        "X-QueryMate-AI-Engine": "mock",
        "X-QueryMate-AI-Model": "mock-model",
        "X-QueryMate-API-Key": "mock-key",
        "X-QueryMate-Allowed-Tables": '["customers", "invoices"]',
    }


def _seed_mock_customer(customer_id: str):
    initialize_customer_db(customer_id)
    conn = get_customer_connection(customer_id)
    try:
        conn.executescript(
            """
            INSERT INTO customers (name, email, region) VALUES ('Test Co', 't@example.com', 'NA');
            INSERT INTO invoices (customer_id, invoice_number, status, total_amount) VALUES
                (1, 'INV-1', 'overdue', 42.50),
                (1, 'INV-2', 'paid', 100.00);
            """
        )
        conn.commit()
    finally:
        conn.close()


def test_chat_end_to_end_with_mock_provider_generates_sql_and_answer(client):
    customer_id = "mock-test-customer-1"
    _seed_mock_customer(customer_id)
    headers = _mock_headers(customer_id)

    resp = client.post(
        "/api/v1/chat",
        json={"conversation_id": None, "message": "What invoices do we have?", "attachment_ids": []},
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["conversation_id"]
    assert body["answer"]
    assert "[MOCK MODE]" in body["answer"]
    # The mock model should have picked a table within the allowed scope and
    # a real query should have executed against the real seeded DB.
    assert body["sql_used"] is not None
    assert "invoices" in body["sql_used"].lower() or "customers" in body["sql_used"].lower()
    assert body["row_count"] is not None and body["row_count"] >= 1


def test_chat_conversation_continues_across_turns_with_mock_provider(client):
    customer_id = "mock-test-customer-2"
    _seed_mock_customer(customer_id)
    headers = _mock_headers(customer_id)

    first = client.post(
        "/api/v1/chat",
        json={"conversation_id": None, "message": "List customers", "attachment_ids": []},
        headers=headers,
    )
    conv_id = first.json()["conversation_id"]

    second = client.post(
        "/api/v1/chat",
        json={"conversation_id": conv_id, "message": "And what about invoices?", "attachment_ids": []},
        headers=headers,
    )
    assert second.status_code == 200
    assert second.json()["conversation_id"] == conv_id

    history_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
    messages = history_resp.json()["messages"]
    # 2 user turns + 2 assistant turns
    assert len(messages) == 4
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_mock_sql_generation_reacts_to_question_intent(client):
    """Different questions must produce different SQL shapes, not the same
    'SELECT * ... LIMIT 5' every time -- this is what the JD calls
    'Controlled SQL Generation' based on the actual end-user question."""
    customer_id = "mock-test-customer-3"
    _seed_mock_customer(customer_id)
    headers = _mock_headers(customer_id)

    def ask(message: str) -> str:
        resp = client.post(
            "/api/v1/chat",
            json={"conversation_id": None, "message": message, "attachment_ids": []},
            headers=headers,
        )
        assert resp.status_code == 200
        return resp.json()["sql_used"]

    overdue_sql = ask("What are my top overdue invoices?")
    total_sql = ask("what about total invoice amount")
    count_sql = ask("how many invoices do we have?")

    assert "where" in overdue_sql.lower() and "overdue" in overdue_sql.lower()
    assert "sum(" in total_sql.lower()
    assert "count(" in count_sql.lower()
    # The three questions must not have collapsed into the same query.
    assert len({overdue_sql, total_sql, count_sql}) == 3
