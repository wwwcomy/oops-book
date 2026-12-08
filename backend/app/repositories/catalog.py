import sqlite3


def grade_subjects(connection: sqlite3.Connection) -> list[tuple[int, str]]:
    return connection.execute(
        "SELECT grade_number, subject_code FROM grade_subjects "
        "ORDER BY grade_number, subject_code"
    ).fetchall()
