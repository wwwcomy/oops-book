import re

from fastapi import Request, Response

from app.core.config import public_origin
from app.services import auth as auth_service

COOKIE_NAME = "oopsbook_session"


def cookie_token(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME)
    if token and re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        return token
    return None


def set_cookie(response: Response, token: str, expires_at: float) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=max(0, int(expires_at - auth_service.current_time())),
        path="/api",
        secure=public_origin().startswith("https://"),
        httponly=True,
        samesite="strict",
    )


def delete_cookie(response: Response) -> None:
    response.delete_cookie(
        COOKIE_NAME,
        path="/api",
        secure=public_origin().startswith("https://"),
        httponly=True,
        samesite="strict",
    )
