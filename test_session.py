"""Check the local and demonstration settings without opening DATA/app.db."""

from contextlib import closing
import os
import unittest
from unittest.mock import patch

from app_model import session


class SessionTests(unittest.TestCase):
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
