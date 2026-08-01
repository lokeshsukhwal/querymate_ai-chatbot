from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.control_models import AccessLog, FailedAttempt, IpAllowlistEntry, IpBlockEntry


class AccessControlRepository:
    def __init__(self, session: Session):
        self.session = session

    def log_access(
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
        self.session.add(
            AccessLog(
                customer_id=customer_id,
                user_id=user_id,
                ip_address=ip_address,
                path=path,
                method=method,
                status_code=status_code,
                outcome=outcome,
            )
        )
        self.session.commit()

    def is_ip_blocked(self, ip_address: str) -> bool:
        stmt = select(IpBlockEntry).where(IpBlockEntry.ip_address == ip_address)
        return self.session.scalar(stmt) is not None

    def is_ip_allowed(self, customer_id: str, ip_address: str) -> bool:
        """No allowlist configured for a customer => unrestricted (on-prem default)."""
        stmt = select(IpAllowlistEntry).where(IpAllowlistEntry.customer_id == customer_id)
        entries = list(self.session.scalars(stmt))
        if not entries:
            return True
        return any(entry.ip_address_or_cidr == ip_address for entry in entries)

    def record_failed_attempt(self, ip_address: str) -> int:
        self.session.add(FailedAttempt(ip_address=ip_address))
        self.session.commit()
        return self.count_recent_failed_attempts(ip_address)

    def count_recent_failed_attempts(self, ip_address: str, window_minutes: int = 15) -> int:
        since = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
        stmt = select(FailedAttempt).where(
            FailedAttempt.ip_address == ip_address, FailedAttempt.created_at >= since
        )
        return len(list(self.session.scalars(stmt)))

    def block_ip(self, ip_address: str, customer_id: str | None, reason: str) -> None:
        if self.is_ip_blocked(ip_address):
            return
        self.session.add(IpBlockEntry(ip_address=ip_address, customer_id=customer_id, reason=reason))
        self.session.commit()

    def add_allowlist_entry(self, customer_id: str, ip_or_cidr: str) -> IpAllowlistEntry:
        entry = IpAllowlistEntry(customer_id=customer_id, ip_address_or_cidr=ip_or_cidr)
        self.session.add(entry)
        self.session.commit()
        self.session.refresh(entry)
        return entry
