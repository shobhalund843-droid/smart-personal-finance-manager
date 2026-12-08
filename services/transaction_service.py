"""Transaction management service with validation and user ownership enforcement."""

import math
import re
import sqlite3
from datetime import date
from typing import List, Optional

from repositories import category_repo, transaction_repo
from services import auth_service
from services.exceptions import NotFoundError, ValidationError


_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_TRANSACTION_TYPES = ("income", "expense")


def validate_tx_type(tx_type: str) -> str:
    """Normalize and validate transaction type ('income' or 'expense')."""
    if not isinstance(tx_type, str):
        raise ValidationError("Transaction type must be 'income' or 'expense'.")
    normalized = tx_type.strip().lower()
    if normalized not in VALID_TRANSACTION_TYPES:
        raise ValidationError("Transaction type must be 'income' or 'expense'.")
    return normalized


def validate_amount(amount) -> float:
    """Validate that amount is a finite positive number (> 0)."""
    if isinstance(amount, bool) or amount is None:
        raise ValidationError("Amount must be a positive number.")
    try:
        value = float(amount)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Amount must be a valid number.") from exc

    if not math.isfinite(value) or value <= 0:
        raise ValidationError("Amount must be greater than zero.")
    return round(value, 2) if value >= 0.01 else value


def validate_date(date_str: str) -> str:
    """Validate an ISO date string in YYYY-MM-DD format."""
    if not isinstance(date_str, str):
        raise ValidationError("Date must be in YYYY-MM-DD format.")
    cleaned = date_str.strip()
    if not _ISO_DATE_RE.fullmatch(cleaned):
        raise ValidationError("Date must be in YYYY-MM-DD format.")
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValidationError("Date is not a valid calendar date.") from exc
    return cleaned


def _validate_description(description: Optional[str]) -> str:
    """Clean and bound transaction description."""
    if description is None:
        return ""
    if not isinstance(description, str):
        raise ValidationError("Description must be text.")
    cleaned = description.strip()
    if len(cleaned) > 200:
        raise ValidationError("Description cannot exceed 200 characters.")
    return cleaned


def _ensure_owned_category(
    conn: sqlite3.Connection, user_id: int, category_id: int
) -> dict:
    """Verify category_id exists and belongs to user_id without leaking other users."""
    if isinstance(category_id, bool) or not isinstance(category_id, int):
        raise ValidationError("Invalid category selection.")
    category = category_repo.get_category_by_id(conn, user_id, category_id)
    if not category:
        raise ValidationError("Selected category was not found.")
    return category


def add_transaction(
    conn: sqlite3.Connection,
    token: str,
    category_id: int,
    tx_type: str,
    amount,
    date_str: str,
    description: Optional[str] = "",
) -> dict:
    """Validate inputs and create a transaction owned by the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    _ensure_owned_category(conn, user_id, category_id)
    clean_type = validate_tx_type(tx_type)
    clean_amount = validate_amount(amount)
    clean_date = validate_date(date_str)
    clean_desc = _validate_description(description)

    return transaction_repo.create_transaction(
        conn, user_id, category_id, clean_type, clean_amount, clean_date, clean_desc
    )


def list_transactions(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tx_type: Optional[str] = None,
    category_id: Optional[int] = None,
) -> List[dict]:
    """List transactions belonging to the authenticated user with optional filters."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    clean_start = validate_date(start_date) if start_date else None
    clean_end = validate_date(end_date) if end_date else None
    if clean_start and clean_end and clean_start > clean_end:
        raise ValidationError("Start date cannot be after end date.")

    clean_type = validate_tx_type(tx_type) if tx_type else None
    if category_id is not None:
        _ensure_owned_category(conn, user_id, category_id)

    return transaction_repo.list_transactions(
        conn,
        user_id=user_id,
        start_date=clean_start,
        end_date=clean_end,
        tx_type=clean_type,
        category_id=category_id,
    )


def get_transaction(conn: sqlite3.Connection, token: str, tx_id: int) -> dict:
    """Fetch one transaction if owned by the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    tx = transaction_repo.get_transaction_by_id(conn, claims["user_id"], tx_id)
    if not tx:
        raise NotFoundError("Transaction not found.")
    return tx


def update_transaction(
    conn: sqlite3.Connection,
    token: str,
    tx_id: int,
    category_id: int,
    tx_type: str,
    amount,
    date_str: str,
    description: Optional[str] = "",
) -> dict:
    """Update a transaction only if it belongs to the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    _ensure_owned_category(conn, user_id, category_id)
    clean_type = validate_tx_type(tx_type)
    clean_amount = validate_amount(amount)
    clean_date = validate_date(date_str)
    clean_desc = _validate_description(description)

    updated = transaction_repo.update_transaction(
        conn, user_id, tx_id, category_id, clean_type, clean_amount, clean_date, clean_desc
    )
    if not updated:
        raise NotFoundError("Transaction not found.")
    return updated


def delete_transaction(conn: sqlite3.Connection, token: str, tx_id: int) -> bool:
    """Delete a transaction only if it belongs to the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    deleted = transaction_repo.delete_transaction(conn, claims["user_id"], tx_id)
    if not deleted:
        raise NotFoundError("Transaction not found.")
    return True
