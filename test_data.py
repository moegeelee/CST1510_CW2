"""Regression checks for the Week 8 fetcher and the Week 10 importer.

Run offline. The simulated request never contacts the service.
"""

from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd
import requests

from app_model.db import connect_database
from app_model import records
from fetch_data import KEEP, RAW_FILE, URL, get_data, make_table, save_data, tidy_data


class DataChecks(unittest.TestCase):
    def setUp(self):
        self.row = dict(country=" Nigeria ", continent=" Africa ", cases="12",
                        deaths=1, recovered=8, tests=0, population=100, active=3)

    @patch("fetch_data.requests.get", side_effect=requests.Timeout("offline"))
    def test_timeout_returns_none(self, request):
        with redirect_stdout(StringIO()):
            self.assertIsNone(get_data(URL, {}))
        request.assert_called_once_with(URL, params={}, timeout=15)

    def test_api_error_is_not_a_country(self):
        for value in ({"message": "unavailable"}, [None], [], ["bad row"]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                make_table(value, None)

    def test_valid_rows_keep_zero_counts_and_trim_labels(self):
        table = tidy_data(make_table([self.row], None))
        self.assertEqual(list(table.columns), KEEP)
        self.assertEqual(table.iloc[0].country, "Nigeria")
        self.assertEqual(table.iloc[0].continent, "Africa")
        self.assertEqual(table.iloc[0].cases, 12)
        self.assertEqual(table.iloc[0].tests, 0)

    def test_malformed_rows_are_dropped(self):
        for column, bad in [("country", "   "), ("country", 44), ("continent", None),
                            ("cases", "oops"), ("deaths", -1), ("tests", 2.4),
                            ("cases", True), ("population", float("inf"))]:
            with self.subTest(column=column, bad=bad):
                row = {**self.row, column: bad}
                self.assertTrue(tidy_data(pd.DataFrame([row])).empty)

    def test_snapshot_survives_cleaning(self):
        before = pd.read_csv(RAW_FILE)
        pd.testing.assert_frame_equal(tidy_data(before), before)

    def test_header_only_import_keeps_previous_data(self):
        with tempfile.TemporaryDirectory() as folder, closing(connect_database(":memory:")) as conn:
            original_count = records.load_csv(conn, RAW_FILE)
            empty = Path(folder) / "empty.csv"
            empty.write_text(",".join(KEEP) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                records.load_csv(conn, empty)
            self.assertEqual(records.count_records(conn), original_count)

    def test_missing_columns_are_named(self):
        with self.assertRaisesRegex(ValueError, "continent"):
            tidy_data(pd.DataFrame([{"country": "Nigeria", "cases": 12}]))

    def test_invalid_csv_preserves_the_previous_table(self):
        with tempfile.TemporaryDirectory() as folder, closing(connect_database(":memory:")) as conn:
            records.load_csv(conn, RAW_FILE, clean_rows=tidy_data)
            original = records.get_all_records(conn)
            csv_path = Path(folder) / "bad.csv"
            for field, value in [("cases", "bad"), ("continent", ""), ("population", 2**63)]:
                with self.subTest(field=field):
                    bad_row = {**self.row, field: value}
                    pd.DataFrame([self.row, bad_row]).to_csv(csv_path, index=False)
                    with self.assertRaisesRegex(ValueError, "invalid row"):
                        records.load_csv(conn, csv_path, clean_rows=tidy_data)
                    pd.testing.assert_frame_equal(records.get_all_records(conn), original)

    def test_week_8_notebook_imports(self):
        from fetch_data import MUST_HAVE, RENAME
        self.assertEqual(RENAME, {})
        self.assertTrue(set(MUST_HAVE).issubset(KEEP))
        self.assertIn("country", MUST_HAVE)

    def test_nested_api_response(self):
        table = make_table({"results": [self.row]}, "results")
        self.assertEqual(tidy_data(table).iloc[0].country, "Nigeria")
        with self.assertRaisesRegex(ValueError, "results"):
            make_table({"message": "unavailable"}, "results")

    def test_small_download_cannot_replace_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            saved = Path(folder) / "raw.csv"
            saved.write_text("previous snapshot")
            with patch("fetch_data.RAW_FILE", saved):
                with self.assertRaisesRegex(ValueError, "50 usable records"):
                    save_data(tidy_data(pd.DataFrame([self.row])), saved)
            self.assertEqual(saved.read_text(), "previous snapshot")

    def test_extra_field_cannot_shift_country_columns(self):
        with tempfile.TemporaryDirectory() as folder, closing(connect_database(":memory:")) as conn:
            source = Path(folder) / "countries.csv"
            source.write_text(",".join(KEEP) + '\n"Congo, Rep.",Africa,10,2,6,15,40,2\n')
            records.load_csv(conn, source, clean_rows=tidy_data)
            before = records.get_all_records(conn)
            self.assertEqual(before.country.tolist(), ["Congo, Rep."])
            for bad_row in ("Nigeria,Africa,25,2,21,100,200,2,0",
                            "Nigeria,Africa,25,2,21,100,200",
                            '"Nigeria,Africa,25,2,21,100,200,2'):
                with self.subTest(row=bad_row):
                    source.write_text(",".join(KEEP) + "\n" + bad_row + "\n")
                    with self.assertRaises(ValueError):
                        records.load_csv(conn, source, clean_rows=tidy_data)
                    pd.testing.assert_frame_equal(records.get_all_records(conn), before)

    def test_duplicate_csv_header_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder, closing(connect_database(":memory:")) as conn:
            source = Path(folder) / "countries.csv"
            source.write_text(",".join(KEEP) + ",cases\nNigeria,Africa,25,2,21,100,200,2,50\n")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                records.load_csv(conn, source, clean_rows=tidy_data)
