"""Exercise the offline helper with the same summaries as the assistant page."""

import unittest

import pandas as pd

from app_model.ai import INCIDENT, SERVICE, build_data_summary, build_incident_prompt
from app_model.local_answers import local_answer
from app_model.trends import CountryComparison


class LocalAnswerTests(unittest.TestCase):
    def setUp(self):
        self.records = pd.DataFrame({
            "continent": ["Africa", "Asia", "Europe"],
            "cases": [10, 15, None], "deaths": [0, None, None], "tests": [None] * 3,
        })
        self.summary = build_data_summary(self.records)

    def test_africa_percentage_follows_edits(self):
        question = "What percentage of the entries are in Africa?"
        reply = local_answer("Data Science", question, self.summary)
        self.assertIn("1 of 3", reply)
        self.assertIn("33.33%", reply)
        self.records.loc[0, "continent"] = "Asia"
        reply = local_answer("Data Science", question, build_data_summary(self.records))
        self.assertIn("0.00%", reply)

    def test_empty_table_has_no_percentage(self):
        summary = build_data_summary(pd.DataFrame())
        reply = local_answer("Data Science", "What share is in Africa?", summary)
        self.assertIn("0 entries", reply)
        self.assertNotIn("%", reply)

    def test_counts_and_metrics_keep_missing_values_distinct_from_zero(self):
        self.assertIn("3 entries", local_answer("Data Science", "How many rows?", self.summary))
        reply = local_answer("Data Science", "Average cases, deaths and tests?", self.summary)
        self.assertIn("Cases: 2 reported, mean 12.50", reply)
        self.assertIn("Deaths: 1 reported, mean 0.00", reply)
        self.assertIn("Tests: no reported values", reply)
        regional = local_answer("Data Science", "Average cases in Africa?", self.summary)
        self.assertNotIn("12.50", regional)

    def test_regional_questions_do_not_get_global_figures(self):
        for question in ["Average cases in Europe?", "How many rows in Asia?"]:
            with self.subTest(question=question):
                answer = local_answer("Data Science", question, self.summary)
                self.assertIn("Dashboard", answer)
                self.assertNotIn("12.50", answer)
                self.assertNotIn("3 entries", answer)

    def test_comparison_uses_attached_units_and_missing_endpoints(self):
        data = pd.DataFrame({
            "country": ["A", "A", "B"], "year": [2020, 2021, 2020], "internet": [15, 17, 22],
        })
        selected = CountryComparison(data, ["A", "B"], "Internet use", 2020, 2021)
        question = "How did these countries change over the selected years?"
        self.assertIn("Open Compare", local_answer("Data Science", question, self.summary))
        context = self.summary + "\n" + selected.summary()
        reply = local_answer("Data Science", question, context)
        self.assertIn("2020 to 2021", reply)
        self.assertIn("Change (percentage points): +2.00", reply)
        self.assertIn("Change (percentage points): No data", reply)
        self.assertIn("33.33%", local_answer("Data Science", "How many in Africa?", context))

    def test_classroom_suggestions(self):
        incident = build_incident_prompt(INCIDENT)
        reply = local_answer("Cybersecurity", "What should the team do first, and why?", incident)
        self.assertIn("withdraw access", reply)
        self.assertIn("Medium", reply)
        self.assertIn("no evidence", reply)
        question = "What can users still do while the import is checked?"
        reply = local_answer("IT Operations", question, SERVICE)
        self.assertIn("previous snapshot", reply)
        self.assertIn("09:00", reply)
        self.assertIn("unknown", reply)

    def test_unrecognised_requests_offer_help_without_echoing_the_question(self):
        for domain, context in [("Data Science", self.summary), ("IT Operations", SERVICE),
                                ("Cybersecurity", build_incident_prompt(INCIDENT))]:
            with self.subTest(domain=domain):
                reply = local_answer(domain, "Tell me a joke", context)
                self.assertIn("Offline", reply)
                self.assertNotIn("joke", reply)


if __name__ == "__main__":
    unittest.main()
