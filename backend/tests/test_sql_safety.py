import pytest

from app.core.exceptions import UnsafeSqlError
from app.services.sql_safety import validate_and_cap_select


def test_allows_simple_select_within_scope():
    sql = "SELECT id, name FROM customers"
    result = validate_and_cap_select(sql, allowed_tables=["customers"], max_rows=50)
    assert "SELECT" in result.upper()
    assert "LIMIT 50" in result.upper()


def test_rejects_non_select_statements():
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select("DELETE FROM customers", allowed_tables=["customers"], max_rows=50)


def test_rejects_ddl_statements():
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select("DROP TABLE customers", allowed_tables=["customers"], max_rows=50)


def test_rejects_tables_outside_allowed_scope():
    sql = "SELECT * FROM secret_salaries"
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select(sql, allowed_tables=["customers"], max_rows=50)


def test_rejects_join_with_disallowed_table():
    sql = "SELECT c.name, i.total_amount FROM customers c JOIN invoices i ON i.customer_id = c.id"
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select(sql, allowed_tables=["customers"], max_rows=50)


def test_allows_join_when_all_tables_permitted():
    sql = "SELECT c.name, i.total_amount FROM customers c JOIN invoices i ON i.customer_id = c.id"
    result = validate_and_cap_select(sql, allowed_tables=["customers", "invoices"], max_rows=50)
    assert result


def test_caps_existing_limit_that_exceeds_max():
    sql = "SELECT * FROM customers LIMIT 10000"
    result = validate_and_cap_select(sql, allowed_tables=["customers"], max_rows=25)
    assert "LIMIT 25" in result.upper()


def test_rejects_multiple_statements():
    sql = "SELECT * FROM customers; DROP TABLE customers;"
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select(sql, allowed_tables=["customers"], max_rows=50)


def test_rejects_empty_sql():
    with pytest.raises(UnsafeSqlError):
        validate_and_cap_select("   ", allowed_tables=["customers"], max_rows=50)
