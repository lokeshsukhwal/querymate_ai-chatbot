# Database Design

Two categories of SQLite database, deliberately kept apart per the JD
("customer databases remain clean and focused on customer/business data
only"):

## 1. Central control database (`control.db`)

Operational-only: conversations/messages/attachments metadata, access logs,
IP allow/block lists. One file for the whole deployment.

```mermaid
erDiagram
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS {
        string id PK
        string customer_id
        string user_id
        string title
        datetime created_at
        datetime updated_at
        bool is_deleted
    }
    MESSAGES {
        string id PK
        string conversation_id FK
        string role
        text content
        text sql_used
        datetime created_at
    }
    ATTACHMENTS {
        string id PK
        string conversation_id FK
        string customer_id
        string filename
        string storage_path
        text extracted_text
        int page_count
        datetime created_at
    }
    ACCESS_LOGS {
        string id PK
        string customer_id
        string user_id
        string ip_address
        string path
        string method
        int status_code
        string outcome
        datetime created_at
    }
    IP_ALLOWLIST {
        string id PK
        string customer_id
        string ip_address_or_cidr
        datetime created_at
    }
    IP_BLOCKLIST {
        string id PK
        string ip_address
        string customer_id
        string reason
        datetime blocked_at
    }
    FAILED_ATTEMPTS {
        string id PK
        string ip_address
        datetime created_at
    }
    CONVERSATIONS ||--o{ ATTACHMENTS : "may reference"
```

Initialize with: `cd backend && python -m scripts.init_control_db`.

## 2. Customer databases (`customer_dbs/<customer_id>.db`)

One SQLite file per tenant, created from a host-supplied
template (`CUSTOMER_DB_TEMPLATE_PATH`). `backend/scripts/customer_db_template.sql`
ships an illustrative invoice/CRM-style template used for local dev and
tests -- **replace it with the client's authoritative schema at
deployment.**

```mermaid
erDiagram
    CUSTOMERS ||--o{ INVOICES : places
    INVOICES ||--o{ INVOICE_LINE_ITEMS : contains
    PRODUCTS ||--o{ INVOICE_LINE_ITEMS : "sold via"
    CUSTOMERS ||--o{ CONTACTS : employs
    CUSTOMERS ||--o{ DEALS : "has pipeline"
    CUSTOMERS ||--o{ ACTIVITIES : "has history"
    CONTACTS ||--o{ DEALS : "primary contact for"
    CONTACTS ||--o{ ACTIVITIES : "involved in"
    DEAL_STAGES ||--o{ DEALS : categorizes
    DEALS ||--o{ ACTIVITIES : "logged against"

    CUSTOMERS {
        int id PK
        string name
        string email
        string region
        text created_at
    }
    PRODUCTS {
        int id PK
        string sku
        string name
        real unit_price
        string category
    }
    INVOICES {
        int id PK
        int customer_id FK
        string invoice_number
        string status
        text issued_date
        text due_date
        real total_amount
        text created_at
    }
    INVOICE_LINE_ITEMS {
        int id PK
        int invoice_id FK
        int product_id FK
        int quantity
        real unit_price
        real line_total
    }
    CONTACTS {
        int id PK
        int customer_id FK
        string first_name
        string last_name
        string email
        string phone
        string job_title
        text created_at
    }
    DEAL_STAGES {
        int id PK
        string name
        int sort_order
        bool is_won
        bool is_lost
    }
    DEALS {
        int id PK
        int customer_id FK
        int contact_id FK
        string name
        int stage_id FK
        real amount
        text expected_close_date
        text closed_at
        text created_at
    }
    ACTIVITIES {
        int id PK
        int customer_id FK
        int contact_id FK
        int deal_id FK
        string activity_type
        string subject
        text notes
        text activity_date
        text created_at
    }
```

Indexes: `invoices(customer_id)`, `invoices(status)`,
`invoice_line_items(invoice_id)`, `contacts(customer_id)`,
`deals(customer_id)`, `deals(stage_id)`, `activities(customer_id)`,
`activities(deal_id)`. Convenience views: `v_invoice_summary` (invoices
joined to customers) and `v_pipeline_summary` (deals joined to customers,
contacts, and stages) for common reporting questions.

CRM entities (`contacts`, `deal_stages`, `deals`, `activities`) hang off
`customers` the way they would in a real CRM (HubSpot/Salesforce-style):
`customers` plays the role of accounts/companies, `contacts` are the people
who work there, and `deals` track pipeline stage/value with `activities`
(calls, emails, meetings, notes) logged against them.

The AI service only ever sees the subset of tables/views listed in
`X-QueryMate-Allowed-Tables` for a given request -- see
`app/services/schema_introspection_service.py` and `app/services/sql_safety.py`.

## Seeding demo data

```bash
cd backend
python -m scripts.seed_demo_data   # creates + seeds "demo-customer"
```

## Operational note: avoid network-mounted storage

SQLite requires real POSIX file locking. Point `CONTROL_DB_PATH` and
`CUSTOMER_DB_DIR` at local disk on the deployment host -- NFS/SMB/FUSE
mounts can produce `disk I/O error` under SQLite's locking model.
