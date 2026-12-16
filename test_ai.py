"""Check the three chat modes offline with local answers and simulated Groq events."""

import unittest
from unittest.mock import patch

import pandas as pd
import requests

from app_model.ai import (
    DOMAINS, INCIDENT, ChatError, Conversation,
    build_data_summary, build_incident_prompt, environment_key,
)

FIRST = b'data: {"choices":[{"delta":{"content":"Two "}}]}'
SECOND = b'data: {"choices":[{"delta":{"content":"entries."}}]}'
USAGE = b'data: {"choices":[],"usage":{"total_tokens":32}}'
DONE = b'data: [DONE]'


class ContextTests(unittest.TestCase):
    def test_only_groq_and_week_12_settings_are_used(self):
        self.assertEqual(environment_key({"XAI_API_KEY": "xai-example"}), "")
        settings = {"AI_API_KEY": "lab"}
        self.assertEqual(environment_key(settings), "lab")
        settings.update(GROQ_API_KEY="groq-example", XAI_API_KEY="xai-example")
        self.assertEqual(environment_key(settings), "groq-example")

    def test_summary_excludes_editable_labels_and_missing_values(self):
        data = pd.DataFrame({
            "country": ["Private name", "Another name"],
            "continent": ["Africa", "Private label"],
            "cases": [10, 20], "deaths": [2, None], "tests": [None, None],
        })
        summary = build_data_summary(data)
        self.assertIn("cases: 2 reported, mean 15.00", summary)
        self.assertIn("deaths: 1 reported, mean 2.00", summary)
        self.assertIn("Entries in Africa: 1", summary)
        self.assertNotIn("tests:", summary)
        self.assertNotIn("Private", summary)

    def test_each_domain_uses_its_own_instructions_and_context(self):
        incident = build_incident_prompt({**INCIDENT, "email": "private@example.com"})
        self.assertIn(INCIDENT["id"], incident)
        self.assertNotIn("private@example.com", incident)
        examples = {"Cybersecurity": incident, "Data Science": "Two countries.",
                    "IT Operations": "Import timed out."}
        for domain, context in examples.items():
            with self.subTest(domain=domain):
                messages = Conversation(domain, context).messages("Explain.")
                self.assertEqual([m["role"] for m in messages], ["system", "user"])
                self.assertIn(DOMAINS[domain], messages[0]["content"])
                self.assertIn(context, messages[0]["content"])


class ChatTests(unittest.TestCase):
    def setUp(self):
        mock_post = patch("app_model.ai.requests.post")
        self.post = mock_post.start()
        self.addCleanup(mock_post.stop)
        self.response = self.post.return_value.__enter__.return_value
        self.response.status_code = 200
        self.response.iter_lines.return_value = [FIRST, SECOND, USAGE, DONE]
        self.chat = Conversation("Data Science", "Two countries.")

    def test_stream_follow_up_and_clear(self):
        self.assertEqual(list(self.chat.ask("How many?", "demo-key")), ["Two ", "entries."])
        self.assertEqual(self.chat.last_tokens, 32)
        self.assertEqual(self.post.call_args.args[0], "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(self.post.call_args.kwargs["json"]["model"], "openai/gpt-oss-20b")
        self.assertFalse(self.post.call_args.kwargs["json"]["include_reasoning"])
        self.response.iter_lines.return_value = [FIRST, b'data: {"x_groq":{"usage":{"total_tokens":48}}}', DONE]
        list(self.chat.ask("Why?", "demo-key"))
        payload = self.post.call_args.kwargs["json"]
        self.assertTrue(payload["stream"])
        self.assertNotIn("demo-key", str(payload))
        self.assertEqual(payload["messages"][1:], [
            {"role": "user", "content": "How many?"},
            {"role": "assistant", "content": "Two entries."},
            {"role": "user", "content": "Why?"},
        ])
        self.assertEqual(self.chat.last_tokens, 48)
        self.chat.clear()
        self.assertEqual(self.chat.history, [])
        self.assertIsNone(self.chat.last_tokens)

    def test_groq_is_the_only_online_provider_across_domains(self):
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                chat = Conversation(domain, "Example.")
                self.assertEqual("".join(chat.ask("Explain.", "demo-key")), "Two entries.")
                request = self.post.call_args
                self.assertEqual(request.args[0], "https://api.groq.com/openai/v1/chat/completions")
                self.assertFalse(request.kwargs["allow_redirects"])
                self.assertEqual(request.kwargs["headers"]["Authorization"], "Bearer demo-key")
                body = request.kwargs["json"]
                self.assertEqual(body["model"], "openai/gpt-oss-20b")
                self.assertTrue(body["stream_options"]["include_usage"])
                self.assertIn(DOMAINS[domain], body["messages"][0]["content"])
                self.assertEqual(chat.last_tokens, 32)
                self.assertEqual(len(chat.history), 2)

    def test_rejects_xai_and_keys_in_questions(self):
        for question, key in [("Explain.", "xai-example"), ("Use xai-example", "demo-key"),
                              ("Use gsk_example", "demo-key")]:
            with self.assertRaises(ChatError):
                list(self.chat.ask(question, key))
        self.post.assert_not_called()

    def test_local_answers_never_make_requests(self):
        for domain in DOMAINS:
            chat = Conversation(domain, "Example.", local=True)
            self.assertTrue("".join(chat.ask("Help", "demo-key")))
            self.assertIsNone(chat.last_tokens)
            self.assertEqual(len(chat.history), 2)
        self.post.assert_not_called()

    def test_rate_limit_makes_no_paid_retry(self):
        self.response.status_code = 429
        with self.assertRaisesRegex(ChatError, "usage limit"):
            list(self.chat.ask("Explain.", "demo-key"))
        self.post.assert_called_once()
        self.assertEqual(self.chat.history, [])

    def test_rejected_input_makes_no_request(self):
        for question, key in [("Hello", ""), (" ", "demo-key"), ("Use demo-key", "demo-key")]:
            with self.assertRaises(ChatError):
                list(self.chat.ask(question, key))
        self.post.assert_not_called()

    def test_failed_replies_preserve_previous_exchange(self):
        list(self.chat.ask("How many?", "demo-key"))
        previous = self.chat.history.copy()
        for events in ([FIRST], [DONE], [b"data: invalid"], [FIRST, b'data: {"error":"failed"}']):
            self.response.iter_lines.return_value = events
            with self.assertRaises(ChatError):
                list(self.chat.ask("Why?", "demo-key"))
            self.assertEqual(self.chat.history, previous)
            self.assertEqual(self.chat.last_tokens, 32)

    def test_request_errors_hide_provider_details(self):
        self.response.status_code = 401
        self.response.text = "private details"
        for error in (None, requests.Timeout("private details")):
            self.post.side_effect = error
            with self.assertRaises(ChatError) as caught:
                list(self.chat.ask("Hello", "demo-key"))
            self.assertNotIn("private details", str(caught.exception))
            self.assertEqual(self.chat.history, [])
