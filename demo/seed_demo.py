"""Seed script that populates the application database with two clearly fictional users."""

import os
import sys
from pathlib import Path
from typing import Union

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import db
from repositories import user_repo
from services import (
    auth_service,
    budget_service,
    category_service,
    recurring_service,
    transaction_service,
)


DEFAULT_SEED_DB = PROJECT_ROOT / os.environ.get("FINANCE_DB_PATH", db.DEFAULT_DB_PATH)

DEMO_USERS = {
    "demo_ali": "AliDemo@123",
    "demo_sara": "SaraDemo@123",
}


def _reset_demo_user(conn, username: str) -> None:
    """Remove only the specified demo user's records so re-seeding never duplicates data."""
    existing = user_repo.get_user_by_username(conn, username)
    if not existing:
        return
    uid = existing["id"]
    conn.execute("DELETE FROM transactions WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM recurring_transactions WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM budgets WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM categories WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    conn.commit()


def seed_demo_database(db_path: Union[str, Path] = DEFAULT_SEED_DB) -> None:
    """Safely seed demo_ali and demo_sara into the single app DB without harming other users."""
    conn = db.get_connection(db_path)
    try:
        db.init_db(conn)
        for demo_username in DEMO_USERS:
            _reset_demo_user(conn, demo_username)

        # --- User 1: demo_ali ---
        auth_service.register_user(conn, "demo_ali", DEMO_USERS["demo_ali"])
        ali_token = auth_service.login_user(
            conn, "demo_ali", DEMO_USERS["demo_ali"]
        )["token"]
        category_service.add_category(conn, ali_token, "Hostel Rent")
        ali_cats = {
            c["name"]: c["id"] for c in category_service.list_categories(conn, ali_token)
        }

        ali_transactions = [
            # September 2026
            ("Salary", "income", 55000, "2026-09-01", "Part-time Lab Assistant Stipend"),
            ("Hostel Rent", "expense", 15000, "2026-09-03", "September hostel fee"),
            ("Food", "expense", 9200, "2026-09-12", "Cafeteria & groceries"),
            ("Transport", "expense", 4100, "2026-09-18", "Bus pass and rickshaw"),
            ("Education", "expense", 5500, "2026-09-22", "Semester textbooks"),
            ("Bills", "expense", 3200, "2026-09-25", "Mobile and internet bundle"),
            # October 2026
            ("Salary", "income", 55000, "2026-10-01", "Part-time Lab Assistant Stipend"),
            ("Hostel Rent", "expense", 15000, "2026-10-03", "October hostel fee"),
            ("Food", "expense", 10800, "2026-10-14", "Groceries and mess bill"),
            ("Transport", "expense", 4500, "2026-10-19", "Intercity coach ticket"),
            ("Shopping", "expense", 6400, "2026-10-23", "Winter jacket"),
            ("Bills", "expense", 3400, "2026-10-26", "Internet & utilities"),
            # November 2026
            ("Salary", "income", 58000, "2026-11-01", "Stipend + tutoring bonus"),
            ("Hostel Rent", "expense", 15000, "2026-11-03", "November hostel fee"),
            ("Food", "expense", 11400, "2026-11-11", "Monthly groceries & dining"),
            ("Education", "expense", 4200, "2026-11-16", "Hackathon workshop kit"),
            ("Transport", "expense", 3900, "2026-11-21", "Daily commute"),
            ("Other", "expense", 2800, "2026-11-27", "Printer ink and supplies"),
            # December 2026 (overspends Food budget of Rs. 12,000)
            ("Salary", "income", 58000, "2026-12-01", "December stipend"),
            ("Hostel Rent", "expense", 15000, "2026-12-02", "December hostel fee"),
            ("Food", "expense", 8500, "2026-12-03", "Monthly groceries"),
            ("Food", "expense", 6000, "2026-12-06", "Team hackathon meals & snacks"),
            ("Transport", "expense", 2600, "2026-12-07", "Campus shuttle & fuel"),
            ("Bills", "expense", 3500, "2026-12-08", "Fiber internet bill"),
        ]
        for cat_name, tx_type, amt, dt, desc in ali_transactions:
            transaction_service.add_transaction(
                conn, ali_token, ali_cats[cat_name], tx_type, amt, dt, desc
            )

        # Budgets for demo_ali (Food monthly budget Rs. 12,000 is overspent at Rs. 14,500)
        budget_service.create_budget(
            conn, ali_token, "monthly", 45000, category_id=None, savings_target=12000
        )
        budget_service.create_budget(
            conn, ali_token, "monthly", 12000, category_id=ali_cats["Food"]
        )
        budget_service.create_budget(
            conn, ali_token, "weekly", 6000, category_id=ali_cats["Food"]
        )
        recurring_service.create_recurring_transaction(
            conn,
            ali_token,
            ali_cats["Hostel Rent"],
            "expense",
            15000,
            "monthly",
            "2027-01-03",
            "Monthly hostel fee",
        )

        # --- User 2: demo_sara ---
        auth_service.register_user(conn, "demo_sara", DEMO_USERS["demo_sara"])
        sara_token = auth_service.login_user(
            conn, "demo_sara", DEMO_USERS["demo_sara"]
        )["token"]
        category_service.add_category(conn, sara_token, "Freelance")
        sara_cats = {
            c["name"]: c["id"]
            for c in category_service.list_categories(conn, sara_token)
        }

        sara_transactions = [
            # September 2026
            ("Freelance", "income", 70000, "2026-09-05", "UI design freelance project"),
            ("Food", "expense", 11000, "2026-09-10", "Home groceries"),
            ("Education", "expense", 12000, "2026-09-15", "Online Python certification"),
            ("Bills", "expense", 6500, "2026-09-20", "Electricity & Wi-Fi"),
            ("Transport", "expense", 4200, "2026-09-25", "Ride-hailing"),
            # October 2026
            ("Salary", "income", 65000, "2026-10-01", "Junior Developer salary"),
            ("Freelance", "income", 20000, "2026-10-18", "Landing page milestone"),
            ("Food", "expense", 12500, "2026-10-12", "Groceries & family dinner"),
            ("Shopping", "expense", 9800, "2026-10-20", "Desk lamp and headset"),
            ("Bills", "expense", 6800, "2026-10-26", "Utility bills"),
            # November 2026
            ("Salary", "income", 65000, "2026-11-01", "Junior Developer salary"),
            ("Education", "expense", 8000, "2026-11-09", "Reference books"),
            ("Food", "expense", 11800, "2026-11-15", "Weekly groceries"),
            ("Transport", "expense", 5100, "2026-11-22", "Fuel & maintenance"),
            ("Shopping", "expense", 7500, "2026-11-28", "Clothing"),
            # December 2026 (overspends Shopping budget of Rs. 5,000)
            ("Salary", "income", 65000, "2026-12-01", "December salary"),
            ("Food", "expense", 7400, "2026-12-04", "December groceries"),
            ("Shopping", "expense", 6800, "2026-12-05", "SSD upgrade"),
            ("Bills", "expense", 6200, "2026-12-07", "Home broadband & electricity"),
            ("Transport", "expense", 3100, "2026-12-08", "Commute expenses"),
        ]
        for cat_name, tx_type, amt, dt, desc in sara_transactions:
            transaction_service.add_transaction(
                conn, sara_token, sara_cats[cat_name], tx_type, amt, dt, desc
            )

        budget_service.create_budget(
            conn, sara_token, "monthly", 40000, category_id=None, savings_target=20000
        )
        budget_service.create_budget(
            conn, sara_token, "monthly", 5000, category_id=sara_cats["Shopping"]
        )
        recurring_service.create_recurring_transaction(
            conn,
            sara_token,
            sara_cats["Salary"],
            "income",
            65000,
            "monthly",
            "2027-01-01",
            "Monthly developer salary",
        )
    finally:
        conn.close()


if __name__ == "__main__":
    seed_demo_database()
    print(f"Seeded demo users into database at {DEFAULT_SEED_DB}")
