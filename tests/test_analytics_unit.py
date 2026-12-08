"""Unit tests for financial calculations, category aggregation, and date filtering."""

import pytest

from services import analytics_service, auth_service, category_service, transaction_service
from services.exceptions import ValidationError


def test_compute_totals_empty_normal_and_boundary():
    # Empty dataset
    empty = analytics_service.compute_totals([])
    assert empty == {
        "total_income": 0.0,
        "total_expenses": 0.0,
        "net_balance": 0.0,
        "savings": 0.0,
        "transaction_count": 0,
    }

    # Normal dataset
    normal = analytics_service.compute_totals(
        [
            {"type": "income", "amount": 50000.0},
            {"type": "expense", "amount": 12000.50},
            {"type": "expense", "amount": 7999.50},
        ]
    )
    assert normal["total_income"] == 50000.0
    assert normal["total_expenses"] == 20000.0
    assert normal["net_balance"] == 30000.0
    assert normal["savings"] == 30000.0
    assert normal["transaction_count"] == 3

    # Boundary dataset: smallest positive paisa + deficit (negative savings)
    boundary = analytics_service.compute_totals(
        [
            {"type": "income", "amount": 0.01},
            {"type": "expense", "amount": 100.01},
        ]
    )
    assert boundary["total_income"] == 0.01
    assert boundary["total_expenses"] == 100.01
    assert boundary["net_balance"] == -100.0
    assert boundary["savings"] == -100.0


def test_category_aggregation_and_period_summaries():
    txs = [
        {"type": "income", "amount": 40000, "category_name": "Salary", "date": "2026-11-01"},
        {"type": "expense", "amount": 3000, "category_name": "Food", "date": "2026-11-02"},
        {"type": "expense", "amount": 1000, "category_name": "Transport", "date": "2026-11-03"},
        {"type": "expense", "amount": 2000, "category_name": "Food", "date": "2026-12-01"},
    ]

    cat_breakdown = analytics_service.aggregate_by_category(txs, tx_type="expense")
    assert cat_breakdown == [
        {"category": "Food", "total": 5000.0, "share_pct": 83.33},
        {"category": "Transport", "total": 1000.0, "share_pct": 16.67},
    ]

    monthly = analytics_service.summarize_by_period(txs, granularity="monthly")
    assert monthly == [
        {"period": "2026-11", "income": 40000.0, "expenses": 4000.0, "net": 36000.0, "savings": 36000.0},
        {"period": "2026-12", "income": 0.0, "expenses": 2000.0, "net": -2000.0, "savings": -2000.0},
    ]

    weekly = analytics_service.summarize_by_period(txs, granularity="weekly")
    assert len(weekly) == 3  # 2026-W44, 2026-W45, 2026-W49

    assert analytics_service.aggregate_by_category([], tx_type="expense") == []


def test_date_range_filtering_on_persisted_transactions(conn):
    auth_service.register_user(conn, "analyst", "Pass1234")
    token = auth_service.login_user(conn, "analyst", "Pass1234")["token"]
    cats = {c["name"]: c["id"] for c in category_service.list_categories(conn, token)}

    transaction_service.add_transaction(conn, token, cats["Salary"], "income", 10000, "2026-10-31")
    transaction_service.add_transaction(conn, token, cats["Food"], "expense", 1500, "2026-11-01")
    transaction_service.add_transaction(conn, token, cats["Food"], "expense", 2500, "2026-11-30")
    transaction_service.add_transaction(conn, token, cats["Transport"], "expense", 500, "2026-12-01")

    nov_summary = analytics_service.get_financial_summary(conn, token, "2026-11-01", "2026-11-30")
    assert nov_summary["total_income"] == 0.0
    assert nov_summary["total_expenses"] == 4000.0
    assert nov_summary["net_balance"] == -4000.0

    with pytest.raises(ValidationError):
        analytics_service.get_financial_summary(conn, token, "2026-12-01", "2026-11-01")
