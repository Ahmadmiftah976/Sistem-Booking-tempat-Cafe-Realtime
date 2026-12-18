"""Password hashing and opaque bearer-session helpers."""
import hashlib
import hmac
import secrets
import time
from threading import Lock
from datetime import datetime, timedelta, timezone

from app.config import get_settings
from app.data_access.models import AuthSession, User
from sqlalchemy import select
from sqlalchemy.orm import Session

_attempts: dict[str, list[float]] = {}
_attempt_lock = Lock()


def enforce_rate_limit(key: str, *, limit: int, window_seconds: int = 60) -> bool:
    """Apply a bounded per-process window to auth entry points; shared stores are needed across workers."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _attempt_lock:
        active = [stamp for stamp in _attempts.get(key, []) if stamp > cutoff]
        if len(active) >= limit:
            _attempts[key] = active
            return False
        active.append(now)
        _attempts[key] = active
        return True


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt$16384${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, cost, salt_hex, expected_hex = stored.split("$", 3)
        if algorithm == "scrypt":
            actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=int(cost), r=8, p=1)
        elif algorithm == "pbkdf2_sha256":
            import base64
            _, iterations, salt_b64, expected_b64 = stored.split("$", 3)
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.urlsafe_b64decode(salt_b64), int(iterations))
            return hmac.compare_digest(actual, base64.urlsafe_b64decode(expected_b64))
        else:
            return False
        return hmac.compare_digest(actual, bytes.fromhex(expected_hex))
    except (ValueError, TypeError):
        return False


def _secret() -> bytes:
    configured = get_settings().secret_token
    if configured is None or len(configured.get_secret_value()) < 32:
        raise RuntimeError("SECRET_TOKEN must contain at least 32 characters")
    return configured.get_secret_value().encode()


def token_digest(token: str) -> str:
    return hmac.new(_secret(), token.encode(), hashlib.sha256).hexdigest()


def create_session(db: Session, user: User) -> tuple[str, AuthSession]:
    token = secrets.token_urlsafe(32)
    expiry = datetime.now(timezone.utc) + timedelta(minutes=get_settings().access_token_expire_minutes)
    session = AuthSession(user_id=user.id, token_digest=token_digest(token), expires_at=expiry)
    db.add(session)
    db.flush()
    return token, session


def authenticate(db: Session, token: str) -> User | None:
    now = datetime.now(timezone.utc)
    session = db.scalar(select(AuthSession).where(AuthSession.token_digest == token_digest(token), AuthSession.revoked_at.is_(None), AuthSession.expires_at > now))
    return session.user if session else None
