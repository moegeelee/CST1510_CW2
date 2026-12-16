"""Check the local and demonstration settings without opening DATA/app.db."""

from contextlib import closing
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from app_model import session
from app_model.db import connect_database


class SessionTests(unittest.TestCase):
    def test_private_key_is_local_only(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(session, "st") as app:
            app.secrets = {"GROQ_API_KEY": "local-example"}
            self.assertEqual(session.configured_key(), "local-example")
            os.environ["GROQ_API_KEY"] = "replacement"
            self.assertEqual(session.configured_key(), "replacement")
            os.environ["CW2_DEMO"] = "true"
            self.assertEqual(session.configured_key(), "")
            app.secrets["demo"] = {"groq_key": "hosted-example"}
            self.assertEqual(session.configured_key(), "hosted-example")
            os.environ["CW2_DEMO"] = "false"
            self.assertEqual(session.configured_key(), "replacement")

    def test_local_mode_and_cloud_setting(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(session, "st") as app:
            app.secrets.get.side_effect = FileNotFoundError
            self.assertFalse(session.is_demo())
            app.secrets = {"CW2_DEMO": True}
            self.assertTrue(session.is_demo())
            app.secrets = {}
            self.assertFalse(session.is_demo())

    def test_demo_databases_are_private_to_each_session(self):
        first, second = {}, {}
        with patch.dict(os.environ, CW2_DEMO="1"), patch.object(session, "st") as app:
            app.session_state = first
            with closing(session.connect_app_database()) as conn:
                self.addCleanup(first["demo_folder"].cleanup)
                conn.execute("CREATE TABLE example (id INTEGER)")

            for state, expected in [(second, 0), (first, 1)]:
                app.session_state = state
                with closing(session.connect_app_database()) as conn:
                    if state is second:
                        self.addCleanup(second["demo_folder"].cleanup)
                    found = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='example'")
                    self.assertEqual(found.fetchone()[0], expected)

    def test_local_answers_stay_local_after_compare(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "test.db"
            with (
                patch.object(session, "is_demo", return_value=False),
                patch.object(session, "connect_database", lambda: connect_database(db)),
                patch.object(session, "configured_key", return_value="example"),
                patch("app_model.ai.requests.post") as post,
            ):
                app = AppTest.from_file(str(Path(__file__).with_name("main.py"))).run()
                app.session_state["logged_in"] = True
                app.session_state["username"] = "Test"
                app.switch_page("pages/4_Assistant.py").run()
                app.toggle(key="assistant_offline").set_value(True).run()
                app.switch_page("pages/5_Compare.py").run()
                next(b for b in app.button if b.label == "Ask about this comparison").click().run()
                self.assertTrue(app.toggle(key="assistant_offline").value)
                app.chat_input[0].set_value("What changed?").run()
                self.assertFalse(app.exception)
                self.assertEqual(len(app.chat_message), 2)
                post.assert_not_called()

    def test_logout_forgets_chat_and_key(self):
        with patch.object(session, "st") as app:
            app.session_state = {
                "assistant_chats": {"Cybersecurity": ["hi"]},
                "assistant_comparison": "Nigeria and UAE",
                "assistant_key": "example",
            }
            session.log_in("Alex", "user")
            session.log_out()
            self.assertEqual(app.session_state, {"logged_in": False, "username": "", "role": ""})

    def test_public_home_has_no_intro_or_demo_banner(self):
        with patch.dict(os.environ, CW2_DEMO="true"):
            app = AppTest.from_file(str(Path(__file__).with_name("main.py"))).run()
            self.addCleanup(app.session_state["demo_folder"].cleanup)
            self.assertFalse(app.exception)
            self.assertEqual([tab.label for tab in app.tabs], ["Log in", "Register"])
            self.assertFalse(app.info)
            self.assertFalse(app.caption)
            app.session_state["logged_in"] = True
            app.session_state["username"] = "Test"
            app.run()
            self.assertFalse(app.exception)
            self.assertFalse(app.info)
            self.assertFalse(app.caption)

    def test_demo_handles_a_groq_limit_in_each_domain(self):
        examples = {
            "Data Science": ("What percentage of entries are in Africa?", "58 of 229"),
            "Cybersecurity": ("What should the team do first?", "withdraw access"),
            "IT Operations": ("Is the dashboard online?", "previous snapshot"),
        }
        with (
            patch.dict(os.environ, CW2_DEMO="true"),
            patch.object(session, "configured_key", return_value="example"),
            patch("app_model.ai.requests.post") as post,
        ):
            post.return_value.__enter__.return_value.status_code = 429
            app = AppTest.from_file(str(Path(__file__).with_name("main.py"))).run()
            self.addCleanup(app.session_state["demo_folder"].cleanup)
            app.session_state["logged_in"] = True
            app.session_state["username"] = "Test"
            app.switch_page("pages/4_Assistant.py").run()
            for index, (domain, (question, expected)) in enumerate(examples.items(), 1):
                with self.subTest(domain=domain):
                    app.selectbox(key="assistant_domain").set_value(domain).run()
                    app.toggle(key="assistant_offline").set_value(False).run()
                    self.assertFalse(any(b.label.endswith("?") for b in app.button))
                    app.chat_input[0].set_value(question).run()
                    self.assertFalse(app.exception)
                    self.assertTrue(app.toggle(key="assistant_offline").value)
                    self.assertIn("usage limit", app.info[0].value)
                    chats = app.session_state["assistant_chats"]
                    self.assertEqual(chats[("Groq", domain)].history, [])
                    self.assertIn(expected, chats[("Local answers", domain)].history[-1]["content"])
                    self.assertEqual(post.call_count, index)

    def test_cloud_key_and_session_allowance(self):
        with patch.dict(os.environ, {}, clear=True), patch("app_model.ai.requests.post") as post:
            response = post.return_value.__enter__.return_value
            response.status_code = 200
            response.iter_lines.return_value = [
                b'data: {"choices":[{"delta":{"content":"**25.33%**"}}]}',
                b'data: [DONE]',
            ]
            app = AppTest.from_file(str(Path(__file__).with_name("main.py")))
            app.secrets = {"CW2_DEMO": True, "demo": {"groq_key": "cloud-example"}}
            app.run()
            self.addCleanup(app.session_state["demo_folder"].cleanup)
            app.session_state["logged_in"] = True
            app.session_state["username"] = "Test"
            app.session_state["demo_requests"] = 11
            app.switch_page("pages/4_Assistant.py").run()
            self.assertFalse(app.text_input)
            app.chat_input[0].set_value("What percentage of entries are in Africa?").run()
            self.assertIn("25.33%", [item.value for item in app.text])
            self.assertEqual(app.session_state["demo_requests"], 12)
            self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer cloud-example")
            app.selectbox(key="assistant_domain").set_value("IT Operations").run()
            app.chat_input[0].set_value("Is the dashboard online?").run()
            self.assertFalse(app.exception)
            self.assertIn("12 Groq requests", app.info[0].value)
            self.assertTrue(app.toggle(key="assistant_offline").value)
            post.assert_called_once()
