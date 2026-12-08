"""SQLite repository for user-owned recurring transaction templates."""

import sqlite3
from typing import List, Optional


_BASE_SELECT = """
    SELECT
        r.id,
        r.user_id,
        r.category_id,
        c.name AS category_name,
        r.type,
        r.amount,
        r.frequency,
        r.next_due_date,
        r.description,
        r.created_at
    FROM recurring_transactions r
    JOIN categories c ON r.category_id = c.id AND c.user_id = r.user_id
"""


def create_recurring(
    conn: sqlite3.Connection,
    user_id: int,
    category_id: int,
    tx_type: str,
    amount: float,
    frequency: str,
    next_due_date: str,
    description: str = "",
) -> dict:
    """Insert a recurring transaction template owned by user_id."""
    cur = conn.execute(
        """
        INSERT INTO recurring_transactions
            (user_id, category_id, type, amount, frequency, next_due_date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, category_id, tx_type, amount, frequency, next_due_date, description),
    )
    conn.commit()
    return get_recurring_by_id(conn, user_id, cur.lastrowid)


def get_recurring_by_id(
    conn: sqlite3.Connection, user_id: int, recurring_id: int
) -> Optional[dict]:
    """Fetch one recurring transaction only if owned by user_id."""
    row = conn.execute(
        _BASE_SELECT + " WHERE r.id = ? AND r.user_id = ?",
        (recurring_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def list_recurring(conn: sqlite3.Connection, user_id: int) -> List[dict]:
    """Return all recurring transactions belonging to user_id."""
    rows = conn.execute(
        _BASE_SELECT + " WHERE r.user_id = ? ORDER BY r.next_due_date ASC, r.id ASC",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def update_next_due_date(
    conn: sqlite3.Connection, user_id: int, recurring_id: int, next_due_date: str
) -> Optional[dict]:
    """Advance next_due_date for a user-owned recurring transaction."""
    cur = conn.execute(
        """
        UPDATE recurring_transactions
        SET next_due_date = ?
        WHERE id = ? AND user_id = ?
        """,
        (next_due_date, recurring_id, user_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    return get_recurring_by_id(conn, user_id, recurring_id)


def delete_recurring(
    conn: sqlite3.Connection, user_id: int, recurring_id: int
) -> bool:
    """Delete a recurring transaction owned by user_id."""
    cur = conn.execute(
        "DELETE FROM recurring_transactions WHERE id = ? AND user_id = ?",
        (recurring_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0
