"""Password hashing, account lockout, signed session tokens, and role checks."""

import base64
import hashlib
import hmac
import secrets

import jwt

from app import repo
from app.db import Database
from app.domain import AuthError, Forbidden, User

SCRYPT_N, SCRYPT_R, SCRYPT_P = (2**14, 8, 1)
MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60
LOGIN_FAILED = "Email or password is wrong, or the account is locked."


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using scrypt."""
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt)
    return "scrypt$" + "$".join(base64.b64encode(part).decode() for part in (salt, digest))


def verify_password(password: str, stored: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    parts = stored.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = base64.b64decode(parts[1])
        expected = base64.b64decode(parts[2])
    except ValueError:
        return False
    return hmac.compare_digest(_scrypt(password, salt), expected)


# Checked for unknown emails so timing matches a real password verification.
_DUMMY_HASH = hash_password("not-the-password")


def authenticate(db: Database, email: str, password: str, now: float) -> User:
    """Return the user, or raise the same error for every kind of failure."""
    user: User | None = None
    with db.session(write=True) as conn:
        found = repo.get_login_row(conn, email)
        if found is None:
            verify_password(password, _DUMMY_HASH)
        else:
            candidate, row = found
            correct = verify_password(password, row["password_hash"])
            locked = row["locked_until"] > now
            if correct and not locked:
                user = candidate
                repo.set_login_state(conn, candidate.id, 0, 0)
                repo.add_audit(conn, candidate.tenant_id, candidate.id, "login", "ok", now)
            elif not locked:
                failed = row["failed_logins"] + 1
                until = now + LOCK_SECONDS if failed >= MAX_FAILED_LOGINS else 0
                repo.set_login_state(conn, candidate.id, 0 if until else failed, until)
                if until:
                    repo.add_audit(
                        conn, candidate.tenant_id, candidate.id, "account_locked", "", now
                    )
    # Raise after the session ends, so the failed-attempt counter is saved.
    if user is None:
        raise AuthError(LOGIN_FAILED)
    return user


def issue_token(user: User, secret: str, now: float, minutes: int) -> str:
    """Issue a signed HS256 JWT with an expiry timestamp."""
    payload = {
        "sub": user.id,
        "tid": user.tenant_id,
        "iat": int(now),
        "exp": int(now + minutes * 60),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def user_from_token(db: Database, token: str, secret: str) -> User:
    """Verify a session token and re-read the user from the database."""
    try:
        payload = jwt.decode(
            token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
        )
    except jwt.PyJWTError as error:
        raise AuthError("Please sign in again.") from error
    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise AuthError("Please sign in again.")
    with db.session() as conn:
        user = repo.get_user(conn, sub)
    if user is None:
        raise AuthError("Please sign in again.")
    return user


def require_role(user: User, *roles: str) -> None:
    """Ensure the user holds one of the allowed roles."""
    if user.role not in roles:
        raise Forbidden("You do not have permission for this.")
