import argparse
import getpass
import sqlite3
import sys

from app.services.auth import assign_admin, reset_password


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
