"""
Access control orchestration: logging + IP allow/block enforcement.

Implements JD section 2.3 (Central Control, Logging, and Monitoring Support)
as a backend-only control -- there is deliberately no admin UI here. The host platform
infrastructure is expected to consume `access_logs` / `ip_blocklist` for
broader monitoring if desired.
"""
from __future__ import annotations

from app.core.config import get_settings
from app.core.exceptions import IpBlockedError
from app.repositories.access_control_repository import AccessControlRepository


class AccessControlService:
    def __init__(self, repo: AccessControlRepository):
        self.repo = repo
        self.settings = get_settings()

    def enforce_ip_policy(self, customer_id: str, ip_address: str) -> None:
        if self.repo.is_ip_blocked(ip_address):
            raise IpBlockedError(f"IP address {ip_address} is blocked.")
        if not self.repo.is_ip_allowed(customer_id, ip_address):
            self._register_failure(customer_id, ip_address)
            raise IpBlockedError(f"IP address {ip_address} is not in the allowlist for this customer.")

    def _register_failure(self, customer_id: str, ip_address: str) -> None:
        count = self.repo.record_failed_attempt(ip_address)
        if count >= self.settings.MAX_FAILED_ATTEMPTS_BEFORE_BLOCK:
            self.repo.block_ip(ip_address, customer_id, reason="too many failed access attempts")

    def log(
        self,
        *,
        customer_id: str | None,
        user_id: str | None,
        ip_address: str,
        path: str,
        method: str,
        status_code: int,
        outcome: str,
    ) -> None:
        self.repo.log_access(
            customer_id=customer_id,
            user_id=user_id,
            ip_address=ip_address,
            path=path,
            method=method,
            status_code=status_code,
            outcome=outcome,
        )
