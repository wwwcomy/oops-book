import hashlib
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.database import connect_initialized
from app.services.auth import (
    ABSOLUTE_SECONDS,
    IDLE_SECONDS,
    NotAuthenticatedError,
    validate_session,
)

ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "accounts.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", ORIGIN)
    return TestClient(app, headers={"Origin": ORIGIN})


@pytest.mark.parametrize("role", ["student", "parent"])
def test_registration_creates_account_and_session(client: TestClient, role: str) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "User@Example.com", "password": "password123", "role": role},
    )
    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "user@example.com", "role": role}
    assert client.cookies.get("oopsbook_session")
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 1


def test_duplicate_registration_does_not_replace_account(client: TestClient) -> None:
    request = {"email": "user@example.com", "password": "password123", "role": "student"}
    assert client.post("/api/auth/register", json=request).status_code == 201
    request["email"] = "USER@EXAMPLE.COM"
    assert client.post("/api/auth/register", json=request).status_code == 409
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 1


def test_unrelated_registration_integrity_error_is_not_reported_as_duplicate(
    client: TestClient,
) -> None:
    with closing(connect_initialized()) as connection, connection:
        connection.execute(
            """
            CREATE TRIGGER prevent_registration BEFORE INSERT ON users
            BEGIN SELECT RAISE(ABORT, 'storage constraint failed'); END
            """
        )
    with pytest.raises(sqlite3.IntegrityError, match="storage constraint failed"):
        client.post(
            "/api/auth/register",
            json={"email": "user@example.com", "password": "password123", "role": "student"},
        )
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "bad", "password": "password123", "role": "student"},
        {"email": "user@example.com", "password": "short", "role": "parent"},
        {"email": "user@example.com", "password": "password123", "role": "administrator"},
    ],
)
def test_invalid_registration_creates_no_account_or_session(
    client: TestClient, payload: dict[str, str]
) -> None:
    assert client.post("/api/auth/register", json=payload).status_code == 422
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0


def test_login_uses_generic_errors_and_creates_session(client: TestClient) -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "password123", "role": "student"},
    ).status_code == 201
    client.cookies.clear()
    errors = [
        client.post("/api/auth/login", json={"email": email, "password": password})
        for email, password in [
            ("user@example.com", "wrong"),
            ("missing@example.com", "wrong"),
            ("invalid", "wrong"),
        ]
    ]
    assert all(response.status_code == 401 for response in errors)
    assert all(response.json() == {"detail": "Invalid email or password"} for response in errors)
    assert not client.cookies
    response = client.post(
        "/api/auth/login", json={"email": "USER@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"
    assert client.cookies.get("oopsbook_session")


@pytest.mark.parametrize("error_type", [sqlite3.OperationalError, sqlite3.IntegrityError])
def test_registration_rolls_back_if_session_creation_fails(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, error_type: type[sqlite3.Error]
) -> None:
    def fail_session(*args: object) -> tuple[str, float]:
        raise error_type("session storage failed")

    monkeypatch.setattr("app.services.auth._create_session", fail_session)
    with pytest.raises(error_type, match="session storage failed"):
        client.post(
            "/api/auth/register",
            json={"email": "user@example.com", "password": "password123", "role": "student"},
        )
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 0


def register(client: TestClient, email: str = "user@example.com") -> str:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "role": "student"},
    )
    assert response.status_code == 201
    token = client.cookies.get("oopsbook_session")
    assert token
    return token


@pytest.mark.parametrize("expiry", ["invalid", "revoked", "idle", "absolute"])
def test_nonrenewing_session_identity(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, expiry: str
) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.auth.current_time", lambda: now[0])
    token = register(client)
    now[0] += 60
    assert validate_session(token) == 1
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT last_activity FROM sessions").fetchone()[0] == now[0] - 60

    if expiry == "invalid":
        token = "invalid"
    elif expiry == "revoked":
        assert client.post("/api/auth/logout", json={}).status_code == 200
    elif expiry == "idle":
        now[0] += IDLE_SECONDS
    else:
        now[0] += ABSOLUTE_SECONDS
        with closing(connect_initialized()) as connection, connection:
            connection.execute("UPDATE sessions SET last_activity = ?", (now[0] - 1,))
    with pytest.raises(NotAuthenticatedError):
        validate_session(token)


def test_session_cookie_digest_restart_and_isolation(client: TestClient) -> None:
    token = register(client)
    with closing(connect_initialized()) as connection:
        digest = connection.execute("SELECT token_hash FROM sessions").fetchone()[0]
        assert digest == hashlib.sha256(token.encode("ascii")).hexdigest()
        assert digest != token
    with TestClient(app, headers={"Origin": ORIGIN}, cookies=client.cookies) as restarted:
        response = restarted.post("/api/auth/session", json={})
        assert response.json()["email"] == "user@example.com"
        cookie = response.headers["set-cookie"].lower()
        assert "httponly" in cookie
        assert "samesite=strict" in cookie
        assert "path=/api" in cookie
        assert "secure" not in cookie
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        register(other, "other@example.com")
        assert other.post("/api/auth/session", json={}).json()["email"] == "other@example.com"
        assert client.post("/api/auth/session", json={}).json()["email"] == "user@example.com"


def test_session_renews_until_absolute_limit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.auth.current_time", lambda: now[0])
    register(client)
    for day in (29, 58, 87, 116, 145, 174):
        now[0] = 1_700_000_000.0 + day * 86400
        response = client.post("/api/auth/session", json={})
        assert response.status_code == 200
    assert "Max-Age=518400" in response.headers["set-cookie"]
    now[0] = 1_700_000_000.0 + ABSOLUTE_SECONDS
    assert client.post("/api/auth/session", json={}).status_code == 401


def test_session_expires_at_exact_inactivity_boundary(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.auth.current_time", lambda: now[0])
    register(client)
    now[0] += IDLE_SECONDS
    assert client.post("/api/auth/session", json={}).status_code == 401


def test_logout_revokes_and_invalid_cookies_are_rejected(client: TestClient) -> None:
    token = register(client)
    assert client.post("/api/auth/logout", json={}).status_code == 200
    client.cookies.set("oopsbook_session", token, path="/api")
    assert client.post("/api/auth/session", json={}).status_code == 401
    client.cookies.clear()
    client.cookies.set("oopsbook_session", "invalid", path="/api")
    assert client.post("/api/auth/session", json={}).status_code == 401


def test_revocation_cannot_be_undone_by_concurrent_session_check(client: TestClient) -> None:
    token = register(client)
    started = threading.Event()

    def check_session() -> int:
        started.set()
        return client.post("/api/auth/session", json={}).status_code

    with closing(connect_initialized()) as connection, ThreadPoolExecutor(max_workers=1) as pool:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256(token.encode()).hexdigest(),)
        )
        result = pool.submit(check_session)
        assert started.wait(timeout=5)
        connection.commit()
        assert result.result(timeout=5) == 401
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/auth/register", {"email": "new@example.com", "password": "password123", "role": "parent"}),
        ("/api/auth/login", {"email": "user@example.com", "password": "password123"}),
        ("/api/auth/session", {}),
        ("/api/auth/logout", {}),
    ],
)
def test_state_changes_require_trusted_origin_and_json(
    client: TestClient, path: str, payload: dict[str, str]
) -> None:
    register(client)
    with closing(connect_initialized()) as connection:
        before = (
            connection.execute("SELECT count(*) FROM users").fetchone()[0],
            connection.execute("SELECT count(*), max(last_activity) FROM sessions").fetchone(),
        )
    assert client.post(path, json=payload, headers={"Origin": "http://attacker.example"}).status_code == 403
    with TestClient(app, cookies=client.cookies) as no_origin:
        assert no_origin.post(path, json=payload).status_code == 403
    assert client.post(path, content="{}", headers={"Content-Type": "text/plain"}).status_code == 415
    with closing(connect_initialized()) as connection:
        after = (
            connection.execute("SELECT count(*) FROM users").fetchone()[0],
            connection.execute("SELECT count(*), max(last_activity) FROM sessions").fetchone(),
        )
    assert after == before


def test_https_sessions_use_secure_cookies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "https.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", "https://family.example")
    with TestClient(app, base_url="https://family.example", headers={"Origin": "https://family.example"}) as client:
        response = client.post(
            "/api/auth/register",
            json={"email": "user@example.com", "password": "password123", "role": "student"},
        )
        assert response.status_code == 201
        assert "secure" in response.headers["set-cookie"].lower()
        assert client.post("/api/auth/session", json={}).status_code == 200
        assert "secure" in client.post("/api/auth/logout", json={}).headers["set-cookie"].lower()


def test_insecure_non_loopback_origin_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "http.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", "http://192.168.1.20")
    with (
        TestClient(app, headers={"Origin": "http://192.168.1.20"}) as client,
        pytest.raises(RuntimeError, match="requires an HTTPS"),
    ):
        client.post(
            "/api/auth/register",
            json={"email": "user@example.com", "password": "password123", "role": "student"},
        )
