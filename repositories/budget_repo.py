"""SQLite repository for user-owned budgets."""

import sqlite3
from typing import List, Optional


_BASE_SELECT = """
    SELECT
        b.id,
        b.user_id,
        b.category_id,
        c.name AS category_name,
        b.period_type,
        b.amount,
        b.savings_target,
        b.created_at
    FROM budgets b
    LEFT JOIN categories c ON b.category_id = c.id AND c.user_id = b.user_id
"""


def create_budget(
    conn: sqlite3.Connection,
    user_id: int,
    category_id: Optional[int],
    period_type: str,
    amount: float,
    savings_target: Optional[float] = None,
) -> dict:
    """Insert a budget owned by user_id and return the created record."""
    cur = conn.execute(
        """
        INSERT INTO budgets (user_id, category_id, period_type, amount, savings_target)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, category_id, period_type, amount, savings_target),
    )
    conn.commit()
    return get_budget_by_id(conn, user_id, cur.lastrowid)


def get_budget_by_id(
    conn: sqlite3.Connection, user_id: int, budget_id: int
) -> Optional[dict]:
    """Fetch a budget only if it belongs to user_id."""
    row = conn.execute(
        _BASE_SELECT + " WHERE b.id = ? AND b.user_id = ?",
        (budget_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def find_matching_budget(
    conn: sqlite3.Connection,
    user_id: int,
    period_type: str,
    category_id: Optional[int],
) -> Optional[dict]:
    """Find an existing budget for the same user, period_type, and category (or overall)."""
    row = conn.execute(
        _BASE_SELECT + " WHERE b.user_id = ? AND b.period_type = ? AND b.category_id IS ?",
        (user_id, period_type, category_id),
    ).fetchone()
    return dict(row) if row else None


def list_budgets(conn: sqlite3.Connection, user_id: int) -> List[dict]:
    """Return all budgets belonging to user_id."""
    rows = conn.execute(
        _BASE_SELECT + " WHERE b.user_id = ? ORDER BY b.period_type ASC, c.name ASC, b.id ASC",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def update_budget(
    conn: sqlite3.Connection,
    user_id: int,
    budget_id: int,
    amount: float,
    savings_target: Optional[float] = None,
) -> Optional[dict]:
    """Update a budget owned by user_id. Returns updated record or None."""
    cur = conn.execute(
        """
        UPDATE budgets
        SET amount = ?, savings_target = ?
        WHERE id = ? AND user_id = ?
        """,
        (amount, savings_target, budget_id, user_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    return get_budget_by_id(conn, user_id, budget_id)


def delete_budget(conn: sqlite3.Connection, user_id: int, budget_id: int) -> bool:
    """Delete a budget owned by user_id. Returns True if deleted."""
    cur = conn.execute(
        "DELETE FROM budgets WHERE id = ? AND user_id = ?",
        (budget_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0
