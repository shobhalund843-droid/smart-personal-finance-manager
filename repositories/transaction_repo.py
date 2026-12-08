"""SQLite repository for user-owned income and expense transactions."""

import sqlite3
from typing import List, Optional


_BASE_SELECT = """
    SELECT
        t.id,
        t.user_id,
        t.category_id,
        c.name AS category_name,
        t.type,
        t.amount,
        t.date,
        t.description,
        t.created_at
    FROM transactions t
    JOIN categories c ON t.category_id = c.id AND c.user_id = t.user_id
"""


def create_transaction(
    conn: sqlite3.Connection,
    user_id: int,
    category_id: int,
    tx_type: str,
    amount: float,
    date_str: str,
    description: str = "",
) -> dict:
    """Insert a transaction owned by user_id and return the persisted record."""
    cur = conn.execute(
        """
        INSERT INTO transactions (user_id, category_id, type, amount, date, description)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, category_id, tx_type, amount, date_str, description),
    )
    conn.commit()
    return get_transaction_by_id(conn, user_id, cur.lastrowid)


def get_transaction_by_id(
    conn: sqlite3.Connection, user_id: int, tx_id: int
) -> Optional[dict]:
    """Fetch a single transaction only if owned by user_id."""
    row = conn.execute(
        _BASE_SELECT + " WHERE t.id = ? AND t.user_id = ?",
        (tx_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def list_transactions(
    conn: sqlite3.Connection,
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tx_type: Optional[str] = None,
    category_id: Optional[int] = None,
) -> List[dict]:
    """List transactions for user_id with optional date, type, and category filters."""
    clauses = ["t.user_id = ?"]
    params: list = [user_id]

    if start_date is not None:
        clauses.append("t.date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("t.date <= ?")
        params.append(end_date)
    if tx_type is not None:
        clauses.append("t.type = ?")
        params.append(tx_type)
    if category_id is not None:
        clauses.append("t.category_id = ?")
        params.append(category_id)

    sql = (
        _BASE_SELECT
        + " WHERE "
        + " AND ".join(clauses)
        + " ORDER BY t.date DESC, t.id DESC"
    )
    rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def update_transaction(
    conn: sqlite3.Connection,
    user_id: int,
    tx_id: int,
    category_id: int,
    tx_type: str,
    amount: float,
    date_str: str,
    description: str,
) -> Optional[dict]:
    """Update a transaction owned by user_id. Returns updated record or None."""
    cur = conn.execute(
        """
        UPDATE transactions
        SET category_id = ?, type = ?, amount = ?, date = ?, description = ?
        WHERE id = ? AND user_id = ?
        """,
        (category_id, tx_type, amount, date_str, description, tx_id, user_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    return get_transaction_by_id(conn, user_id, tx_id)


def delete_transaction(conn: sqlite3.Connection, user_id: int, tx_id: int) -> bool:
    """Delete a transaction owned by user_id. Returns True if deleted."""
    cur = conn.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (tx_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0


def sum_expenses_for_period(
    conn: sqlite3.Connection,
    user_id: int,
    start_date: str,
    end_date: str,
    category_id: Optional[int] = None,
) -> float:
    """Return total expense amount for user_id in [start_date, end_date]."""
    clauses = [
        "user_id = ?",
        "type = 'expense'",
        "date >= ?",
        "date <= ?",
    ]
    params: list = [user_id, start_date, end_date]
    if category_id is not None:
        clauses.append("category_id = ?")
        params.append(category_id)

    sql = "SELECT COALESCE(SUM(amount), 0.0) AS total FROM transactions WHERE " + " AND ".join(
        clauses
    )
    row = conn.execute(sql, params).fetchone()
    return float(row["total"]) if row else 0.0
