from typing import Literal

from pydantic import BaseModel


class RegisterRequest(BaseModel):
    email: str
    password: str
    role: Literal["parent", "student"]


class LoginRequest(BaseModel):
    email: str
    password: str
