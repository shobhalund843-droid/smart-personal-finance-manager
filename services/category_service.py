"""Category management service with user ownership checks."""

import sqlite3
from typing import List

from repositories import category_repo
from services import auth_service
from services.exceptions import NotFoundError, ValidationError


def list_categories(conn: sqlite3.Connection, token: str) -> List[dict]:
    """Return all categories belonging to the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    return category_repo.list_categories(conn, claims["user_id"])


def add_category(conn: sqlite3.Connection, token: str, name: str) -> dict:
    """Create a new category for the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    if not isinstance(name, str):
        raise ValidationError("Category name must be a string.")
    clean_name = name.strip()
    if not clean_name or len(clean_name) > 50:
        raise ValidationError("Category name must be between 1 and 50 characters.")

    if category_repo.get_category_by_name(conn, claims["user_id"], clean_name):
        raise ValidationError("Category already exists.")

    return category_repo.create_category(conn, claims["user_id"], clean_name)


def delete_category(conn: sqlite3.Connection, token: str, category_id: int) -> bool:
    """Delete a user-owned category if no transactions reference it."""
    claims = auth_service.authenticate_request(conn, token)
    existing = category_repo.get_category_by_id(conn, claims["user_id"], category_id)
    if not existing:
        raise NotFoundError("Category not found.")

    try:
        return category_repo.delete_category(conn, claims["user_id"], category_id)
    except sqlite3.IntegrityError as exc:
        raise ValidationError(
            "Cannot delete a category that is used by existing transactions."
        ) from exc
