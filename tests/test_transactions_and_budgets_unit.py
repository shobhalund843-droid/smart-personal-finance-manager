"""Unit tests for transaction validation and budget utilization boundary rules."""

import pytest

from services import auth_service, budget_service, category_service, transaction_service
from services.exceptions import ValidationError


@pytest.mark.parametrize("bad_amount", [0, 0.0, -1, -50.25, "abc", None, True, float("nan"), float("inf")])
def test_transaction_rejects_zero_negative_and_invalid_amounts(conn, bad_amount):
    auth_service.register_user(conn, "tx_tester", "Pass1234")
    token = auth_service.login_user(conn, "tx_tester", "Pass1234")["token"]
    food_id = category_service.list_categories(conn, token)[0]["id"]

    with pytest.raises(ValidationError):
        transaction_service.add_transaction(
            conn, token, food_id, "expense", bad_amount, "2026-12-01"
        )


@pytest.mark.parametrize("bad_date", ["", "2026/12/01", "2026-02-30", "12-08-2026", "not-a-date"])
def test_transaction_rejects_invalid_dates(conn, bad_date):
    auth_service.register_user(conn, "date_tester", "Pass1234")
    token = auth_service.login_user(conn, "date_tester", "Pass1234")["token"]
    cat_id = category_service.list_categories(conn, token)[0]["id"]

    with pytest.raises(ValidationError):
        transaction_service.add_transaction(
            conn, token, cat_id, "expense", 100.0, bad_date
        )


def test_budget_utilization_below_at_over_and_zero():
    below = budget_service.calculate_budget_status(10000, 7500)
    assert below["utilization_pct"] == 75.0
    assert below["remaining"] == 2500.0
    assert below["status"] == "ok"
    assert below["warning"] is False

    at_limit = budget_service.calculate_budget_status(10000, 10000)
    assert at_limit["utilization_pct"] == 100.0
    assert at_limit["remaining"] == 0.0
    assert at_limit["status"] == "at_limit"
    assert at_limit["warning"] is True

    over = budget_service.calculate_budget_status(10000, 12500)
    assert over["utilization_pct"] == 125.0
    assert over["remaining"] == -2500.0
    assert over["status"] == "exceeded"
    assert over["warning"] is True

    zero_unused = budget_service.calculate_budget_status(0, 0)
    assert zero_unused["utilization_pct"] == 0.0
    assert zero_unused["remaining"] == 0.0
    assert zero_unused["status"] == "zero_budget"
    assert zero_unused["warning"] is False

    zero_spent = budget_service.calculate_budget_status(0, 500)
    assert zero_spent["utilization_pct"] is None
    assert zero_spent["remaining"] == -500.0
    assert zero_spent["status"] == "exceeded"
    assert zero_spent["warning"] is True

    with pytest.raises(ValidationError):
        budget_service.calculate_budget_status(-100, 50)
