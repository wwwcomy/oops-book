import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

DEFAULT_DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "oopsbook.sqlite3"


def connect() -> sqlite3.Connection:
    path = Path(os.environ.get("OOPSBOOK_DATABASE_PATH", str(DEFAULT_DATABASE_PATH)))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def begin_immediate(connection: sqlite3.Connection) -> None:
    connection.execute("BEGIN IMMEDIATE")


def initialize_catalog(connection: sqlite3.Connection) -> None:
    connection.execute("CREATE TABLE grades (number INTEGER PRIMARY KEY)")
    connection.execute("CREATE TABLE subjects (code TEXT PRIMARY KEY)")
    connection.execute(
        """
        CREATE TABLE grade_subjects (
            grade_number INTEGER NOT NULL REFERENCES grades(number),
            subject_code TEXT NOT NULL REFERENCES subjects(code),
            PRIMARY KEY (grade_number, subject_code)
        )
        """
    )
    subjects = ("chinese", "math", "english", "physics", "chemistry", "biology", "history", "geography")
    connection.executemany("INSERT INTO grades (number) VALUES (?)", ((n,) for n in range(1, 13)))
    connection.executemany("INSERT INTO subjects (code) VALUES (?)", ((code,) for code in subjects))
    for grade in range(1, 13):
        codes = ["chinese", "math", "english"]
        if grade >= 7:
            codes.extend(("biology", "history", "geography"))
        if grade >= 8:
            codes.append("physics")
        if grade >= 9:
            codes.append("chemistry")
        connection.executemany(
            "INSERT INTO grade_subjects (grade_number, subject_code) VALUES (?, ?)",
            ((grade, code) for code in codes),
        )


def initialize_mistakes(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE mistakes (
            id INTEGER PRIMARY KEY,
            owner_id INTEGER NOT NULL REFERENCES users(id),
            grade_number INTEGER NOT NULL,
            subject_code TEXT NOT NULL,
            question_type TEXT NOT NULL CHECK (question_type IN (
                'single-choice', 'multiple-choice', 'true-false', 'fill-blank',
                'short-answer', 'translation', 'correction'
            )),
            question TEXT NOT NULL CHECK (length(trim(question)) > 0),
            content TEXT NOT NULL,
            explanation TEXT,
            source TEXT,
            status TEXT NOT NULL CHECK (status IN ('active', 'recycled', 'permanent')),
            deleted_at REAL,
            FOREIGN KEY (grade_number, subject_code)
                REFERENCES grade_subjects(grade_number, subject_code),
            CHECK ((status = 'active' AND deleted_at IS NULL)
                OR (status IN ('recycled', 'permanent') AND deleted_at IS NOT NULL))
        )
        """
    )
    connection.execute(
        "CREATE INDEX mistakes_owner_status_classification "
        "ON mistakes(owner_id, status, grade_number, subject_code)"
    )


def connect_initialized() -> sqlite3.Connection:
    connection = connect()
    try:
        begin_immediate(connection)
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            connection.execute(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('parent', 'student', 'administrator')),
                    created_at REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at REAL NOT NULL,
                    last_activity REAL NOT NULL
                )
                """
            )
            connection.execute("PRAGMA user_version = 1")
            version = 1
        if version == 1:
            initialize_catalog(connection)
            connection.execute("PRAGMA user_version = 2")
            version = 2
        if version == 2:
            initialize_mistakes(connection)
            connection.execute("PRAGMA user_version = 3")
        elif version != 3:
            raise RuntimeError(f"Unsupported database schema version: {version}")
        connection.commit()
        return connection
    except Exception:
        connection.close()
        raise


@contextmanager
def transaction(*, immediate: bool = False) -> Iterator[sqlite3.Connection]:
    with closing(connect_initialized()) as connection, connection:
        if immediate:
            begin_immediate(connection)
        yield connection
