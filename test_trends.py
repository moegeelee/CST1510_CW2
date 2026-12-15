"""Check the World Bank join and the figures passed to the assistant."""

import unittest

import pandas as pd

from app_model.trends import CountryComparison
from fetch_indicators import OUTPUT, SERIES, YEARS, bank_rows, prepare


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({
            "country": ["A", "A", "B", "B"],
            "year": [2020, 2022, 2020, 2022],
            "population": [500, 510, 210, 190],
            "internet": [25, 30, 0, None],
        })

    def compare(self, measure):
        return CountryComparison(self.data, ["A", "B"], measure, 2020, 2022)

    def test_population_change_is_end_minus_start(self):
        comparison = self.compare("Population")
        self.assertEqual(comparison.change("A"), 10)
        self.assertEqual(comparison.change("B"), -20)
        self.assertIn("Change (people): -20", comparison.summary())

    def test_percentage_points_and_missing_values(self):
        comparison = self.compare("Internet use")
        self.assertEqual(comparison.change("A"), 5)
        self.assertIsNone(comparison.change("B"))
        self.assertIn("percentage points", comparison.summary())
        self.assertIn("B: 2020 = 0.00, 2021 = No data, 2022 = No data", comparison.summary())

    def test_equal_years_or_equal_countries_are_rejected(self):
        for pair, start in [(["A", "A"], 2020), (["A", "B"], 2022)]:
            with self.assertRaises(ValueError):
                CountryComparison(self.data, pair, "Population", start, 2022)

    def test_file_has_one_row_per_location_and_year(self):
        data = pd.read_csv(OUTPUT)
        self.assertGreaterEqual(data["code"].nunique(), 50)
        self.assertFalse(data.duplicated(["code", "year"]).any())
        self.assertEqual(set(data["year"]), set(YEARS))
        self.assertTrue(data.groupby("code").size().eq(len(YEARS)).all())
        self.assertTrue(data["internet"].dropna().between(0, 100).all())


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.countries = [
            {"country": "UAE", "countryInfo": {"iso3": "ARE"}},
            {"country": "World", "countryInfo": {"iso3": "WLD"}},
        ]
        self.locations = [{"pages": 1, "total": 2}, [
            {"id": "ARE", "region": {"id": "MEA"}},
            {"id": "WLD", "region": {"id": "NA"}},
        ]]
        self.series = {}
        for indicator in SERIES.values():
            rows = [
                {"indicator": {"id": indicator}, "date": year, "countryiso3code": "ARE", "value": 40}
                for year in YEARS
            ]
            self.series[indicator] = [{"pages": 1, "total": len(rows)}, rows]

    def load(self):
        return prepare({"UAE", "World"}, self.countries, self.locations, self.series)

    def test_three_letter_join_excludes_regional_totals(self):
        table = self.load()
        self.assertEqual(set(table["country"]), {"UAE"})
        self.assertEqual(set(table["code"]), {"ARE"})
        self.assertEqual(len(table), len(YEARS))

    def test_invalid_percentage_stops_refresh(self):
        self.series["IT.NET.USER.ZS"][1][0]["value"] = 101
        with self.assertRaisesRegex(ValueError, "Invalid value"):
            self.load()

    def test_unread_pages_are_rejected(self):
        with self.assertRaises(ValueError):
            bank_rows([{"pages": 2, "total": 10}, []])
