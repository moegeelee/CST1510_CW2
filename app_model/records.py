"""Read, search and edit the country data in the records table."""

from uuid import uuid4

import pandas as pd


def load_csv(conn, csv_path, *, replace=True):
    """Load the CSV atomically. Pass replace=False to preserve later edits."""
    if not replace and _has_records(conn):
        return count_records(conn)

    frame = pd.read_csv(csv_path)
    reserved = {"rowid", "row_id", "_rowid_", "oid"}
    if any(column.casefold() in reserved for column in frame.columns):
        raise ValueError("The CSV contains a column reserved for the SQLite row identifier.")

    # pandas commits to_sql itself. Prepare the new table before replacing the old one.
    staging = "records_import_" + uuid4().hex
    try:
        frame.to_sql(staging, conn, if_exists="fail", index=False)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if _has_records(conn):
                if not replace:
                    return count_records(conn)
                conn.execute("DROP TABLE records")
            conn.execute(f"ALTER TABLE {staging} RENAME TO records")
        return len(frame)
    finally:
        with conn:
            conn.execute(f"DROP TABLE IF EXISTS {staging}")


def _has_records(conn):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'records'"
    ).fetchone() is not None


def get_columns(conn):
    columns = conn.execute("SELECT * FROM records LIMIT 0").description
    return [column[0] for column in columns]


def get_all_records(conn):
    return pd.read_sql("SELECT rowid AS row_id, * FROM records ORDER BY rowid", conn)


def count_records(conn):
    return conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]


def _check_column(conn, column):
    """Return a quoted SQL identifier only for a column in this table."""
    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")
    return '"' + column.replace('"', '""') + '"'


def search_records(conn, column, text):
    name = _check_column(conn, column)
    sql = f"SELECT rowid AS row_id, * FROM records WHERE {name} LIKE ? ORDER BY rowid"
    return pd.read_sql(sql, conn, params=(f"%{text}%",))


def add_record(conn, values):
    if not values:
        raise ValueError("Choose at least one column for the new row.")
    names = ", ".join(_check_column(conn, column) for column in values)
    marks = ", ".join("?" for column in values)
    with conn:
        return conn.execute(
            f"INSERT INTO records ({names}) VALUES ({marks})", tuple(values.values())
        ).lastrowid


def update_record(conn, row_id, column, value):
    name = _check_column(conn, column)
    with conn:
        return conn.execute(
            f"UPDATE records SET {name} = ? WHERE rowid = ?", (value, row_id)
        ).rowcount


def delete_record(conn, row_id):
    with conn:
        return conn.execute("DELETE FROM records WHERE rowid = ?", (row_id,)).rowcount
