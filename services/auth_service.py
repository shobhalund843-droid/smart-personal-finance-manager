"""Authentication, password hashing, and JWT issuance/validation service."""

import hashlib
import hmac
import os
import re
import sqlite3
import time
from typing import Optional

import jwt

from repositories import category_repo, user_repo
from services.exceptions import AuthError, ValidationError


DEFAULT_CATEGORIES = [
    "Salary",
    "Food",
    "Transport",
    "Education",
    "Shopping",
    "Bills",
    "Other",
]

# Local development fallback only; override via JWT_SECRET in production/CI.
DEV_JWT_SECRET = "local-dev-jwt-secret-key-please-override-via-env"
JWT_ALGORITHM = "HS256"
DEFAULT_TOKEN_TTL_SECONDS = 3600
PBKDF2_ITERATIONS = 100_000
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")


def get_jwt_secret() -> str:
    """Return JWT signing secret from environment or local dev default."""
    secret = os.environ.get("JWT_SECRET", "").strip()
    return secret if secret else DEV_JWT_SECRET


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if not isinstance(password, str) or not password:
        raise ValidationError("Password must be a non-empty string.")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_digest = bytes.fromhex(parts[3])
    except ValueError:
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(candidate, expected_digest)


def issue_token(
    user_id: int,
    username: str,
    ttl_seconds: int = DEFAULT_TOKEN_TTL_SECONDS,
    secret: Optional[str] = None,
) -> str:
    """Issue a signed HS256 JWT with sub, username, iat, and exp claims."""
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "username": username,
        "iat": now,
        "exp": now + int(ttl_seconds),
    }
    signing_key = secret if secret is not None else get_jwt_secret()
    return jwt.encode(payload, signing_key, algorithm=JWT_ALGORITHM)


def validate_token(token: Optional[str], secret: Optional[str] = None) -> dict:
    """Validate JWT signature, expiry, and required claims; return parsed claims."""
    if not isinstance(token, str) or not token.strip():
        raise AuthError("Authentication token is missing.")

    signing_key = secret if secret is not None else get_jwt_secret()
    try:
        payload = jwt.decode(
            token.strip(),
            signing_key,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "username", "iat", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Session expired. Please log in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthError("Invalid authentication token.") from exc

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError) as exc:
        raise AuthError("Invalid subject claim in token.") from exc

    username = payload.get("username")
    if not isinstance(username, str) or not username:
        raise AuthError("Invalid username claim in token.")

    return {
        "user_id": user_id,
        "username": username,
        "iat": int(payload["iat"]),
        "exp": int(payload["exp"]),
    }


def authenticate_request(
    conn: sqlite3.Connection, token: Optional[str], secret: Optional[str] = None
) -> dict:
    """Validate token and verify the referenced user exists in the database."""
    claims = validate_token(token, secret=secret)
    user = user_repo.get_user_by_id(conn, claims["user_id"])
    if not user:
        raise AuthError("Authenticated user no longer exists.")
    return claims


def register_user(conn: sqlite3.Connection, username: str, password: str) -> dict:
    """Register a new user with hashed password and seed default categories."""
    if not isinstance(username, str):
        raise ValidationError("Username must be a string.")
    clean_username = username.strip()
    if not _USERNAME_RE.fullmatch(clean_username):
        raise ValidationError(
            "Username must be 3-50 characters (letters, numbers, _, ., -)."
        )

    if not isinstance(password, str) or len(password) < 6 or not password.strip():
        raise ValidationError("Password must be at least 6 characters long.")

    if user_repo.get_user_by_username(conn, clean_username):
        raise ValidationError("Username already exists.")

    pw_hash = hash_password(password)
    user = user_repo.create_user(conn, clean_username, pw_hash)
    for cat_name in DEFAULT_CATEGORIES:
        category_repo.create_category(conn, user["id"], cat_name)
    return user


def login_user(
    conn: sqlite3.Connection,
    username: str,
    password: str,
    ttl_seconds: int = DEFAULT_TOKEN_TTL_SECONDS,
    secret: Optional[str] = None,
) -> dict:
    """Verify credentials and return a JWT plus basic user info."""
    if not isinstance(username, str) or not username.strip():
        raise AuthError("Invalid username or password.")
    if not isinstance(password, str) or not password:
        raise AuthError("Invalid username or password.")

    user = user_repo.get_user_by_username(conn, username.strip())
    if not user or not verify_password(password, user["password_hash"]):
        raise AuthError("Invalid username or password.")

    token = issue_token(
        user_id=user["id"],
        username=user["username"],
        ttl_seconds=ttl_seconds,
        secret=secret,
    )
    return {
        "token": token,
        "user": {"id": user["id"], "username": user["username"]},
    }
