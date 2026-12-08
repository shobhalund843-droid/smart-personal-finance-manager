"""Integration tests covering end-to-end workflows, persistence, and user isolation."""

import pytest

from services import (
    analytics_service,
    auth_service,
    budget_service,
    category_service,
    report_service,
    transaction_service,
)
from services.exceptions import AuthError, NotFoundError, ValidationError


def test_register_login_jwt_and_protected_transaction_workflow(file_db_conn):
    # Unauthenticated access fails
    with pytest.raises(AuthError):
        transaction_service.list_transactions(file_db_conn, None)

    auth_service.register_user(file_db_conn, "integration_user", "Secure@123")
    login = auth_service.login_user(file_db_conn, "integration_user", "Secure@123")
    token = login["token"]

    cats = {
        c["name"]: c["id"]
        for c in category_service.list_categories(file_db_conn, token)
    }
    tx = transaction_service.add_transaction(
        file_db_conn,
        token,
        cats["Salary"],
        "income",
        45000,
        "2026-12-01",
        "Monthly salary",
    )
    fetched = transaction_service.get_transaction(file_db_conn, token, tx["id"])
    assert fetched["amount"] == 45000.0
    assert fetched["category_name"] == "Salary"

    updated = transaction_service.update_transaction(
        file_db_conn,
        token,
        tx["id"],
        cats["Salary"],
        "income",
        48000,
        "2026-12-01",
        "Revised salary",
    )
    assert updated["amount"] == 48000.0

    summary = analytics_service.get_financial_summary(file_db_conn, token)
    assert summary["total_income"] == 48000.0
    assert summary["savings"] == 48000.0

    transaction_service.delete_transaction(file_db_conn, token, tx["id"])
    assert transaction_service.list_transactions(file_db_conn, token) == []


def test_budget_warnings_and_reports_reflect_persisted_data(file_db_conn):
    auth_service.register_user(file_db_conn, "budget_user", "Secure@123")
    token = auth_service.login_user(file_db_conn, "budget_user", "Secure@123")["token"]
    cats = {
        c["name"]: c["id"]
        for c in category_service.list_categories(file_db_conn, token)
    }

    budget = budget_service.create_budget(
        file_db_conn,
        token,
        period_type="monthly",
        amount=5000,
        category_id=cats["Food"],
        savings_target=10000,
    )
    transaction_service.add_transaction(
        file_db_conn, token, cats["Salary"], "income", 25000, "2026-12-01", "Pay"
    )
    transaction_service.add_transaction(
        file_db_conn, token, cats["Food"], "expense", 6200, "2026-12-05", "Groceries"
    )

    statuses = budget_service.list_budgets_with_status(
        file_db_conn, token, reference_date="2026-12-08"
    )
    assert len(statuses) == 1
    assert statuses[0]["warning"] is True
    assert statuses[0]["utilization_pct"] == 124.0
    assert statuses[0]["remaining"] == -1200.0

    report = report_service.generate_period_report(
        file_db_conn,
        token,
        start_date="2026-12-01",
        end_date="2026-12-31",
        reference_date="2026-12-08",
    )
    assert report["summary"]["savings"] == 18800.0
    assert "Budget exceeded" in report["text_report"] or "[WARNING]" in report["text_report"]
    assert "Rs. 6,200.00" in report["text_report"]

    csv_export = report_service.export_transactions_csv(
        file_db_conn, token, start_date="2026-12-01", end_date="2026-12-31"
    )
    assert "Groceries" in csv_export

    assert budget_service.delete_budget(file_db_conn, token, budget["id"]) is True
    assert budget_service.list_budgets_with_status(file_db_conn, token) == []


def test_cross_user_isolation_user_a_cannot_access_or_export_user_b(file_db_conn):
    auth_service.register_user(file_db_conn, "user_a", "PassA123")
    auth_service.register_user(file_db_conn, "user_b", "PassB123")
    token_a = auth_service.login_user(file_db_conn, "user_a", "PassA123")["token"]
    token_b = auth_service.login_user(file_db_conn, "user_b", "PassB123")["token"]

    cats_a = {c["name"]: c["id"] for c in category_service.list_categories(file_db_conn, token_a)}
    cats_b = {c["name"]: c["id"] for c in category_service.list_categories(file_db_conn, token_b)}

    tx_b = transaction_service.add_transaction(
        file_db_conn,
        token_b,
        cats_b["Food"],
        "expense",
        9999,
        "2026-12-04",
        "Private User B Secret Note",
    )
    budget_b = budget_service.create_budget(
        file_db_conn, token_b, "monthly", 5000, category_id=cats_b["Food"]
    )

    # User A cannot read, update, or delete User B's transaction
    with pytest.raises(NotFoundError) as exc_get:
        transaction_service.get_transaction(file_db_conn, token_a, tx_b["id"])
    assert "user_b" not in str(exc_get.value).lower()

    with pytest.raises(NotFoundError):
        transaction_service.update_transaction(
            file_db_conn, token_a, tx_b["id"], cats_a["Food"], "expense", 10, "2026-12-04"
        )
    with pytest.raises(NotFoundError):
        transaction_service.delete_transaction(file_db_conn, token_a, tx_b["id"])

    # User A cannot reference User B's category
    with pytest.raises(ValidationError):
        transaction_service.add_transaction(
            file_db_conn, token_a, cats_b["Food"], "expense", 100, "2026-12-04"
        )
    with pytest.raises(ValidationError):
        budget_service.create_budget(
            file_db_conn, token_a, "monthly", 1000, category_id=cats_b["Food"]
        )

    # User A cannot delete User B's budget or category
    with pytest.raises(NotFoundError):
        budget_service.delete_budget(file_db_conn, token_a, budget_b["id"])
    with pytest.raises(NotFoundError):
        category_service.delete_category(file_db_conn, token_a, cats_b["Food"])

    # User A's lists, analytics, CSV export, and reports never contain User B's data
    assert transaction_service.list_transactions(file_db_conn, token_a) == []
    assert "Private User B Secret Note" not in report_service.export_transactions_csv(
        file_db_conn, token_a
    )
    assert "Private User B Secret Note" not in report_service.generate_period_report(
        file_db_conn, token_a
    )["text_report"]
    # User B's record remains intact
    assert transaction_service.get_transaction(file_db_conn, token_b, tx_b["id"])["amount"] == 9999.0
