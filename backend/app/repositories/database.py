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
        elif version != 1:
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
