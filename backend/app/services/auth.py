import secrets
import sqlite3
import time

from email_validator import EmailNotValidError

from app.core.security import hash_password, session_hash, verify_password
from app.models.account import Role
from app.repositories import accounts
from app.repositories.database import transaction
from app.utils.validation import normalize_email

IDLE_SECONDS = 30 * 24 * 60 * 60
ABSOLUTE_SECONDS = 180 * 24 * 60 * 60
_DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class NotAuthenticatedError(Exception):
    pass


def current_time() -> float:
    return time.time()


def _create_session(connection: sqlite3.Connection, user_id: int) -> tuple[str, float]:
    token = secrets.token_urlsafe(32)
    now = current_time()
    accounts.create_session(connection, session_hash(token), user_id, now)
    return token, now + IDLE_SECONDS


def register(email: str, password: str, role: str) -> tuple[dict[str, object], str, float]:
    email = normalize_email(email)
    password_hash = hash_password(password)
    try:
        with transaction() as connection:
            user_id = accounts.create_user(connection, email, password_hash, role, current_time())
            token, expires_at = _create_session(connection, user_id)
    except accounts.DuplicateEmailError as exc:
        raise EmailAlreadyRegisteredError from exc
    return {"id": user_id, "email": email, "role": role}, token, expires_at


def login(email: str, password: str) -> tuple[dict[str, object], str, float]:
    try:
        email = normalize_email(email)
    except EmailNotValidError:
        email = ""
    with transaction(immediate=True) as connection:
        user = accounts.find_user(connection, email)
        valid = verify_password(user[2] if user else _DUMMY_HASH, password[:128])
        valid = valid and len(password) <= 128
        if not user or not valid:
            raise InvalidCredentialsError
        token, expires_at = _create_session(connection, user[0])
    return {"id": user[0], "email": user[1], "role": user[3]}, token, expires_at


def session(token: str) -> tuple[dict[str, object], float]:
    now = current_time()
    with transaction(immediate=True) as connection:
        row = accounts.renew_session(
            connection, session_hash(token), now, IDLE_SECONDS, ABSOLUTE_SECONDS
        )
        if row is None:
            raise NotAuthenticatedError
        expires_at = min(now + IDLE_SECONDS, row[3] + ABSOLUTE_SECONDS)
    return {"id": row[0], "email": row[1], "role": row[2]}, expires_at


def validate_session(token: str) -> int:
    with transaction() as connection:
        user_id = accounts.session_user_id(
            connection, session_hash(token), current_time(), IDLE_SECONDS, ABSOLUTE_SECONDS
        )
        if user_id is None:
            raise NotAuthenticatedError
        return user_id


def logout(token: str) -> None:
    with transaction() as connection:
        accounts.delete_session(connection, session_hash(token))


def assign_admin(email: str) -> None:
    email = normalize_email(email)
    with transaction() as connection:
        if not accounts.set_role(connection, email, Role.ADMINISTRATOR.value):
            raise ValueError("Account not found")


def reset_password(email: str, password: str) -> None:
    email = normalize_email(email)
    password_hash = hash_password(password)
    with transaction() as connection:
        if not accounts.set_password(connection, email, password_hash):
            raise ValueError("Account not found")
        accounts.delete_user_sessions(connection, email)
