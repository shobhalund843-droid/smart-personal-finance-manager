"""Unit and ownership tests for recurring transactions and occurrence rules."""

import pytest

from services import auth_service, category_service, recurring_service, transaction_service
from services.exceptions import NotFoundError, ValidationError


def test_weekly_expected_occurrences():
    dates = recurring_service.generate_expected_occurrences(
        "2026-12-01", "weekly", "2026-12-25"
    )
    assert dates == [
        "2026-12-01",
        "2026-12-08",
        "2026-12-15",
        "2026-12-22",
    ]


def test_monthly_expected_occurrences_clamps_month_end_and_leap_year():
    non_leap = recurring_service.generate_expected_occurrences(
        "2026-01-31", "monthly", "2026-04-30"
    )
    assert non_leap == [
        "2026-01-31",
        "2026-02-28",
        "2026-03-31",
        "2026-04-30",
    ]

    leap = recurring_service.generate_expected_occurrences(
        "2024-01-31", "monthly", "2024-03-31"
    )
    assert leap == [
        "2024-01-31",
        "2024-02-29",
        "2024-03-31",
    ]


def test_recurring_validation_and_posting_and_isolation(conn):
    auth_service.register_user(conn, "rec_alice", "Pass1234")
    auth_service.register_user(conn, "rec_bob", "Pass1234")
    tok_a = auth_service.login_user(conn, "rec_alice", "Pass1234")["token"]
    tok_b = auth_service.login_user(conn, "rec_bob", "Pass1234")["token"]

    cats_a = {c["name"]: c["id"] for c in category_service.list_categories(conn, tok_a)}

    with pytest.raises(ValidationError):
        recurring_service.create_recurring_transaction(
            conn, tok_a, cats_a["Bills"], "expense", 1000, "daily", "2026-12-01"
        )
    with pytest.raises(ValidationError):
        recurring_service.create_recurring_transaction(
            conn, tok_a, cats_a["Bills"], "expense", 0, "monthly", "2026-12-01"
        )

    rec = recurring_service.create_recurring_transaction(
        conn,
        tok_a,
        cats_a["Bills"],
        "expense",
        2500,
        "weekly",
        "2026-12-01",
        "Weekly internet",
    )

    preview = recurring_service.list_recurring_with_preview(
        conn, tok_a, until_date="2026-12-15"
    )
    assert preview[0]["expected_occurrences"] == [
        "2026-12-01",
        "2026-12-08",
        "2026-12-15",
    ]

    posted = recurring_service.post_due_occurrences(conn, tok_a, as_of_date="2026-12-08")
    assert len(posted) == 2
    assert [t["date"] for t in posted] == ["2026-12-01", "2026-12-08"]

    updated_preview = recurring_service.list_recurring_with_preview(
        conn, tok_a, until_date="2026-12-20"
    )
    assert updated_preview[0]["next_due_date"] == "2026-12-15"
    assert updated_preview[0]["expected_occurrences"] == ["2026-12-15"]
    assert len(transaction_service.list_transactions(conn, tok_a)) == 2

    # Bob cannot see or delete Alice's recurring transaction
    assert recurring_service.list_recurring_with_preview(conn, tok_b) == []
    with pytest.raises(NotFoundError):
        recurring_service.delete_recurring_transaction(conn, tok_b, rec["id"])
