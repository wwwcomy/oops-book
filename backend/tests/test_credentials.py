import sqlite3
from contextlib import closing
from pathlib import Path

import dns.resolver
import pytest
from email_validator import EmailNotValidError

from app.core.security import hash_password, verify_password
from app.models.account import Role
from app.repositories.database import connect_initialized
from app.utils.validation import normalize_email


def test_email_normalization_without_dns(monkeypatch: pytest.MonkeyPatch) -> None:
    def reject_dns(*args: object, **kwargs: object) -> None:
        raise AssertionError("Email validation must not query DNS")

    monkeypatch.setattr(dns.resolver, "resolve", reject_dns)
    assert normalize_email("Student@Example.COM") == "student@example.com"
    with pytest.raises(EmailNotValidError):
        normalize_email("not-an-email")


@pytest.mark.parametrize("password", ["short", "a" * 129])
def test_password_policy_rejects_out_of_range_lengths(password: str) -> None:
    with pytest.raises(ValueError, match="8 to 128"):
        hash_password(password)


@pytest.mark.parametrize("password", ["a" * 8, "a" * 128])
def test_password_hashes_and_verifies(password: str) -> None:
    password_hash = hash_password(password)
    assert password_hash.startswith("$argon2id$")
    assert password != password_hash
    assert verify_password(password_hash, password)
    assert not verify_password(password_hash, "incorrect")


def test_database_constraints_enforce_normalized_email_and_roles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OOPSBOOK_DATABASE_PATH", str(tmp_path / "accounts.sqlite3"))
    with closing(connect_initialized()) as connection:
        connection.execute(
            "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (normalize_email("Student@example.com"), hash_password("password123"), Role.STUDENT.value, 0),
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
                (normalize_email("student@EXAMPLE.COM"), "hash", Role.PARENT.value, 0),
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
                ("other@example.com", "hash", "invalid", 0),
            )
