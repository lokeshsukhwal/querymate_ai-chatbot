"""
Auth for the demo CRM host (see docs/CRM_DEMO.md).

This is intentionally NOT the same trust mechanism as the chatbot's own
RuntimeContext/HMAC signature -- that one verifies "did this request really
come from the host platform". This one is real, if minimal, username/password login
for the demo CRM that stands in for a host platform: password hashing (PBKDF2-HMAC-
SHA256, stdlib only -- no extra crypto dependency needed) and a signed,
timestamped session cookie (itsdangerous) so a browser session actually
identifies *which* end-user is logged in.

Do not reuse CRM_SESSION_SECRET or this module for anything that needs to
resist a real production threat model beyond "local demo/testing" -- see
docs/CRM_DEMO.md for the explicit scope/limits of this feature.
"""
from __future__ import annotations

import hashlib
import hmac
import os

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import get_settings

PBKDF2_ITERATIONS = 260_000
_ALGO = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{_ALGO}${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations_str, salt_hex, hash_hex = stored.split("$")
        if algo != _ALGO:
            return False
        iterations = int(iterations_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, AttributeError):
        return False

    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(derived, expected)


def _serializer() -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.CRM_SESSION_SECRET, salt="crm-session")


def create_session_cookie(crm_user_id: str) -> str:
    return _serializer().dumps({"crm_user_id": crm_user_id})


def read_session_cookie(cookie_value: str | None) -> str | None:
    """Returns the crm_user_id encoded in a valid, unexpired cookie, or None."""
    if not cookie_value:
        return None
    settings = get_settings()
    try:
        data = _serializer().loads(cookie_value, max_age=settings.CRM_SESSION_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    return data.get("crm_user_id")
