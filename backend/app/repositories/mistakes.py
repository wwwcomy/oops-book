import sqlite3

from app.schemas.mistakes import MistakeInput

MistakeRow = tuple[int, int, str, str, str, str, str | None, str | None]
SummaryRow = tuple[int, int, str, str, str, float | None]


def classification_exists(connection: sqlite3.Connection, grade: int, subject: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM grade_subjects WHERE grade_number = ? AND subject_code = ?",
        (grade, subject),
    ).fetchone() is not None


def create(connection: sqlite3.Connection, owner_id: int, data: MistakeInput) -> int:
    cursor = connection.execute(
        """
        INSERT INTO mistakes (
            owner_id, grade_number, subject_code, question_type, question,
            content, explanation, source, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
        """,
        (
            owner_id, data.grade_number, data.subject_code, data.content.type, data.question,
            data.content.model_dump_json(), data.explanation, data.source,
        ),
    )
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def active(connection: sqlite3.Connection, owner_id: int, mistake_id: int) -> MistakeRow | None:
    return connection.execute(
        """
        SELECT id, grade_number, subject_code, question_type, question, content, explanation, source
        FROM mistakes WHERE id = ? AND owner_id = ? AND status = 'active'
        """,
        (mistake_id, owner_id),
    ).fetchone()


def active_list(
    connection: sqlite3.Connection, owner_id: int, grade: int, subject: str
) -> list[SummaryRow]:
    return connection.execute(
        """
        SELECT id, grade_number, subject_code, question_type, question, deleted_at
        FROM mistakes
        WHERE owner_id = ? AND status = 'active' AND grade_number = ? AND subject_code = ?
        ORDER BY id DESC
        """,
        (owner_id, grade, subject),
    ).fetchall()


def update(
    connection: sqlite3.Connection, owner_id: int, mistake_id: int, data: MistakeInput
) -> bool:
    cursor = connection.execute(
        """
        UPDATE mistakes SET grade_number = ?, subject_code = ?, question_type = ?, question = ?,
            content = ?, explanation = ?, source = ?
        WHERE id = ? AND owner_id = ? AND status = 'active'
        """,
        (
            data.grade_number, data.subject_code, data.content.type, data.question,
            data.content.model_dump_json(), data.explanation, data.source, mistake_id, owner_id,
        ),
    )
    return cursor.rowcount == 1


def recycled_list(connection: sqlite3.Connection, owner_id: int, cutoff: float) -> list[SummaryRow]:
    return connection.execute(
        """
        SELECT id, grade_number, subject_code, question_type, question, deleted_at
        FROM mistakes WHERE owner_id = ? AND status = 'recycled' AND deleted_at > ?
        ORDER BY deleted_at DESC, id DESC
        """,
        (owner_id, cutoff),
    ).fetchall()


def recycle(connection: sqlite3.Connection, owner_id: int, mistake_id: int, now: float) -> bool:
    cursor = connection.execute(
        """
        UPDATE mistakes SET status = 'recycled', deleted_at = ?
        WHERE id = ? AND owner_id = ? AND status = 'active'
        """,
        (now, mistake_id, owner_id),
    )
    return cursor.rowcount == 1


def restore(connection: sqlite3.Connection, owner_id: int, mistake_id: int, cutoff: float) -> bool:
    cursor = connection.execute(
        """
        UPDATE mistakes SET status = 'active', deleted_at = NULL
        WHERE id = ? AND owner_id = ? AND status = 'recycled' AND deleted_at > ?
        """,
        (mistake_id, owner_id, cutoff),
    )
    return cursor.rowcount == 1


def permanently_delete(
    connection: sqlite3.Connection, owner_id: int, mistake_id: int, cutoff: float
) -> bool:
    cursor = connection.execute(
        """
        UPDATE mistakes SET status = 'permanent'
        WHERE id = ? AND owner_id = ? AND status = 'recycled' AND deleted_at > ?
        """,
        (mistake_id, owner_id, cutoff),
    )
    return cursor.rowcount == 1
