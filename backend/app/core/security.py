"""
Trust-boundary helpers.

The AI service does NOT implement end-user authentication (the host platform already
authenticated the user). What it does need is a way to verify that a given
request genuinely originated from the trusted host backend and was not
forged by a third party hitting this service directly. We do that with an
HMAC-SHA256 signature computed by the host platform over the raw request body using a
pre-shared secret, sent in the `X-QueryMate-Signature` header.

This is deliberately lightweight (no PKI/mTLS setup required) but can be
swapped for mTLS or JWT-based trust at deployment time -- see docs/SECURITY.md.
"""
import hashlib
import hmac

from app.core.config import get_settings


def compute_signature(raw_body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, provided_signature: str | None) -> bool:
    settings = get_settings()
    if not settings.ENFORCE_REQUEST_SIGNATURE:
        return True
    if not provided_signature:
        return False
    expected = compute_signature(raw_body, settings.QUERYMATE_SHARED_SECRET)
    return hmac.compare_digest(expected, provided_signature)
