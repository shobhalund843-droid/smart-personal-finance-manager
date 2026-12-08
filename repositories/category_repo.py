"""SQLite repository for user-owned categories."""

import sqlite3
from typing import List, Optional


def create_category(conn: sqlite3.Connection, user_id: int, name: str) -> dict:
    """Insert a category owned by user_id and return the created row."""
    cur = conn.execute(
        "INSERT INTO categories (user_id, name) VALUES (?, ?)",
        (user_id, name),
    )
    conn.commit()
    row = conn.execute(
        "SELECT id, user_id, name, created_at FROM categories WHERE id = ? AND user_id = ?",
        (cur.lastrowid, user_id),
    ).fetchone()
    return dict(row)


def list_categories(conn: sqlite3.Connection, user_id: int) -> List[dict]:
    """Return all categories belonging to user_id sorted alphabetically."""
    rows = conn.execute(
        "SELECT id, user_id, name, created_at FROM categories WHERE user_id = ? ORDER BY name ASC",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_category_by_id(
    conn: sqlite3.Connection, user_id: int, category_id: int
) -> Optional[dict]:
    """Return a category only if it belongs to user_id."""
    row = conn.execute(
        "SELECT id, user_id, name, created_at FROM categories WHERE id = ? AND user_id = ?",
        (category_id, user_id),
    ).fetchone()
    return dict(row) if row else None


def get_category_by_name(
    conn: sqlite3.Connection, user_id: int, name: str
) -> Optional[dict]:
    """Find a user's category by case-insensitive name."""
    row = conn.execute(
        "SELECT id, user_id, name, created_at FROM categories WHERE user_id = ? AND LOWER(name) = LOWER(?)",
        (user_id, name),
    ).fetchone()
    return dict(row) if row else None


def delete_category(conn: sqlite3.Connection, user_id: int, category_id: int) -> bool:
    """Delete a category owned by user_id. Returns True if a row was deleted."""
    cur = conn.execute(
        "DELETE FROM categories WHERE id = ? AND user_id = ?",
        (category_id, user_id),
    )
    conn.commit()
    return cur.rowcount > 0
