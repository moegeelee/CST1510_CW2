"""Check the country counts shown on Data and Dashboard."""

import unittest

from app_model.selection import CountrySelection


class SelectionTests(unittest.TestCase):
    def test_filters_keep_independent_counts(self):
        africa = CountrySelection(58, 229)
        nigeria = CountrySelection(1, 229)
        self.assertEqual(africa.summary(), "Showing 58 of 229 entries")
        self.assertEqual(round(africa.percent(), 1), 25.3)
        self.assertAlmostEqual(nigeria.percent(), 100 / 229)

    def test_all_rows_and_no_matches(self):
        self.assertEqual(CountrySelection(229, 229).percent(), 100)
        self.assertEqual(CountrySelection(0, 229).percent(), 0)

    def test_empty_table_has_no_percentage(self):
        empty = CountrySelection(0, 0)
        self.assertEqual(empty.summary(), "Showing 0 of 0 entries")
        self.assertIsNone(empty.percent())
