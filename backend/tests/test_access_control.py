from app.db.control_db import SessionLocal, init_control_db
from app.repositories.access_control_repository import AccessControlRepository
from app.services.access_control_service import AccessControlService
from app.core.exceptions import IpBlockedError

import pytest


@pytest.fixture()
def repo():
    init_control_db()
    session = SessionLocal()
    yield AccessControlRepository(session)
    session.close()


def test_ip_allowed_when_no_allowlist_configured(repo):
    assert repo.is_ip_allowed("customer-x", "203.0.113.5") is True


def test_ip_denied_when_not_in_configured_allowlist(repo):
    repo.add_allowlist_entry("customer-y", "10.0.0.1")
    assert repo.is_ip_allowed("customer-y", "203.0.113.5") is False
    assert repo.is_ip_allowed("customer-y", "10.0.0.1") is True


def test_ip_auto_blocks_after_repeated_failures(repo):
    service = AccessControlService(repo)
    repo.add_allowlist_entry("customer-z", "10.0.0.1")

    for _ in range(10):
        try:
            service.enforce_ip_policy("customer-z", "203.0.113.99")
        except IpBlockedError:
            pass

    assert repo.is_ip_blocked("203.0.113.99") is True
    with pytest.raises(IpBlockedError):
        service.enforce_ip_policy("customer-z", "203.0.113.99")
