"""
Seeds a demo customer SQLite database ("demo-customer") from the template and
inserts sample rows so the service is immediately testable end-to-end.

Run:  cd backend && python -m scripts.seed_demo_data
"""
from app.db.customer_db import get_customer_connection, initialize_customer_db

DEMO_CUSTOMER_ID = "demo-customer"


def run() -> None:
    initialize_customer_db(DEMO_CUSTOMER_ID)
    conn = get_customer_connection(DEMO_CUSTOMER_ID)
    try:
        cur = conn.execute("SELECT COUNT(*) FROM customers")
        if cur.fetchone()[0] > 0:
            print("Demo data already present, skipping seed.")
            return

        conn.executescript(
            """
            INSERT INTO customers (name, email, region) VALUES
                ('Acme Retail Group', 'ap@acmeretail.example', 'North America'),
                ('Blue Harbor Logistics', 'billing@blueharbor.example', 'EMEA'),
                ('Sunrise Health Clinics', 'finance@sunrisehealth.example', 'APAC');

            INSERT INTO products (sku, name, unit_price, category) VALUES
                ('SKU-1001', 'Standard Widget', 19.99, 'Hardware'),
                ('SKU-1002', 'Pro Widget', 49.99, 'Hardware'),
                ('SKU-2001', 'Support Plan - Basic', 99.00, 'Services'),
                ('SKU-2002', 'Support Plan - Premium', 249.00, 'Services');

            INSERT INTO invoices (customer_id, invoice_number, status, issued_date, due_date, total_amount) VALUES
                (1, 'INV-0001', 'paid', '2026-05-01', '2026-05-31', 519.87),
                (1, 'INV-0002', 'overdue', '2026-06-01', '2026-06-30', 99.00),
                (2, 'INV-0003', 'paid', '2026-06-10', '2026-07-10', 498.00),
                (3, 'INV-0004', 'draft', '2026-07-15', '2026-08-14', 249.00);

            INSERT INTO invoice_line_items (invoice_id, product_id, quantity, unit_price, line_total) VALUES
                (1, 1, 10, 19.99, 199.90),
                (1, 2, 6, 49.99, 299.94),
                (1, 3, 1, 99.00, 99.00),
                (2, 3, 1, 99.00, 99.00),
                (3, 4, 2, 249.00, 498.00),
                (4, 4, 1, 249.00, 249.00);

            INSERT INTO deal_stages (name, sort_order, is_won, is_lost) VALUES
                ('Prospecting', 1, 0, 0),
                ('Qualification', 2, 0, 0),
                ('Proposal', 3, 0, 0),
                ('Negotiation', 4, 0, 0),
                ('Closed Won', 5, 1, 0),
                ('Closed Lost', 6, 0, 1);

            INSERT INTO contacts (customer_id, first_name, last_name, email, phone, job_title) VALUES
                (1, 'Dana', 'Whitfield', 'dana.whitfield@acmeretail.example', '+1-555-0101', 'VP of Operations'),
                (1, 'Marcus', 'Lee', 'marcus.lee@acmeretail.example', '+1-555-0102', 'Procurement Manager'),
                (2, 'Priya', 'Nandakumar', 'priya.n@blueharbor.example', '+44-20-5550-0110', 'Head of Logistics'),
                (3, 'Elena', 'Vasquez', 'elena.vasquez@sunrisehealth.example', '+61-2-5550-0199', 'Practice Director');

            INSERT INTO deals (customer_id, contact_id, name, stage_id, amount, expected_close_date, closed_at) VALUES
                (1, 1, 'Acme Retail - Premium Support Renewal', 5, 3000.00, '2026-06-15', '2026-06-14'),
                (1, 2, 'Acme Retail - Q3 Widget Expansion', 3, 8500.00, '2026-08-30', NULL),
                (2, 3, 'Blue Harbor - Logistics Platform Upsell', 4, 12000.00, '2026-08-15', NULL),
                (3, 4, 'Sunrise Health - Initial Support Contract', 2, 4500.00, '2026-09-01', NULL),
                (3, 4, 'Sunrise Health - Legacy Trial (lost)', 6, 1500.00, '2026-05-20', '2026-05-18');

            INSERT INTO activities (customer_id, contact_id, deal_id, activity_type, subject, notes, activity_date) VALUES
                (1, 1, 1, 'call', 'Renewal confirmation call', 'Dana confirmed renewal at current terms.', '2026-06-10'),
                (1, 2, 2, 'email', 'Sent Q3 expansion proposal', 'Awaiting feedback on pricing tiers.', '2026-07-20'),
                (2, 3, 3, 'meeting', 'Upsell discovery meeting', 'Priya interested in multi-region rollout.', '2026-07-22'),
                (3, 4, 4, 'call', 'Intro call with Sunrise Health', 'Elena wants a proposal by end of month.', '2026-07-28'),
                (3, 4, 5, 'note', 'Lost trial follow-up', 'Budget frozen for this fiscal year; revisit in Q1.', '2026-05-19');
            """
        )
        conn.commit()
        print(f"Seeded demo data for customer '{DEMO_CUSTOMER_ID}'.")
    finally:
        conn.close()


if __name__ == "__main__":
    run()
