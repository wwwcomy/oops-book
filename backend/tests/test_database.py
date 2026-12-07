import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import connect, connect_initialized
from app.main import app


def test_connect_uses_configured_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "data" / "test.sqlite3"
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(path))

    with closing(connect()) as connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)

    assert path.is_file()


def test_connect_surfaces_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path))

    with pytest.raises(sqlite3.OperationalError):
        connect()


def test_startup_and_health_do_not_create_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "data" / "test.sqlite3"
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(path))

    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}

    assert not path.exists()


def test_initialization_is_idempotent_and_concurrent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "nested" / "accounts.sqlite3"
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(path))

    def initialize() -> int:
        with closing(connect_initialized()) as connection:
            return connection.execute("PRAGMA user_version").fetchone()[0]

    with ThreadPoolExecutor(max_workers=4) as executor:
        assert list(executor.map(lambda _: initialize(), range(8))) == [1] * 8

    with closing(connect_initialized()) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"users", "sessions"} <= tables
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_initialization_rejects_unknown_schema_and_connection_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "accounts.sqlite3"
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(path))
    with closing(connect()) as connection:
        connection.execute("PRAGMA user_version = 2")
    with pytest.raises(RuntimeError, match="Unsupported database schema version"):
        connect_initialized()

    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path))
    with pytest.raises(sqlite3.OperationalError):
        connect_initialized()
