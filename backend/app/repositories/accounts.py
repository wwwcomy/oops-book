import sqlite3

UserRow = tuple[int, str, str, str]
SessionRow = tuple[int, str, str, float]


class DuplicateEmailError(Exception):
    pass


def create_user(
    connection: sqlite3.Connection, email: str, password_hash: str, role: str, now: float
) -> int:
    try:
        cursor = connection.execute(
            "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (email, password_hash, role, now),
        )
    except sqlite3.IntegrityError as exc:
        if find_user(connection, email):
            raise DuplicateEmailError from exc
        raise
    user_id = cursor.lastrowid
    assert user_id is not None
    return user_id


def find_user(connection: sqlite3.Connection, email: str) -> UserRow | None:
    return connection.execute(
        "SELECT id, email, password_hash, role FROM users WHERE email = ?", (email,)
    ).fetchone()


def create_session(
    connection: sqlite3.Connection, token_hash: str, user_id: int, now: float
) -> None:
    connection.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, last_activity) VALUES (?, ?, ?, ?)",
        (token_hash, user_id, now, now),
    )


def session_user_id(
    connection: sqlite3.Connection, token_hash: str, now: float, idle: int, absolute: int
) -> int | None:
    row = connection.execute(
        "SELECT user_id FROM sessions WHERE token_hash = ? AND last_activity > ? AND created_at > ?",
        (token_hash, now - idle, now - absolute),
    ).fetchone()
    return row[0] if row is not None else None


def renew_session(
    connection: sqlite3.Connection, token_hash: str, now: float, idle: int, absolute: int
) -> SessionRow | None:
    cursor = connection.execute(
        """
        UPDATE sessions SET last_activity = ?
        WHERE token_hash = ? AND last_activity > ? AND created_at > ?
        """,
        (now, token_hash, now - idle, now - absolute),
    )
    if cursor.rowcount != 1:
        return None
    row = connection.execute(
        """
        SELECT users.id, users.email, users.role, sessions.created_at
        FROM sessions JOIN users ON sessions.user_id = users.id
        WHERE sessions.token_hash = ?
        """,
        (token_hash,),
    ).fetchone()
    if row is None:
        raise RuntimeError("Authenticated session has no account")
    return row


def delete_session(connection: sqlite3.Connection, token_hash: str) -> None:
    connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def set_role(connection: sqlite3.Connection, email: str, role: str) -> bool:
    cursor = connection.execute("UPDATE users SET role = ? WHERE email = ?", (role, email))
    return cursor.rowcount == 1


def set_password(connection: sqlite3.Connection, email: str, password_hash: str) -> bool:
    cursor = connection.execute(
        "UPDATE users SET password_hash = ? WHERE email = ?", (password_hash, email)
    )
    return cursor.rowcount == 1


def delete_user_sessions(connection: sqlite3.Connection, email: str) -> None:
    connection.execute(
        "DELETE FROM sessions WHERE user_id = (SELECT id FROM users WHERE email = ?)",
        (email,),
    )
