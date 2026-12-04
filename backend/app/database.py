import os
import sqlite3
from pathlib import Path

DEFAULT_DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "oopsbook.sqlite3"


def connect() -> sqlite3.Connection:
    path = Path(os.environ.get("OOPSBOOK_DATABASE_PATH", str(DEFAULT_DATABASE_PATH)))
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)
