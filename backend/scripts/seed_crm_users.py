"""
Seeds demo CRM login accounts (see docs/CRM_DEMO.md).

Run after seed_demo_data (needs "demo-customer" to exist so there's data to
show/query):  cd backend && python -m scripts.seed_crm_users

Three accounts, all demo-only passwords -- never reuse these:
  - alice / alice-demo-pw  -- demo-customer, full table access
  - bob   / bob-demo-pw    -- demo-customer too (same tenant as Alice, but a
                              DIFFERENT end-user) -- log in as each in two
                              browser sessions to see conversations stay
                              private per-user even under the same company.
  - carol / carol-demo-pw  -- demo-customer, but restricted to
                              customers/invoices only -- log in as Carol and
                              ask about deals/contacts to see the data-scope
                              restriction the JD requires (the chatbot must
                              refuse to use tables outside the session scope).
"""
from app.db.control_db import SessionLocal, init_control_db
from app.repositories.crm_user_repository import CrmUserRepository
from app.services.crm_auth_service import hash_password

FULL_TABLES = [
    "customers",
    "invoices",
    "invoice_line_items",
    "products",
    "contacts",
    "deal_stages",
    "deals",
    "activities",
]
RESTRICTED_TABLES = ["customers", "invoices", "invoice_line_items", "products"]

DEMO_USERS = [
    {
        "username": "alice",
        "password": "alice-demo-pw",
        "display_name": "Alice Chen",
        "customer_id": "demo-customer",
        "user_id": "alice",
        "allowed_tables": FULL_TABLES,
    },
    {
        "username": "bob",
        "password": "bob-demo-pw",
        "display_name": "Bob Nakamura",
        "customer_id": "demo-customer",
        "user_id": "bob",
        "allowed_tables": FULL_TABLES,
    },
    {
        "username": "carol",
        "password": "carol-demo-pw",
        "display_name": "Carol Reyes",
        "customer_id": "demo-customer",
        "user_id": "carol",
        "allowed_tables": RESTRICTED_TABLES,
    },
]


def run() -> None:
    init_control_db()
    session = SessionLocal()
    try:
        repo = CrmUserRepository(session)
        for spec in DEMO_USERS:
            if repo.get_by_username(spec["username"]):
                print(f"CRM user '{spec['username']}' already exists, skipping.")
                continue
            repo.create(
                username=spec["username"],
                password_hash=hash_password(spec["password"]),
                display_name=spec["display_name"],
                customer_id=spec["customer_id"],
                user_id=spec["user_id"],
                allowed_tables=spec["allowed_tables"],
            )
            print(f"Created CRM user '{spec['username']}'.")
    finally:
        session.close()


if __name__ == "__main__":
    run()
