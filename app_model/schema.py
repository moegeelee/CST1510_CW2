"""Create the tables used by the login system."""


def create_user_table(conn):
    """Create the users table and add missing lookup keys for older accounts."""
    with conn:
        if not conn.in_transaction:
            conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                username_key TEXT
            )
        """)
        # NOCASE covers ASCII. A folded key also preserves Week 9's Unicode matching.
        columns = [row[1] for row in conn.execute("PRAGMA table_info(users)")]
        if "username_key" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN username_key TEXT")
        existing = conn.execute(
            "SELECT id, username FROM users WHERE username_key IS NULL"
        ).fetchall()
        conn.executemany(
            "UPDATE users SET username_key = ? WHERE id = ?",
            ((name.casefold(), user_id) for user_id, name in existing),
        )
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_by_key ON users(username_key)")
