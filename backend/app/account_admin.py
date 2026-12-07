import argparse
import getpass
import sqlite3
import sys
from contextlib import closing

from app.credentials import Role, hash_password, normalize_email
from app.database import connect_initialized


def assign_admin(email: str) -> None:
    email = normalize_email(email)
    with closing(connect_initialized()) as connection, connection:
        cursor = connection.execute(
            "UPDATE users SET role = ? WHERE email = ?", (Role.ADMINISTRATOR.value, email)
        )
        if cursor.rowcount != 1:
            raise ValueError("Account not found")


def reset_password(email: str, password: str) -> None:
    email = normalize_email(email)
    password_hash = hash_password(password)
    with closing(connect_initialized()) as connection, connection:
        cursor = connection.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?", (password_hash, email)
        )
        if cursor.rowcount != 1:
            raise ValueError("Account not found")
        connection.execute(
            "DELETE FROM sessions WHERE user_id = (SELECT id FROM users WHERE email = ?)",
            (email,),
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage local OopsBook accounts")
    commands = parser.add_subparsers(dest="command", required=True)
    promote = commands.add_parser("assign-admin", help="Assign administrator to an existing account")
    promote.add_argument("email")
    reset = commands.add_parser("reset-password", help="Reset an existing account's password")
    reset.add_argument("email")
    args = parser.parse_args()
    try:
        if args.command == "assign-admin":
            assign_admin(args.email)
        elif args.command == "reset-password":
            if not sys.stdin.isatty():
                raise ValueError("Password reset requires an interactive terminal")
            password = getpass.getpass("New password: ")
            confirmation = getpass.getpass("Confirm new password: ")
            if password != confirmation:
                raise ValueError("Passwords do not match")
            reset_password(args.email, password)
    except (ValueError, sqlite3.Error) as exc:
        print(f"Account operation failed: {exc}", file=sys.stderr)
        return 1
    print("Account operation completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
