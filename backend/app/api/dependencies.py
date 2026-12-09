from fastapi import HTTPException, Request

from app.api.session_cookie import cookie_token
from app.core.config import public_origin
from app.services import auth as auth_service


def require_same_origin(request: Request) -> None:
    if request.headers.get("origin") != public_origin():
        raise HTTPException(status_code=403, detail="Invalid request origin")
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail="JSON content type required")


def require_session(request: Request) -> int:
    token = cookie_token(request)
    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return auth_service.validate_session(token)
    except auth_service.NotAuthenticatedError as exc:
        raise HTTPException(status_code=401, detail="Not authenticated") from exc
