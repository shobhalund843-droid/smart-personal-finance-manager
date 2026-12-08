"""Financial calculations and spending analytics service."""

import sqlite3
from collections import defaultdict
from datetime import date
from typing import List, Optional

from repositories import transaction_repo
from services import auth_service
from services.exceptions import ValidationError
from services.transaction_service import validate_date, validate_tx_type


def compute_totals(transactions: List[dict]) -> dict:
    """Calculate total income, total expenses, net balance, and savings."""
    total_income = 0.0
    total_expenses = 0.0
    for tx in transactions:
        amt = float(tx["amount"])
        if tx["type"] == "income":
            total_income += amt
        elif tx["type"] == "expense":
            total_expenses += amt

    total_income = round(total_income, 2)
    total_expenses = round(total_expenses, 2)
    net_balance = round(total_income - total_expenses, 2)
    # Savings is defined as income minus expenses for the selected period.
    savings = net_balance
    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_balance": net_balance,
        "savings": savings,
        "transaction_count": len(transactions),
    }


def aggregate_by_category(
    transactions: List[dict], tx_type: str = "expense"
) -> List[dict]:
    """Aggregate transaction amounts by category name for a given type."""
    clean_type = validate_tx_type(tx_type)
    totals = defaultdict(float)
    grand_total = 0.0
    for tx in transactions:
        if tx["type"] == clean_type:
            cat_name = tx.get("category_name") or "Other"
            amt = float(tx["amount"])
            totals[cat_name] += amt
            grand_total += amt

    rows = []
    for cat_name, total in totals.items():
        rounded_total = round(total, 2)
        share_pct = round((total / grand_total) * 100.0, 2) if grand_total > 0 else 0.0
        rows.append(
            {
                "category": cat_name,
                "total": rounded_total,
                "share_pct": share_pct,
            }
        )
    rows.sort(key=lambda item: (-item["total"], item["category"]))
    return rows


def summarize_by_period(
    transactions: List[dict], granularity: str = "monthly"
) -> List[dict]:
    """Group transactions into daily, weekly, or monthly income/expense/savings summaries."""
    if granularity not in ("daily", "weekly", "monthly"):
        raise ValidationError("Granularity must be 'daily', 'weekly', or 'monthly'.")

    buckets = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})
    for tx in transactions:
        tx_date = tx["date"]
        if granularity == "daily":
            key = tx_date
        elif granularity == "monthly":
            key = tx_date[:7]
        else:
            iso = date.fromisoformat(tx_date).isocalendar()
            key = f"{iso.year}-W{iso.week:02d}"

        amt = float(tx["amount"])
        if tx["type"] == "income":
            buckets[key]["income"] += amt
        elif tx["type"] == "expense":
            buckets[key]["expenses"] += amt

    summaries = []
    for period in sorted(buckets.keys()):
        inc = round(buckets[period]["income"], 2)
        exp = round(buckets[period]["expenses"], 2)
        net = round(inc - exp, 2)
        summaries.append(
            {
                "period": period,
                "income": inc,
                "expenses": exp,
                "net": net,
                "savings": net,
            }
        )
    return summaries


def _load_user_transactions(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[dict]:
    """Authenticate caller, validate optional date bounds, and load user transactions."""
    claims = auth_service.authenticate_request(conn, token)
    clean_start = validate_date(start_date) if start_date else None
    clean_end = validate_date(end_date) if end_date else None
    if clean_start and clean_end and clean_start > clean_end:
        raise ValidationError("Start date cannot be after end date.")

    return transaction_repo.list_transactions(
        conn,
        user_id=claims["user_id"],
        start_date=clean_start,
        end_date=clean_end,
    )


def get_financial_summary(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> dict:
    """Return income, expenses, net balance, and savings for the selected period."""
    txs = _load_user_transactions(conn, token, start_date, end_date)
    summary = compute_totals(txs)
    summary["start_date"] = start_date
    summary["end_date"] = end_date
    return summary


def get_category_breakdown(
    conn: sqlite3.Connection,
    token: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tx_type: str = "expense",
) -> List[dict]:
    """Return category-wise totals for the authenticated user's selected period."""
    txs = _load_user_transactions(conn, token, start_date, end_date)
    return aggregate_by_category(txs, tx_type=tx_type)


def get_period_summaries(
    conn: sqlite3.Connection,
    token: str,
    granularity: str = "monthly",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[dict]:
    """Return weekly, monthly, or daily summaries for the authenticated user."""
    txs = _load_user_transactions(conn, token, start_date, end_date)
    return summarize_by_period(txs, granularity=granularity)


def get_spending_trend(
    conn: sqlite3.Connection,
    token: str,
    granularity: str = "daily",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[dict]:
    """Return chronological spending and income series for trend charts."""
    return get_period_summaries(
        conn, token, granularity=granularity, start_date=start_date, end_date=end_date
    )
