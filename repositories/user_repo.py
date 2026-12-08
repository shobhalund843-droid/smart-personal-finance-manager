"""SQLite repository for user records."""

import sqlite3
from typing import Optional


def create_user(conn: sqlite3.Connection, username: str, password_hash: str) -> dict:
    """Insert a new user and return the created record without password hash."""
    cur = conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, password_hash),
    )
    conn.commit()
    row = conn.execute(
        "SELECT id, username, created_at FROM users WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()
    return dict(row)


def get_user_by_username(conn: sqlite3.Connection, username: str) -> Optional[dict]:
    """Fetch a user record (including password_hash) by username."""
    row = conn.execute(
        "SELECT id, username, password_hash, created_at FROM users WHERE LOWER(username) = LOWER(?)",
        (username,),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> Optional[dict]:
    """Fetch a user record without password_hash by user_id."""
    row = conn.execute(
        "SELECT id, username, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None
