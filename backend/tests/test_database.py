import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database import connect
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
