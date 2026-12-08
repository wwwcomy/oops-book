from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.database import connect_initialized
from app.services.auth import ABSOLUTE_SECONDS, IDLE_SECONDS, assign_admin

ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "catalog.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", ORIGIN)
    return TestClient(app, headers={"Origin": ORIGIN})


def register(client: TestClient, email: str, role: str = "student") -> None:
    assert client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "role": role},
    ).status_code == 201


def expected_catalog() -> dict[str, object]:
    primary = {"chinese", "math", "english"}
    middle = primary | {"biology", "history", "geography"}
    return {
        "grades": [
            {
                "number": grade,
                "subjects": sorted(
                    primary if grade <= 6 else middle if grade == 7
                    else middle | {"physics"} if grade == 8
                    else middle | {"physics", "chemistry"}
                ),
            }
            for grade in range(1, 13)
        ]
    }


def test_catalog_is_shared_and_read_only_for_all_roles(client: TestClient) -> None:
    register(client, "student@example.com")
    response = client.get("/api/catalog")
    assert response.status_code == 200
    assert response.json() == expected_catalog()
    assert client.post("/api/catalog", json={}).status_code == 405
    assert client.put("/api/catalog", json={}).status_code == 405
    client.cookies.clear()
    register(client, "parent@example.com", "parent")
    assert client.get("/api/catalog").json() == response.json()
    assign_admin("parent@example.com")
    assert client.get("/api/catalog").json() == response.json()


def test_catalog_requires_valid_session_and_does_not_renew(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.auth.current_time", lambda: now[0])
    assert client.get("/api/catalog").status_code == 401
    register(client, "student@example.com")
    token = client.cookies.get("oopsbook_session")
    assert token
    now[0] += 60
    response = client.get("/api/catalog")
    assert response.status_code == 200
    assert "set-cookie" not in response.headers
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT last_activity FROM sessions").fetchone()[0] == now[0] - 60
    assert client.post("/api/auth/logout", json={}).status_code == 200
    client.cookies.set("oopsbook_session", token, path="/api")
    assert client.get("/api/catalog").status_code == 401


@pytest.mark.parametrize("absolute", [False, True])
def test_catalog_rejects_sessions_at_expiry_boundaries(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, absolute: bool
) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.auth.current_time", lambda: now[0])
    register(client, "student@example.com")
    now[0] += ABSOLUTE_SECONDS if absolute else IDLE_SECONDS
    if absolute:
        with closing(connect_initialized()) as connection, connection:
            connection.execute("UPDATE sessions SET last_activity = ?", (now[0] - 1,))
    assert client.get("/api/catalog").status_code == 401
