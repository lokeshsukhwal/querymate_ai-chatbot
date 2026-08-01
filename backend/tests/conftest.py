import os
import shutil
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="querymate_test_"))
os.environ["CONTROL_DB_PATH"] = str(TEST_DIR / "control.db")
os.environ["CUSTOMER_DB_DIR"] = str(TEST_DIR / "customer_dbs")
os.environ["UPLOAD_DIR"] = str(TEST_DIR / "uploads")
os.environ["EXPORT_DIR"] = str(TEST_DIR / "exports")
os.environ["ENFORCE_REQUEST_SIGNATURE"] = "false"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_dir():
    yield
    shutil.rmtree(TEST_DIR, ignore_errors=True)


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from app.db.control_db import init_control_db
    from app.main import app

    init_control_db()
    return TestClient(app)


VALID_HEADERS = {
    "X-QueryMate-Customer-Id": "demo-customer",
    "X-QueryMate-Session-Token": "trusted-session-token",
    "X-QueryMate-User-Id": "user-42",
    "X-QueryMate-AI-Engine": "openai",
    "X-QueryMate-AI-Model": "gpt-4o-mini",
    "X-QueryMate-API-Key": "sk-test-not-a-real-key",
    "X-QueryMate-Allowed-Tables": '["customers", "invoices"]',
}
