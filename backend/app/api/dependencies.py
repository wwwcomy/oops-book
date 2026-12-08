from fastapi import HTTPException, Request

from app.core.config import public_origin


def require_same_origin(request: Request) -> None:
    if request.headers.get("origin") != public_origin():
        raise HTTPException(status_code=403, detail="Invalid request origin")
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail="JSON content type required")
