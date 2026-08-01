-- Base customer database template.
-- the host platform supplies the authoritative schema/template direction per the JD;
-- this file is a reasonable illustrative starting point (invoice/CRM style
-- business data) used for local development, demos, and tests. Replace with
-- the client-provided template at deployment time.

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    region TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    unit_price REAL NOT NULL,
    category TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    invoice_number TEXT UNIQUE NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    issued_date TEXT,
    due_date TEXT,
    total_amount REAL NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invoice_line_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price REAL NOT NULL,
    line_total REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_invoices_customer_id ON invoices(customer_id);
CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status);
CREATE INDEX IF NOT EXISTS idx_line_items_invoice_id ON invoice_line_items(invoice_id);

CREATE VIEW IF NOT EXISTS v_invoice_summary AS
SELECT
    i.id AS invoice_id,
    i.invoice_number,
    c.name AS customer_name,
    i.status,
    i.issued_date,
    i.due_date,
    i.total_amount
FROM invoices i
JOIN customers c ON c.id = i.customer_id;

-- ---------------------------------------------------------------------
-- CRM entities. "customers" above already plays the role of accounts/
-- companies; contacts, deals, and activities hang off it the way they
-- would in a real CRM (HubSpot/Salesforce-style), so natural-language
-- questions like "what deals are open for Acme?" or "who did we talk to
-- last week?" have real data to resolve against.
-- ---------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    job_title TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS deal_stages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    sort_order INTEGER NOT NULL,
    is_won INTEGER NOT NULL DEFAULT 0,
    is_lost INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS deals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    contact_id INTEGER REFERENCES contacts(id),
    name TEXT NOT NULL,
    stage_id INTEGER NOT NULL REFERENCES deal_stages(id),
    amount REAL NOT NULL DEFAULT 0,
    expected_close_date TEXT,
    closed_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    contact_id INTEGER REFERENCES contacts(id),
    deal_id INTEGER REFERENCES deals(id),
    activity_type TEXT NOT NULL, -- call | email | meeting | note
    subject TEXT NOT NULL,
    notes TEXT,
    activity_date TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_contacts_customer_id ON contacts(customer_id);
CREATE INDEX IF NOT EXISTS idx_deals_customer_id ON deals(customer_id);
CREATE INDEX IF NOT EXISTS idx_deals_stage_id ON deals(stage_id);
CREATE INDEX IF NOT EXISTS idx_activities_customer_id ON activities(customer_id);
CREATE INDEX IF NOT EXISTS idx_activities_deal_id ON activities(deal_id);

CREATE VIEW IF NOT EXISTS v_pipeline_summary AS
SELECT
    d.id AS deal_id,
    d.name AS deal_name,
    c.name AS customer_name,
    ct.first_name || ' ' || ct.last_name AS contact_name,
    ds.name AS stage,
    ds.is_won,
    ds.is_lost,
    d.amount,
    d.expected_close_date
FROM deals d
JOIN customers c ON c.id = d.customer_id
LEFT JOIN contacts ct ON ct.id = d.contact_id
JOIN deal_stages ds ON ds.id = d.stage_id;
