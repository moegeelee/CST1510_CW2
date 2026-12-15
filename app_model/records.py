"""Read, search and edit the country data in the records table."""

import csv
from uuid import uuid4

import pandas as pd


def _check_csv_layout(csv_path):
    """Catch ambiguous headers and shifted fields before pandas infers an index."""
    with open(csv_path, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, [])
        if not header:
            raise ValueError("The CSV needs a header.")
        if len(set(name.casefold() for name in header)) != len(header):
            raise ValueError("Duplicate column in the CSV header.")
        for row in reader:
            if row and len(row) != len(header):
                raise ValueError(
                    f"CSV line {reader.line_num} has {len(row)} fields. Expected {len(header)}."
                )


def load_csv(conn, csv_path, *, replace=True, clean_rows=None):
    """Check the CSV before replacing any rows. Keep edits when replace is False."""
    if not replace and _has_records(conn):
        return count_records(conn)

    if clean_rows is not None:
        try:
            _check_csv_layout(csv_path)
        except csv.Error as error:
            raise ValueError(f"Invalid CSV format. {error}") from error
    frame = pd.read_csv(csv_path, dtype=str if clean_rows else None)
    if frame.empty:
        raise ValueError("The CSV needs at least one data row. Existing records were kept.")
    if clean_rows is not None:
        checked = clean_rows(frame)
        rejected = len(frame) - len(checked)
        if rejected:
            raise ValueError(f"Found {rejected} invalid row(s). Check the labels and counts.")
        frame = checked

    reserved = {"rowid", "row_id", "_rowid_", "oid"}
    if any(column.casefold() in reserved for column in frame.columns):
        raise ValueError("The CSV contains a column reserved for the SQLite row identifier.")

    # pandas commits to_sql itself. Prepare the new table before replacing the old one.
    import_table = "records_import_" + uuid4().hex
    try:
        frame.to_sql(import_table, conn, if_exists="fail", index=False)
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if _has_records(conn):
                if not replace:
                    return count_records(conn)
                conn.execute("DROP TABLE records")
            conn.execute(f"ALTER TABLE {import_table} RENAME TO records")
        return len(frame)
    finally:
        with conn:
            conn.execute(f"DROP TABLE IF EXISTS {import_table}")


def _has_records(conn):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'records'"
    ).fetchone() is not None


def get_columns(conn):
    """Read the field names without fetching the full table."""
    columns = conn.execute("SELECT * FROM records LIMIT 0").description
    return [column[0] for column in columns]


def get_all_records(conn):
    """Include each SQLite row ID so a selected record can be edited."""
    return pd.read_sql("SELECT rowid AS row_id, * FROM records ORDER BY rowid", conn)


def count_records(conn):
    """Count all rows, including any local additions."""
    return conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]


def _check_column(conn, column):
    """Return a quoted SQL identifier only for a column in this table."""
    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")
    return '"' + column.replace('"', '""') + '"'


def search_records(conn, column, text):
    """Find a literal substring in one of the table columns."""
    name = _check_column(conn, column)
    # SQLite's lower() misses accented letters such as the É in RÉUNION.
    conn.create_function("casefold", 1, lambda value: str(value).casefold() if value is not None else None)
    sql = (
        "SELECT rowid AS row_id, * FROM records "
        f"WHERE instr(casefold({name}), ?) > 0 ORDER BY rowid"
    )
    return pd.read_sql(sql, conn, params=(str(text).casefold(),))


def add_record(conn, values):
    """Return the new row ID for later edits."""
    if not values:
        raise ValueError("Choose at least one column for the new row.")
    names = ", ".join(_check_column(conn, column) for column in values)
    placeholders = ", ".join("?" for column in values)
    with conn:
        return conn.execute(
            f"INSERT INTO records ({names}) VALUES ({placeholders})", tuple(values.values())
        ).lastrowid


def update_record(conn, row_id, column, value):
    """Update one field and report how many rows matched the ID."""
    name = _check_column(conn, column)
    with conn:
        return conn.execute(
            f"UPDATE records SET {name} = ? WHERE rowid = ?", (value, row_id)
        ).rowcount


def delete_record(conn, row_id):
    """Return zero if the row has already been deleted."""
    with conn:
        return conn.execute("DELETE FROM records WHERE rowid = ?", (row_id,)).rowcount
