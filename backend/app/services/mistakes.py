import json
import time

from app.repositories import mistakes
from app.repositories.database import transaction
from app.schemas.mistakes import Mistake, MistakeInput, MistakeSummary

RECYCLE_SECONDS = 30 * 24 * 60 * 60


class MistakeNotFoundError(Exception):
    pass


class InvalidClassificationError(Exception):
    pass


def _detail(row: mistakes.MistakeRow) -> Mistake:
    mistake_id, grade, subject, question_type, question, content, explanation, source = row
    parsed_content = json.loads(content)
    if not isinstance(parsed_content, dict) or parsed_content.get("type") != question_type:
        raise ValueError("Stored mistake content does not match its type")
    return Mistake.model_validate({
        "id": mistake_id, "grade_number": grade, "subject_code": subject,
        "question": question, "content": parsed_content, "explanation": explanation, "source": source,
    })


def _summary(row: mistakes.SummaryRow) -> MistakeSummary:
    mistake_id, grade, subject, question_type, question, deleted_at = row
    return MistakeSummary.model_validate({
        "id": mistake_id, "grade_number": grade, "subject_code": subject,
        "question_type": question_type, "question": question, "deleted_at": deleted_at,
    })


def create(owner_id: int, data: MistakeInput) -> Mistake:
    with transaction(immediate=True) as connection:
        if not mistakes.classification_exists(connection, data.grade_number, data.subject_code):
            raise InvalidClassificationError
        mistake_id = mistakes.create(connection, owner_id, data)
        row = mistakes.active(connection, owner_id, mistake_id)
        if row is None:
            raise RuntimeError("New mistake not found")
        return _detail(row)


def get(owner_id: int, mistake_id: int) -> Mistake:
    with transaction() as connection:
        row = mistakes.active(connection, owner_id, mistake_id)
        if row is None:
            raise MistakeNotFoundError
        return _detail(row)


def list_active(owner_id: int, grade: int, subject: str) -> list[MistakeSummary]:
    with transaction() as connection:
        return [_summary(row) for row in mistakes.active_list(connection, owner_id, grade, subject)]


def update(owner_id: int, mistake_id: int, data: MistakeInput) -> Mistake:
    with transaction(immediate=True) as connection:
        if mistakes.active(connection, owner_id, mistake_id) is None:
            raise MistakeNotFoundError
        if not mistakes.classification_exists(connection, data.grade_number, data.subject_code):
            raise InvalidClassificationError
        if not mistakes.update(connection, owner_id, mistake_id, data):
            raise MistakeNotFoundError
        row = mistakes.active(connection, owner_id, mistake_id)
        if row is None:
            raise RuntimeError("Updated mistake not found")
        return _detail(row)


def current_time() -> float:
    return time.time()


def list_recycled(owner_id: int) -> list[MistakeSummary]:
    with transaction() as connection:
        rows = mistakes.recycled_list(connection, owner_id, current_time() - RECYCLE_SECONDS)
        return [_summary(row) for row in rows]


def recycle(owner_id: int, mistake_id: int) -> None:
    with transaction(immediate=True) as connection:
        if not mistakes.recycle(connection, owner_id, mistake_id, current_time()):
            raise MistakeNotFoundError


def restore(owner_id: int, mistake_id: int) -> None:
    with transaction(immediate=True) as connection:
        if not mistakes.restore(connection, owner_id, mistake_id, current_time() - RECYCLE_SECONDS):
            raise MistakeNotFoundError


def permanently_delete(owner_id: int, mistake_id: int) -> None:
    with transaction(immediate=True) as connection:
        if not mistakes.permanently_delete(
            connection, owner_id, mistake_id, current_time() - RECYCLE_SECONDS
        ):
            raise MistakeNotFoundError
