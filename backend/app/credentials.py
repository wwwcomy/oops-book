from enum import Enum

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from email_validator import validate_email


class Role(str, Enum):
    PARENT = "parent"
    STUDENT = "student"
    ADMINISTRATOR = "administrator"


_hasher = PasswordHasher()


def normalize_email(email: str) -> str:
    return validate_email(email, check_deliverability=False).normalized.casefold()


def hash_password(password: str) -> str:
    if not 8 <= len(password) <= 128:
        raise ValueError("Password must contain 8 to 128 characters")
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
