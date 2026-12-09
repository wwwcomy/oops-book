from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.database import connect_initialized
from app.services.auth import assign_admin
from app.services.mistakes import RECYCLE_SECONDS

ORIGIN = "http://127.0.0.1:5173"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "mistakes.sqlite3"))
    monkeypatch.setenv("OOPSBOOK_PUBLIC_ORIGIN", ORIGIN)
    return TestClient(app, headers={"Origin": ORIGIN})


def register(client: TestClient, email: str) -> None:
    assert client.post("/api/auth/register", json={
        "email": email, "password": "password123", "role": "parent",
    }).status_code == 201


def question() -> dict[str, object]:
    return {
        "grade_number": 1, "subject_code": "math", "question": "测试题",
        "content": {"type": "short-answer", "answer": "参考答案", "original_answer": "原答案"},
        "explanation": "解析", "source": "试卷",
    }


def test_mistake_api_crud_and_retention(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr("app.services.mistakes.current_time", lambda: now[0])
    assert client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).status_code == 401
    assert client.post("/api/mistakes", json=question()).status_code == 401
    register(client, "owner@example.com")
    response = client.post("/api/mistakes", json=question())
    assert response.status_code == 201
    saved = response.json()
    mistake_id = saved["id"]
    assert client.get(f"/api/mistakes/{mistake_id}").json() == saved
    listed = client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).json()
    assert len(listed) == 1
    assert listed[0]["question"] == "测试题"
    assert "content" not in listed[0] and "参考答案" not in str(listed)
    moved = {**question(), "grade_number": 8, "subject_code": "physics"}
    assert client.put(f"/api/mistakes/{mistake_id}", json=moved).status_code == 200
    invalid = {**question(), "subject_code": "physics"}
    assert client.put(f"/api/mistakes/{mistake_id}", json=invalid).status_code == 422
    assert client.get(f"/api/mistakes/{mistake_id}").json()["grade_number"] == 8
    assert client.post(f"/api/mistakes/{mistake_id}/recycle", json={}).status_code == 204
    assert client.get(f"/api/mistakes/{mistake_id}").status_code == 404
    assert client.get("/api/mistakes/recycle-bin").json()[0]["id"] == mistake_id
    assert client.post(f"/api/mistakes/{mistake_id}/restore", json={}).status_code == 204
    assert client.post(f"/api/mistakes/{mistake_id}/recycle", json={}).status_code == 204
    now[0] += RECYCLE_SECONDS
    assert client.get("/api/mistakes/recycle-bin").json() == []
    assert client.post(f"/api/mistakes/{mistake_id}/restore", json={}).status_code == 404
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT count(*) FROM mistakes").fetchone()[0] == 1


def test_mistake_api_isolated_for_other_accounts_and_administrator(client: TestClient) -> None:
    register(client, "owner@example.com")
    mistake_id = client.post("/api/mistakes", json=question()).json()["id"]
    client.cookies.clear()
    register(client, "other@example.com")
    assign_admin("other@example.com")
    assert client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).json() == []
    assert client.get("/api/mistakes/recycle-bin").json() == []
    for method, path, body in [
        ("GET", f"/api/mistakes/{mistake_id}", None),
        ("PUT", f"/api/mistakes/{mistake_id}", question()),
        ("POST", f"/api/mistakes/{mistake_id}/recycle", {}),
        ("POST", f"/api/mistakes/{mistake_id}/restore", {}),
        ("POST", f"/api/mistakes/{mistake_id}/permanent-delete", {}),
    ]:
        assert client.request(method, path, json=body).status_code == 404


def test_mutations_require_same_origin_and_json(client: TestClient) -> None:
    register(client, "owner@example.com")
    assert client.post("/api/mistakes", json=question(), headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/mistakes", content="{}", headers={"Content-Type": "text/plain"}).status_code == 415
    assert client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).json() == []


def test_permanent_deletion_not_accessible(client: TestClient) -> None:
    register(client, "owner@example.com")
    mistake_id = client.post("/api/mistakes", json=question()).json()["id"]
    assert client.post(f"/api/mistakes/{mistake_id}/recycle", json={}).status_code == 204
    assert client.post(f"/api/mistakes/{mistake_id}/permanent-delete", json={}).status_code == 204
    assert client.get(f"/api/mistakes/{mistake_id}").status_code == 404
    assert client.post(f"/api/mistakes/{mistake_id}/restore", json={}).status_code == 404
    assert client.get("/api/mistakes/recycle-bin").json() == []


def test_reads_do_not_renew_session(client: TestClient) -> None:
    register(client, "owner@example.com")
    mistake_id = client.post("/api/mistakes", json=question()).json()["id"]
    with closing(connect_initialized()) as connection:
        before = connection.execute("SELECT last_activity FROM sessions").fetchone()[0]
    assert client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).status_code == 200
    assert client.get(f"/api/mistakes/{mistake_id}").status_code == 200
    assert client.get("/api/mistakes/recycle-bin").status_code == 200
    with closing(connect_initialized()) as connection:
        assert connection.execute("SELECT last_activity FROM sessions").fetchone()[0] == before


def test_documented_request_and_response(client: TestClient) -> None:
    register(client, "owner@example.com")
    data = {
        "grade_number": 1,
        "subject_code": "math",
        "question": "What is 2 + 2?",
        "content": {"type": "short-answer", "answer": "4", "original_answer": "5"},
        "explanation": "Add the two numbers.",
        "source": "Worksheet",
    }
    response = client.post("/api/mistakes", json=data)
    assert response.status_code == 201
    assert response.json() == {"id": response.json()["id"], **data}
    summary = client.get("/api/mistakes", params={"grade_number": 1, "subject_code": "math"}).json()
    assert summary == [{
        "id": response.json()["id"], "grade_number": 1, "subject_code": "math",
        "question": "What is 2 + 2?", "question_type": "short-answer", "deleted_at": None,
    }]
