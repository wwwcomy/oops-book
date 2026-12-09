from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from app.repositories.database import connect_initialized
from app.schemas.mistakes import MistakeInput
from app.services import mistakes


@pytest.fixture(autouse=True)
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "mistakes.sqlite3"))
    with closing(connect_initialized()) as connection, connection:
        connection.executemany(
            "INSERT INTO users (id, email, password_hash, role, created_at) VALUES (?, ?, 'hash', 'student', 1)",
            [(1, "first@example.com"), (2, "second@example.com")],
        )


def question(grade: int = 1, subject: str = "math") -> MistakeInput:
    return MistakeInput.model_validate({
        "grade_number": grade, "subject_code": subject, "question": " 中文题目 ",
        "content": {"type": "short-answer", "answer": " 中文答案 ", "original_answer": "旧答案"},
        "explanation": "解析", "source": "试卷",
    })


def test_create_list_move_and_duplicate() -> None:
    first = mistakes.create(1, question())
    second = mistakes.create(1, question())
    other = mistakes.create(2, question())
    assert first.id != second.id
    assert [item.id for item in mistakes.list_active(1, 1, "math")] == [second.id, first.id]
    assert [item.id for item in mistakes.list_active(2, 1, "math")] == [other.id]
    assert mistakes.get(1, first.id).question == " 中文题目 "
    assert mistakes.get(1, first.id).content.model_dump()["answer"] == " 中文答案 "
    moved = mistakes.update(1, first.id, question(8, "physics"))
    assert moved.grade_number == 8
    assert [item.id for item in mistakes.list_active(1, 1, "math")] == [second.id]
    assert [item.id for item in mistakes.list_active(1, 8, "physics")] == [first.id]


def test_invalid_classification_and_other_owner_are_atomic() -> None:
    saved = mistakes.create(1, question())
    with pytest.raises(mistakes.InvalidClassificationError):
        mistakes.create(1, question(1, "physics"))
    with pytest.raises(mistakes.InvalidClassificationError):
        mistakes.update(1, saved.id, question(1, "physics"))
    with pytest.raises(mistakes.MistakeNotFoundError):
        mistakes.get(2, saved.id)
    with pytest.raises(mistakes.MistakeNotFoundError):
        mistakes.update(2, saved.id, question(8, "physics"))
    assert mistakes.get(1, saved.id) == saved


def test_recycle_restore_expiry_and_retained_data(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1_700_000_000.0]
    monkeypatch.setattr(mistakes, "current_time", lambda: now[0])
    saved = mistakes.create(1, question())
    mistakes.recycle(1, saved.id)
    assert mistakes.list_active(1, 1, "math") == []
    assert [item.id for item in mistakes.list_recycled(1)] == [saved.id]
    assert mistakes.list_recycled(2) == []
    with pytest.raises(mistakes.MistakeNotFoundError):
        mistakes.restore(2, saved.id)
    with pytest.raises(mistakes.MistakeNotFoundError):
        mistakes.get(1, saved.id)
    now[0] += mistakes.RECYCLE_SECONDS - 1
    mistakes.restore(1, saved.id)
    assert mistakes.get(1, saved.id) == saved
    mistakes.recycle(1, saved.id)
    now[0] += mistakes.RECYCLE_SECONDS
    assert mistakes.list_recycled(1) == []
    for action in (mistakes.get, mistakes.restore, mistakes.permanently_delete):
        with pytest.raises(mistakes.MistakeNotFoundError):
            action(1, saved.id)
    with closing(connect_initialized()) as connection:
        assert connection.execute(
            "SELECT status, question FROM mistakes WHERE id = ?", (saved.id,)
        ).fetchone() == ("recycled", " 中文题目 ")


def test_early_permanent_deletion_cannot_be_restored() -> None:
    saved = mistakes.create(1, question())
    mistakes.recycle(1, saved.id)
    mistakes.permanently_delete(1, saved.id)
    assert mistakes.list_recycled(1) == []
    for action in (mistakes.get, mistakes.restore, mistakes.permanently_delete):
        with pytest.raises(mistakes.MistakeNotFoundError):
            action(1, saved.id)
    with closing(connect_initialized()) as connection:
        assert connection.execute(
            "SELECT status, question FROM mistakes WHERE id = ?", (saved.id,)
        ).fetchone() == ("permanent", " 中文题目 ")


def test_competing_restore_and_permanent_delete_have_one_winner() -> None:
    saved = mistakes.create(1, question())
    mistakes.recycle(1, saved.id)

    def run(action: str) -> str:
        try:
            if action == "restore":
                mistakes.restore(1, saved.id)
            else:
                mistakes.permanently_delete(1, saved.id)
        except mistakes.MistakeNotFoundError:
            return "rejected"
        return "succeeded"

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(run, ["restore", "delete"])) == ["rejected", "succeeded"]
