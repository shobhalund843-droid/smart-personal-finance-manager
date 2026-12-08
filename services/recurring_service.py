"""Recurring transactions service with documented weekly/monthly occurrence rules."""

import calendar
import sqlite3
from datetime import date, timedelta
from typing import List, Optional

from repositories import category_repo, recurring_repo, transaction_repo
from services import auth_service
from services.exceptions import NotFoundError, ValidationError
from services.transaction_service import (
    validate_amount,
    validate_date,
    validate_tx_type,
)


VALID_FREQUENCIES = ("weekly", "monthly")


def validate_frequency(frequency: str) -> str:
    """Validate and normalize recurring frequency ('weekly' or 'monthly')."""
    if not isinstance(frequency, str):
        raise ValidationError("Frequency must be 'weekly' or 'monthly'.")
    clean = frequency.strip().lower()
    if clean not in VALID_FREQUENCIES:
        raise ValidationError("Frequency must be 'weekly' or 'monthly'.")
    return clean


def advance_due_date(
    current_date: date, frequency: str, anchor_day: Optional[int] = None
) -> date:
    """Advance a due date by one weekly or monthly step.

    Rule:
    - weekly: add 7 calendar days.
    - monthly: move to the next calendar month, clamping to the last day of that month
      using anchor_day (preserving month-end schedules such as the 31st).
    """
    clean_freq = validate_frequency(frequency)
    if clean_freq == "weekly":
        return current_date + timedelta(days=7)

    target_day = anchor_day if anchor_day is not None else current_date.day
    year = current_date.year + (1 if current_date.month == 12 else 0)
    month = 1 if current_date.month == 12 else current_date.month + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(target_day, last_day))


def generate_expected_occurrences(
    next_due_date_str: str,
    frequency: str,
    until_date_str: str,
    max_occurrences: int = 100,
) -> List[str]:
    """Generate expected ISO due dates in [next_due_date, until_date]."""
    clean_freq = validate_frequency(frequency)
    due = date.fromisoformat(validate_date(next_due_date_str))
    until = date.fromisoformat(validate_date(until_date_str))
    anchor_day = due.day

    occurrences: List[str] = []
    while due <= until and len(occurrences) < max_occurrences:
        occurrences.append(due.isoformat())
        due = advance_due_date(due, clean_freq, anchor_day=anchor_day)
    return occurrences


def create_recurring_transaction(
    conn: sqlite3.Connection,
    token: str,
    category_id: int,
    tx_type: str,
    amount,
    frequency: str,
    next_due_date: str,
    description: str = "",
) -> dict:
    """Create a recurring transaction template for the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    if isinstance(category_id, bool) or not isinstance(category_id, int):
        raise ValidationError("Invalid category selection.")
    if not category_repo.get_category_by_id(conn, user_id, category_id):
        raise ValidationError("Selected category was not found.")

    clean_type = validate_tx_type(tx_type)
    clean_amount = validate_amount(amount)
    clean_freq = validate_frequency(frequency)
    clean_date = validate_date(next_due_date)
    clean_desc = description.strip() if isinstance(description, str) else ""
    if len(clean_desc) > 200:
        raise ValidationError("Description cannot exceed 200 characters.")

    return recurring_repo.create_recurring(
        conn,
        user_id,
        category_id,
        clean_type,
        clean_amount,
        clean_freq,
        clean_date,
        clean_desc,
    )


def list_recurring_with_preview(
    conn: sqlite3.Connection,
    token: str,
    until_date: Optional[str] = None,
) -> List[dict]:
    """List recurring items for the user along with expected upcoming occurrences."""
    claims = auth_service.authenticate_request(conn, token)
    horizon = (
        validate_date(until_date)
        if until_date
        else (date.today() + timedelta(days=60)).isoformat()
    )
    items = recurring_repo.list_recurring(conn, claims["user_id"])
    for item in items:
        item["expected_occurrences"] = generate_expected_occurrences(
            item["next_due_date"], item["frequency"], horizon
        )
    return items


def post_due_occurrences(
    conn: sqlite3.Connection,
    token: str,
    as_of_date: Optional[str] = None,
) -> List[dict]:
    """Generate real transactions for all due occurrences up to as_of_date."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]
    cutoff = validate_date(as_of_date) if as_of_date else date.today().isoformat()

    created: List[dict] = []
    for item in recurring_repo.list_recurring(conn, user_id):
        due_dates = generate_expected_occurrences(
            item["next_due_date"], item["frequency"], cutoff
        )
        if not due_dates:
            continue

        anchor_day = date.fromisoformat(item["next_due_date"]).day
        for d_str in due_dates:
            tx = transaction_repo.create_transaction(
                conn,
                user_id,
                item["category_id"],
                item["type"],
                item["amount"],
                d_str,
                item["description"] or f"Recurring ({item['frequency']})",
            )
            created.append(tx)

        last_posted = date.fromisoformat(due_dates[-1])
        next_future = advance_due_date(
            last_posted, item["frequency"], anchor_day=anchor_day
        )
        recurring_repo.update_next_due_date(
            conn, user_id, item["id"], next_future.isoformat()
        )

    return created


def delete_recurring_transaction(
    conn: sqlite3.Connection, token: str, recurring_id: int
) -> bool:
    """Delete a recurring transaction owned by the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    deleted = recurring_repo.delete_recurring(conn, claims["user_id"], recurring_id)
    if not deleted:
        raise NotFoundError("Recurring transaction not found.")
    return True
