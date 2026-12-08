"""Budget management and utilization monitoring service."""

import calendar
import math
import sqlite3
from datetime import date, timedelta
from typing import List, Optional, Tuple

from repositories import budget_repo, category_repo, transaction_repo
from services import auth_service
from services.exceptions import NotFoundError, ValidationError
from services.transaction_service import validate_date


VALID_PERIOD_TYPES = ("weekly", "monthly")


def _validate_non_negative_amount(value, field_name: str) -> float:
    """Validate a finite numeric amount >= 0."""
    if isinstance(value, bool) or value is None:
        raise ValidationError(f"{field_name} must be a non-negative number.")
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc
    if not math.isfinite(num) or num < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return round(num, 2)


def get_period_bounds(
    period_type: str, reference_date: Optional[str] = None
) -> Tuple[str, str]:
    """Return inclusive (start_date, end_date) for a weekly or monthly period."""
    if period_type not in VALID_PERIOD_TYPES:
        raise ValidationError("Period type must be 'weekly' or 'monthly'.")

    ref = date.fromisoformat(validate_date(reference_date)) if reference_date else date.today()
    if period_type == "weekly":
        start = ref - timedelta(days=ref.weekday())
        end = start + timedelta(days=6)
    else:
        last_day = calendar.monthrange(ref.year, ref.month)[1]
        start = ref.replace(day=1)
        end = ref.replace(day=last_day)
    return start.isoformat(), end.isoformat()


def calculate_budget_status(allocated_amount: float, spent_amount: float) -> dict:
    """Compute utilization %, remaining balance, and overrun warning safely."""
    allocated = _validate_non_negative_amount(allocated_amount, "Budget amount")
    spent = _validate_non_negative_amount(spent_amount, "Spent amount")
    remaining = round(allocated - spent, 2)

    if allocated == 0:
        if spent == 0:
            return {
                "allocated": 0.0,
                "spent": 0.0,
                "remaining": 0.0,
                "utilization_pct": 0.0,
                "status": "zero_budget",
                "warning": False,
                "warning_message": "Zero budget allocated; no spending recorded.",
            }
        return {
            "allocated": 0.0,
            "spent": spent,
            "remaining": remaining,
            "utilization_pct": None,
            "status": "exceeded",
            "warning": True,
            "warning_message": f"Rs. {spent:,.2f} spent against a zero budget.",
        }

    utilization_pct = round((spent / allocated) * 100.0, 2)
    if spent < allocated:
        status = "ok"
        warning = False
        warning_message = ""
    elif spent == allocated:
        status = "at_limit"
        warning = True
        warning_message = "Budget limit reached (100.0% utilized)."
    else:
        status = "exceeded"
        warning = True
        warning_message = f"Budget exceeded ({utilization_pct:.1f}% utilized)."

    return {
        "allocated": allocated,
        "spent": spent,
        "remaining": remaining,
        "utilization_pct": utilization_pct,
        "status": status,
        "warning": warning,
        "warning_message": warning_message,
    }


def create_budget(
    conn: sqlite3.Connection,
    token: str,
    period_type: str,
    amount,
    category_id: Optional[int] = None,
    savings_target=None,
) -> dict:
    """Create a weekly/monthly budget (overall or category-specific) for the user."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    if not isinstance(period_type, str) or period_type.strip().lower() not in VALID_PERIOD_TYPES:
        raise ValidationError("Period type must be 'weekly' or 'monthly'.")
    clean_period = period_type.strip().lower()
    clean_amount = _validate_non_negative_amount(amount, "Budget amount")

    clean_target = None
    if savings_target is not None:
        clean_target = _validate_non_negative_amount(savings_target, "Savings target")

    if category_id is not None:
        if isinstance(category_id, bool) or not isinstance(category_id, int):
            raise ValidationError("Invalid category selection.")
        if not category_repo.get_category_by_id(conn, user_id, category_id):
            raise ValidationError("Selected category was not found.")

    if budget_repo.find_matching_budget(conn, user_id, clean_period, category_id):
        raise ValidationError(
            "A budget for this period and category scope already exists."
        )

    return budget_repo.create_budget(
        conn, user_id, category_id, clean_period, clean_amount, clean_target
    )


def list_budgets_with_status(
    conn: sqlite3.Connection,
    token: str,
    reference_date: Optional[str] = None,
) -> List[dict]:
    """List user's budgets enriched with current-period spending and warnings."""
    claims = auth_service.authenticate_request(conn, token)
    user_id = claims["user_id"]

    budgets = budget_repo.list_budgets(conn, user_id)
    results: List[dict] = []
    for budget in budgets:
        start_date, end_date = get_period_bounds(budget["period_type"], reference_date)
        spent = transaction_repo.sum_expenses_for_period(
            conn, user_id, start_date, end_date, category_id=budget["category_id"]
        )
        metrics = calculate_budget_status(budget["amount"], spent)
        results.append(
            {
                **budget,
                **metrics,
                "scope_label": budget["category_name"] or "Overall",
                "period_start": start_date,
                "period_end": end_date,
            }
        )
    return results


def delete_budget(conn: sqlite3.Connection, token: str, budget_id: int) -> bool:
    """Delete a budget owned by the authenticated user."""
    claims = auth_service.authenticate_request(conn, token)
    deleted = budget_repo.delete_budget(conn, claims["user_id"], budget_id)
    if not deleted:
        raise NotFoundError("Budget not found.")
    return True
