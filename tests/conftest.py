"""Pytest fixtures providing isolated in-memory and temporary SQLite databases."""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import db


@pytest.fixture(autouse=True)
def isolated_jwt_secret(monkeypatch):
    """Ensure tests always use an isolated test-only JWT secret."""
    monkeypatch.setenv("JWT_SECRET", "pytest-isolated-test-secret-key-32bytes")


@pytest.fixture
def conn():
    """Provide a fresh in-memory SQLite database initialized with schema."""
    connection = db.get_connection(":memory:")
    db.init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def file_db_conn(tmp_path):
    """Provide a fresh temporary on-disk SQLite database (never finance.db/demo.db)."""
    db_file = tmp_path / "test_finance.db"
    connection = db.get_connection(db_file)
    db.init_db(connection)
    yield connection
    connection.close()
