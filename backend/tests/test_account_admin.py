import os
import pty
import select
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.account_admin import main, reset_password
from app.main import app
from app.repositories.database import connect_initialized

ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "accounts.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", ORIGIN)
    return TestClient(app, headers={"Origin": ORIGIN})


def test_local_operator_assigns_admin_to_existing_account(client: TestClient) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    result = subprocess.run(
        [sys.executable, "-m", "app.account_admin", "assign-admin", "USER@example.com"],
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT role FROM users").fetchone()[0] == "administrator"
    assert client.post("/api/auth/session", json={}).json()["role"] == "administrator"
    assert client.post("/api/auth/assign-admin", json={"email": "user@example.com"}).status_code == 404


def test_local_operator_reports_unknown_account(client: TestClient) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "app.account_admin", "assign-admin", "missing@example.com"],
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Account not found" in result.stderr
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 0


def test_reset_password_revokes_all_sessions_and_changes_credentials(client: TestClient) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        assert other.post(
            "/api/auth/login", json={"email": "user@example.com", "password": "password123"}
        ).status_code == 200
        reset_password("user@example.com", "new-password123")
        assert client.post("/api/auth/session", json={}).status_code == 401
        assert other.post("/api/auth/session", json={}).status_code == 401
        assert client.post(
            "/api/auth/login", json={"email": "user@example.com", "password": "password123"}
        ).status_code == 401
        assert client.post(
            "/api/auth/login", json={"email": "user@example.com", "password": "new-password123"}
        ).status_code == 200


def test_failed_reset_preserves_password_and_session(client: TestClient) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    with pytest.raises(ValueError, match="8 to 128"):
        reset_password("user@example.com", "short")
    with pytest.raises(ValueError, match="Account not found"):
        reset_password("missing@example.com", "new-password123")
    with closing(connect_initialized()) as connection, connection:
        connection.execute(
            """
            CREATE TRIGGER prevent_session_deletion BEFORE DELETE ON sessions
            BEGIN SELECT RAISE(ABORT, 'reset failed'); END
            """
        )
    with pytest.raises(sqlite3.IntegrityError, match="reset failed"):
        reset_password("user@example.com", "new-password123")
    assert client.post("/api/auth/session", json={}).status_code == 200
    assert client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "password123"}
    ).status_code == 200
    assert client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "new-password123"}
    ).status_code == 401


def test_password_reset_command_requires_terminal_and_uses_hidden_prompt(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    monkeypatch.setattr(sys, "argv", ["account_admin", "reset-password", "user@example.com"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert main() == 1
    assert "interactive terminal" in capsys.readouterr().err
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    passwords = iter(["new-password123", "new-password123"])
    monkeypatch.setattr("app.account_admin.getpass.getpass", lambda prompt: next(passwords))
    assert main() == 0
    output = capsys.readouterr()
    assert "new-password123" not in output.out + output.err


def test_documented_reset_command_with_terminal_and_disposable_database(
    client: TestClient,
) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    master, slave = pty.openpty()
    process = subprocess.Popen(
        [sys.executable, "-m", "app.account_admin", "reset-password", "user@example.com"],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        env=os.environ.copy(),
        start_new_session=True,
    )
    os.close(slave)
    output = b""

    def wait_for_prompt(prompt: bytes) -> None:
        nonlocal output
        while prompt not in output:
            ready, _, _ = select.select([master], [], [], 10)
            assert ready, f"Timed out waiting for {prompt!r}"
            output += os.read(master, 4096)

    try:
        wait_for_prompt(b"New password: ")
        os.write(master, b"new-password123\n")
        wait_for_prompt(b"Confirm new password: ")
        os.write(master, b"new-password123\n")
        wait_for_prompt(b"Account operation completed.")
        assert process.wait(timeout=10) == 0
        assert b"new-password123" not in output
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        os.close(master)
    assert client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "new-password123"}
    ).status_code == 200
