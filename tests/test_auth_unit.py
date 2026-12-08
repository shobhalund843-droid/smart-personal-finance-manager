"""Unit tests for password hashing, user registration, login, and JWT validation."""

import time

import jwt
import pytest

from services import auth_service, category_service
from services.exceptions import AuthError, ValidationError


def test_password_hashing_uses_salt_and_verifies():
    h1 = auth_service.hash_password("MyPass@2026")
    h2 = auth_service.hash_password("MyPass@2026")

    assert h1 != "MyPass@2026"
    assert "MyPass@2026" not in h1
    assert h1 != h2  # Random salt per hash
    assert auth_service.verify_password("MyPass@2026", h1) is True
    assert auth_service.verify_password("WrongPass", h1) is False
    assert auth_service.verify_password("MyPass@2026", "malformed-hash") is False


def test_register_creates_user_and_default_categories_and_blocks_duplicates(conn):
    user = auth_service.register_user(conn, "student_one", "Pass1234")
    assert user["username"] == "student_one"

    login = auth_service.login_user(conn, "student_one", "Pass1234")
    cats = category_service.list_categories(conn, login["token"])
    assert sorted(c["name"] for c in cats) == sorted(auth_service.DEFAULT_CATEGORIES)

    with pytest.raises(ValidationError):
        auth_service.register_user(conn, "student_one", "Pass1234")
    with pytest.raises(ValidationError):
        auth_service.register_user(conn, "STUDENT_ONE", "Pass1234")


@pytest.mark.parametrize(
    "username,password",
    [
        ("", "Pass1234"),
        ("ab", "Pass1234"),
        ("bad user!", "Pass1234"),
        ("valid_user", "12345"),
        ("valid_user", "      "),
    ],
)
def test_register_rejects_invalid_inputs(conn, username, password):
    with pytest.raises(ValidationError):
        auth_service.register_user(conn, username, password)


def test_jwt_claims_and_validation():
    token = auth_service.issue_token(user_id=7, username="ali", ttl_seconds=120)
    claims = auth_service.validate_token(token)

    assert claims["user_id"] == 7
    assert claims["username"] == "ali"
    assert claims["exp"] - claims["iat"] == 120


def test_jwt_rejects_missing_malformed_expired_and_invalid_signature():
    # Missing
    for bad in (None, "", "   "):
        with pytest.raises(AuthError):
            auth_service.validate_token(bad)

    # Malformed
    with pytest.raises(AuthError):
        auth_service.validate_token("not.a.valid.jwt")

    # Invalid signature (signed with wrong key)
    forged = jwt.encode(
        {
            "sub": "1",
            "username": "ali",
            "iat": int(time.time()),
            "exp": int(time.time()) + 300,
        },
        "attacker-wrong-secret-key-at-least-32-bytes",
        algorithm="HS256",
    )
    with pytest.raises(AuthError):
        auth_service.validate_token(forged)

    # Expired token
    expired = auth_service.issue_token(user_id=1, username="ali", ttl_seconds=-10)
    with pytest.raises(AuthError):
        auth_service.validate_token(expired)

    # Missing required claims
    incomplete = jwt.encode(
        {"sub": "1"},
        auth_service.get_jwt_secret(),
        algorithm="HS256",
    )
    with pytest.raises(AuthError):
        auth_service.validate_token(incomplete)
