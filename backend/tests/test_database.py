import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.database import (
    DEFAULT_DATABASE_PATH,
    connect,
    connect_initialized,
    initialize_catalog,
)


def test_default_database_path_remains_in_backend_data() -> None:
    assert DEFAULT_DATABASE_PATH == Path(__file__).resolve().parents[1] / "data" / "oopsbook.sqlite3"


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
        assert list(executor.map(lambda _: initialize(), range(8))) == [3] * 8

    with closing(connect_initialized()) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"users", "sessions", "grades", "subjects", "grade_subjects", "mistakes"} <= tables
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_initialization_rejects_unknown_schema_and_connection_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "accounts.sqlite3"
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(path))
    with closing(connect()) as connection:
        connection.execute("PRAGMA user_version = 4")
    with pytest.raises(RuntimeError, match="Unsupported database schema version"):
        connect_initialized()

    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path))
    with pytest.raises(sqlite3.OperationalError):
        connect_initialized()


def test_catalog_contains_exact_grade_subject_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "catalog.sqlite3"))
    with closing(connect_initialized()) as connection:
        grades = [row[0] for row in connection.execute("SELECT number FROM grades ORDER BY number")]
        subjects = {row[0] for row in connection.execute("SELECT code FROM subjects")}
        pairs = connection.execute("SELECT grade_number, subject_code FROM grade_subjects").fetchall()
    assert grades == list(range(1, 13))
    base = {"chinese", "math", "english"}
    middle = base | {"biology", "history", "geography"}
    assert subjects == middle | {"physics", "chemistry"}
    assert {
        grade: {subject for number, subject in pairs if number == grade} for grade in grades
    } == {
        **dict.fromkeys(range(1, 7), base),
        7: middle,
        8: middle | {"physics"},
        **dict.fromkeys(range(9, 13), subjects),
    }


def create_version_one_database() -> None:
    with closing(connect()) as connection, connection:
        connection.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, "
            "password_hash TEXT NOT NULL, role TEXT NOT NULL, created_at REAL NOT NULL)"
        )
        connection.execute(
            "CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL "
            "REFERENCES users(id) ON DELETE CASCADE, created_at REAL NOT NULL, "
            "last_activity REAL NOT NULL)"
        )
        connection.execute(
            "INSERT INTO users VALUES (1, 'user@example.com', 'password-hash', 'student', 1)"
        )
        connection.execute("INSERT INTO sessions VALUES ('token-hash', 1, 2, 3)")
        connection.execute("PRAGMA user_version = 1")


def test_upgrade_preserves_accounts_and_sessions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "old.sqlite3"))
    create_version_one_database()
    with closing(connect_initialized()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute("SELECT * FROM users").fetchone() == (
            1, "user@example.com", "password-hash", "student", 1.0,
        )
        assert connection.execute("SELECT * FROM sessions").fetchone() == (
            "token-hash", 1, 2.0, 3.0,
        )
        assert connection.execute("SELECT count(*) FROM grades").fetchone()[0] == 12


def create_version_two_database() -> None:
    create_version_one_database()
    with closing(connect()) as connection, connection:
        initialize_catalog(connection)
        connection.execute("PRAGMA user_version = 2")


def test_upgrade_from_version_two_preserves_data_and_checks_mistake_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "v2.sqlite3"))
    create_version_two_database()
    with closing(connect_initialized()) as connection, connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM grades").fetchone()[0] == 12
        sql = (
            "INSERT INTO mistakes (owner_id, grade_number, subject_code, question_type, "
            "question, content, status) VALUES (?, ?, ?, 'short-answer', 'Question', '{}', 'active')"
        )
        connection.execute(sql, (1, 1, "math"))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(sql, (1, 1, "physics"))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(sql, (999, 1, "math"))


def test_failed_mistake_migration_rolls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "v2.sqlite3"))
    create_version_two_database()

    def fail_migration(connection: sqlite3.Connection) -> None:
        connection.execute("CREATE TABLE mistakes (id INTEGER PRIMARY KEY)")
        raise sqlite3.OperationalError("mistake migration failed")

    monkeypatch.setattr("app.repositories.database.initialize_mistakes", fail_migration)
    with pytest.raises(sqlite3.OperationalError, match="mistake migration failed"):
        connect_initialized()
    with closing(connect()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM grades").fetchone()[0] == 12
        assert connection.execute(
            "SELECT count(*) FROM sqlite_master WHERE name = 'mistakes'"
        ).fetchone()[0] == 0


def test_failed_catalog_migration_rolls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "old.sqlite3"))
    create_version_one_database()

    def fail_migration(connection: sqlite3.Connection) -> None:
        connection.execute("CREATE TABLE grades (number INTEGER PRIMARY KEY)")
        raise sqlite3.OperationalError("migration failed")

    monkeypatch.setattr("app.repositories.database.initialize_catalog", fail_migration)
    with pytest.raises(sqlite3.OperationalError, match="migration failed"):
        connect_initialized()
    with closing(connect()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 1
        assert connection.execute(
            "SELECT count(*) FROM sqlite_master WHERE name = 'grades'"
        ).fetchone()[0] == 0
