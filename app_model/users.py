"""Register, verify and manage users in SQLite."""

import re
import sqlite3
from pathlib import Path

import bcrypt

LOGIN_FAILED = "Wrong username or password."


def generate_hash(password):
    """Return a salted bcrypt hash as text, without truncating the password."""
    if not isinstance(password, str):
        raise TypeError("Password must be text.")
    byte_password = password.encode("utf-8")
    if len(byte_password) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes.")
    return bcrypt.hashpw(byte_password, bcrypt.gensalt()).decode("utf-8")


def is_valid_hash(password, hashed):
    """Compare the entered password with an existing text or byte hash."""
    if not isinstance(password, str) or not isinstance(hashed, (str, bytes)):
        return False
    try:
        byte_password = password.encode("utf-8")
        if len(byte_password) > 72:
            return False
        if isinstance(hashed, str):
            hashed = hashed.encode("ascii")
        return bcrypt.checkpw(byte_password, hashed)
    except ValueError:
        return False


def add_user(conn, username, password_hash, role="user"):
    """Save the hash and keep the original spelling of the username."""
    if isinstance(password_hash, bytes):
        password_hash = password_hash.decode("ascii")
    with conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, username_key) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, username.casefold()),
        )


def get_user(conn, username):
    """Look up an account regardless of capitalisation."""
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username_key = ?",
        (username.casefold(),),
    ).fetchone()


def get_all_users(conn):
    """Read account rows for local management and tests, including the hashes."""
    return conn.execute(
        "SELECT id, username, password_hash, role FROM users ORDER BY id"
    ).fetchall()


def update_role(conn, username, new_role):
    """Change the role for the matching username."""
    with conn:
        return conn.execute(
            "UPDATE users SET role = ? WHERE username_key = ?", (new_role, username.casefold())
        ).rowcount


def delete_user(conn, username):
    """Remove the account and return the number of rows deleted."""
    with conn:
        sql = "DELETE FROM users WHERE username_key = ?"
        return conn.execute(sql, (username.casefold(),)).rowcount


def register_user(conn, username, password):
    """Check the details and hash the password before saving a new account."""
    if not isinstance(username, str):
        return False, "Username must be text."
    username = username.strip()
    if not username or "," in username or not username.isprintable():
        return False, "Enter a username without commas or control characters."
    if not isinstance(password, str) or len(password) < 8:
        return False, "Password must be at least 8 characters."
    try:
        hashed = generate_hash(password)
    except ValueError:
        return False, "Password must be valid UTF-8 text of at most 72 bytes."
    try:
        add_user(conn, username, hashed)
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    return True, "Registered. You can log in now."


def login_user(conn, username, password):
    """Use the same message for an unknown account and a wrong password."""
    if isinstance(username, str):
        user = get_user(conn, username.strip())
        if user and is_valid_hash(password, user[2]):
            return True, "Welcome back!"
    return False, LOGIN_FAILED


def migrate_users_file(conn, path):
    """Import each Week 9 account once and keep its existing bcrypt hash."""
    path = Path(path)
    if not path.is_file():
        return 0
    added = 0
    with conn, path.open(encoding="utf-8") as file:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS imported_usernames (
                username TEXT PRIMARY KEY COLLATE NOCASE
            )
        """)
        for line_number, line in enumerate(file, 1):
            if not line.strip():
                continue
            username, separator, hashed = line.strip().partition(",")
            username, hashed = username.strip(), hashed.strip()
            # Some older text files contain the printed form of Python bytes.
            if hashed.startswith(("b'", 'b"')) and hashed.endswith(hashed[1]):
                hashed = hashed[2:-1]
            if not separator or not username or not re.fullmatch(
                r"\$2[aby]\$(0[4-9]|[12][0-9]|3[01])\$[./A-Za-z0-9]{53}", hashed
            ):
                raise ValueError(f"Invalid legacy account on line {line_number}.")
            # This also remembers imports whose account was deliberately deleted later.
            first_import = conn.execute(
                "INSERT INTO imported_usernames VALUES (?) ON CONFLICT(username) DO NOTHING",
                (username.casefold(),),
            ).rowcount
            if first_import:
                added += conn.execute(
                    "INSERT INTO users (username, password_hash, username_key) VALUES (?, ?, ?) "
                    "ON CONFLICT DO NOTHING",
                    (username, hashed, username.casefold()),
                ).rowcount
    return added
