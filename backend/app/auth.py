import hashlib
import ipaddress
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from typing import Literal
from urllib.parse import urlsplit

from email_validator import EmailNotValidError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app.credentials import hash_password, normalize_email, verify_password
from app.database import connect_initialized

router = APIRouter(prefix="/api/auth")
COOKIE_NAME = "oopsbook_session"
IDLE_SECONDS = 30 * 24 * 60 * 60
ABSOLUTE_SECONDS = 180 * 24 * 60 * 60
_DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


class RegisterRequest(BaseModel):
    email: str
    password: str
    role: Literal["parent", "student"]


class LoginRequest(BaseModel):
    email: str
    password: str


def public_origin() -> str:
    origin = os.environ.get("OOPSBOOK_PUBLIC_ORIGIN", "http://127.0.0.1:5173")
    parsed = urlsplit(origin)
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError("OOPSBOOK_PUBLIC_ORIGIN must be an HTTP(S) origin")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise RuntimeError("OOPSBOOK_PUBLIC_ORIGIN has an invalid port") from exc
    if parsed.scheme == "http":
        try:
            is_loopback = ipaddress.ip_address(parsed.hostname).is_loopback
        except ValueError:
            is_loopback = parsed.hostname == "localhost"
        if not is_loopback:
            raise RuntimeError("Non-loopback access requires an HTTPS public origin")
    return origin


def require_same_origin(request: Request) -> None:
    if request.headers.get("origin") != public_origin():
        raise HTTPException(status_code=403, detail="Invalid request origin")
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail="JSON content type required")


def _session_hash(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def current_time() -> float:
    return time.time()


def _create_session(connection: sqlite3.Connection, user_id: int) -> tuple[str, float]:
    token = secrets.token_urlsafe(32)
    now = current_time()
    connection.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, last_activity) VALUES (?, ?, ?, ?)",
        (_session_hash(token), user_id, now, now),
    )
    return token, now + IDLE_SECONDS


def _set_cookie(response: Response, token: str, expires_at: float) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=max(0, int(expires_at - current_time())),
        path="/api",
        secure=public_origin().startswith("https://"),
        httponly=True,
        samesite="strict",
    )


@router.post("/register", dependencies=[Depends(require_same_origin)], status_code=201)
def register(body: RegisterRequest, response: Response) -> dict[str, object]:
    try:
        email = normalize_email(body.email)
        password_hash = hash_password(body.password)
    except (EmailNotValidError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    with closing(connect_initialized()) as connection:
        try:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
                    (email, password_hash, body.role, current_time()),
                )
                user_id = cursor.lastrowid
                assert user_id is not None
                token, expires_at = _create_session(connection, user_id)
        except sqlite3.IntegrityError as exc:
            if connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
                raise HTTPException(status_code=409, detail="Email is already registered") from exc
            raise
    _set_cookie(response, token, expires_at)
    return {"id": user_id, "email": email, "role": body.role}


@router.post("/login", dependencies=[Depends(require_same_origin)])
def login(body: LoginRequest, response: Response) -> dict[str, object]:
    try:
        email = normalize_email(body.email)
    except EmailNotValidError:
        email = ""
    with closing(connect_initialized()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        user = connection.execute(
            "SELECT id, email, password_hash, role FROM users WHERE email = ?", (email,)
        ).fetchone()
        valid = verify_password(user[2] if user else _DUMMY_HASH, body.password[:128])
        valid = valid and len(body.password) <= 128
        if not user or not valid:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        token, expires_at = _create_session(connection, user[0])
    _set_cookie(response, token, expires_at)
    return {"id": user[0], "email": user[1], "role": user[3]}


def _cookie_token(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME)
    if token and re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return token
    return None


@router.post("/session", dependencies=[Depends(require_same_origin)])
def session(request: Request, response: Response) -> dict[str, object]:
    token = _cookie_token(request)
    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    now = current_time()
    with closing(connect_initialized()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            """
            UPDATE sessions SET last_activity = ?
            WHERE token_hash = ? AND last_activity > ? AND created_at > ?
            """,
            (now, _session_hash(token), now - IDLE_SECONDS, now - ABSOLUTE_SECONDS),
        )
        if cursor.rowcount != 1:
            raise HTTPException(status_code=401, detail="Not authenticated")
        row = connection.execute(
            """
            SELECT users.id, users.email, users.role, sessions.created_at
            FROM sessions JOIN users ON sessions.user_id = users.id
            WHERE sessions.token_hash = ?
            """,
            (_session_hash(token),),
        ).fetchone()
        if row is None:
            raise RuntimeError("Authenticated session has no account")
        expires_at = min(now + IDLE_SECONDS, row[3] + ABSOLUTE_SECONDS)
    _set_cookie(response, token, expires_at)
    return {"id": row[0], "email": row[1], "role": row[2]}


@router.post("/logout", dependencies=[Depends(require_same_origin)])
def logout(request: Request, response: Response) -> dict[str, str]:
    token = _cookie_token(request)
    if token:
        with closing(connect_initialized()) as connection, connection:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (_session_hash(token),))
    response.delete_cookie(
        COOKIE_NAME,
        path="/api",
        secure=public_origin().startswith("https://"),
        httponly=True,
        samesite="strict",
    )
    return {"status": "signed_out"}
