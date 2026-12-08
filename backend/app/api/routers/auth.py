from email_validator import EmailNotValidError
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.api.dependencies import require_same_origin
from app.api.session_cookie import cookie_token, delete_cookie, set_cookie
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth as auth_service

router = APIRouter(prefix="/api/auth")


@router.post("/register", dependencies=[Depends(require_same_origin)], status_code=201)
def register(body: RegisterRequest, response: Response) -> dict[str, object]:
    try:
        user, token, expires_at = auth_service.register(body.email, body.password, body.role)
    except (EmailNotValidError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except auth_service.EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    set_cookie(response, token, expires_at)
    return user


@router.post("/login", dependencies=[Depends(require_same_origin)])
def login(body: LoginRequest, response: Response) -> dict[str, object]:
    try:
        user, token, expires_at = auth_service.login(body.email, body.password)
    except auth_service.InvalidCredentialsError as exc:
        raise HTTPException(status_code=401, detail="Invalid email or password") from exc
    set_cookie(response, token, expires_at)
    return user


@router.post("/session", dependencies=[Depends(require_same_origin)])
def session(request: Request, response: Response) -> dict[str, object]:
    token = cookie_token(request)
    if token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        user, expires_at = auth_service.session(token)
    except auth_service.NotAuthenticatedError as exc:
        raise HTTPException(status_code=401, detail="Not authenticated") from exc
    set_cookie(response, token, expires_at)
    return user


@router.post("/logout", dependencies=[Depends(require_same_origin)])
def logout(request: Request, response: Response) -> dict[str, str]:
    token = cookie_token(request)
    if token:
        auth_service.logout(token)
    delete_cookie(response)
    return {"status": "signed_out"}
