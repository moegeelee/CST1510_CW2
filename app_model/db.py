"""Connect to the project's SQLite database."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "DATA" / "app.db"


def connect_database(path=DB_PATH):
    """Create the parent folder if needed and return an open connection."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)
