"""Run the SQLite registration and login checks with python -m unittest -v."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app_model import users
from app_model.db import connect_database
from app_model.schema import create_user_table


class AuthTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "app.db"
        self.conn = connect_database(self.path)
        self.addCleanup(self.conn.close)
        create_user_table(self.conn)
        self.password = "practice123"

    def test_login_before_registration(self):
        ok, _ = users.login_user(self.conn, "anna", self.password)
        self.assertFalse(ok)
        self.assertEqual(users.get_all_users(self.conn), [])

    def test_invalid_registration_leaves_database_empty(self):
        for name, password in [("anna", "short"), ("   ", self.password),
                               ("an,na", self.password), ("anna", "é" * 37)]:
            with self.subTest(name=name, length=len(password)):
                ok, _ = users.register_user(self.conn, name, password)
                self.assertFalse(ok)
        self.assertEqual(users.get_all_users(self.conn), [])

    def test_registered_user_can_log_in_after_reopening(self):
        ok, _ = users.register_user(self.conn, " Anna ", self.password)
        self.assertTrue(ok)
        self.conn.close()
        reopened = connect_database(self.path)
        self.addCleanup(reopened.close)
        self.assertEqual(users.get_user(reopened, "anna")[1], "Anna")
        ok, _ = users.login_user(reopened, "ANNA", self.password)
        self.assertTrue(ok)

    def test_duplicate_preserves_original_account(self):
        users.register_user(self.conn, "anna", self.password)
        original = users.get_all_users(self.conn)
        ok, _ = users.register_user(self.conn, "Anna", "different123")
        self.assertFalse(ok)
        self.assertEqual(users.get_all_users(self.conn), original)

    def test_wrong_password_and_unknown_name_get_same_message(self):
        users.register_user(self.conn, "anna", self.password)
        wrong = users.login_user(self.conn, "anna", "different123")
        unknown = users.login_user(self.conn, "alex", self.password)
        self.assertFalse(wrong[0])
        self.assertEqual(wrong, unknown)

    def test_same_password_has_a_different_hash_for_each_account(self):
        for name in ["anna", "alex"]:
            users.register_user(self.conn, name, self.password)
        first, second = users.get_all_users(self.conn)
        self.assertNotEqual(first[2], second[2])
        for user in [first, second]:
            self.assertNotIn(self.password, user[2])
            self.assertTrue(users.is_valid_hash(self.password, user[2]))

    def test_unicode_account_keeps_its_display_name(self):
        self.assertTrue(users.register_user(self.conn, "Straße", self.password)[0])
        self.assertTrue(users.login_user(self.conn, "STRASSE", self.password)[0])
        self.assertFalse(users.register_user(self.conn, "Strasse", self.password)[0])
        self.assertEqual(users.get_user(self.conn, "strasse")[1], "Straße")

    def test_migration_keeps_existing_hashes_and_account_edits(self):
        original_hash = users.generate_hash(self.password)
        legacy = self.path.with_name("users.txt")
        legacy.write_text(f"anna,{original_hash}\nalex,{original_hash.encode()!r}\n")
        self.assertEqual(users.migrate_users_file(self.conn, legacy), 2)
        self.assertEqual(users.get_user(self.conn, "anna")[2], original_hash)
        self.assertTrue(users.login_user(self.conn, "alex", self.password)[0])
        self.assertEqual(users.update_role(self.conn, "anna", "admin"), 1)
        self.assertEqual(users.delete_user(self.conn, "alex"), 1)
        self.assertEqual(users.migrate_users_file(self.conn, legacy), 0)
        self.assertEqual(users.get_user(self.conn, "anna")[3], "admin")
        self.assertIsNone(users.get_user(self.conn, "alex"))


if __name__ == "__main__":
    unittest.main()
