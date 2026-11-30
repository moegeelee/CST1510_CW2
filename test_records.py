"""Exercise the country-data migration and record operations in a temporary database."""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app_model import records
from app_model.db import connect_database
from load_data import DATA_FOLDER, main


class RecordTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.csv = self.folder / "raw.csv"
        self.csv.write_text("country,reported cases\nNigeria,24\nMauritius,10\n")
        self.conn = connect_database(self.folder / "app.db")
        self.addCleanup(self.conn.close)

    def test_crud_validates_columns_and_returns_matching_rows(self):
        self.assertEqual(records.load_csv(self.conn, self.csv), 2)
        self.assertEqual(records.get_columns(self.conn), ["country", "reported cases"])
        row_id = records.add_record(self.conn, {"country": "Example", "reported cases": 12})
        self.assertEqual(records.update_record(self.conn, row_id, "reported cases", 14), 1)
        found = records.search_records(self.conn, "country", "amp")
        self.assertEqual(found[["row_id", "reported cases"]].to_numpy().tolist(), [[row_id, 14]])
        with self.assertRaises(ValueError):
            records.search_records(self.conn, "unknown column", "Example")
        self.assertEqual(records.delete_record(self.conn, row_id), 1)
        self.assertEqual(records.delete_record(self.conn, row_id), 0)
        self.assertEqual(records.count_records(self.conn), 2)

    def test_loader_preserves_record_edits_across_runs(self):
        main(self.folder)
        records.update_record(self.conn, 1, "reported cases", 99)
        records.delete_record(self.conn, 2)
        main(self.folder)
        rows = records.get_all_records(self.conn)
        self.assertEqual(rows["country"].tolist(), ["Nigeria"])
        self.assertEqual(rows["reported cases"].tolist(), [99])

    def test_failed_replacement_preserves_previous_records(self):
        records.load_csv(self.conn, self.csv)
        self.csv.write_text("country,COUNTRY\nNigeria,test\n")
        with self.assertRaises(sqlite3.OperationalError):
            records.load_csv(self.conn, self.csv)
        self.assertEqual(records.count_records(self.conn), 2)
        self.assertEqual(records.get_columns(self.conn), ["country", "reported cases"])

    def test_real_country_dataset(self):
        rows = records.load_csv(self.conn, DATA_FOLDER / "raw.csv")
        self.assertGreaterEqual(rows, 50)
        self.assertEqual(records.count_records(self.conn), rows)
        nigeria = records.search_records(self.conn, "country", "Nigeria")
        self.assertIn("Nigeria", nigeria["country"].tolist())


if __name__ == "__main__":
    unittest.main()
