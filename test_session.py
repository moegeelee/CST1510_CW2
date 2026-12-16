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
