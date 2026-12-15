"""Load the Week 8 country data and Week 9 accounts into DATA/app.db.

Run from the project with python load_data.py.
"""

from contextlib import closing
from pathlib import Path

from app_model.db import connect_database
from app_model.records import load_csv
from app_model.schema import create_user_table
from app_model.users import migrate_users_file
from fetch_data import tidy_data

DATA_FOLDER = Path(__file__).resolve().parent / "DATA"


def main(data_folder=DATA_FOLDER):
    """Set up the database once, keeping account and record edits on later runs."""
    data_folder = Path(data_folder)
    with closing(connect_database(data_folder / "app.db")) as conn:
        create_user_table(conn)
        csv_file = data_folder / "raw.csv"
        if csv_file.is_file():
            rows = load_csv(conn, csv_file, replace=False, clean_rows=tidy_data)
            print(f"Records in the database: {rows}.")
        else:
            print("DATA/raw.csv is missing. Run fetch_data.py first.")
        imported_users = migrate_users_file(conn, data_folder / "users.txt")
        print(f"Imported {imported_users} account(s) from users.txt.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Import stopped. {error}") from error
    else:
        print("Import finished.")
