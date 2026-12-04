import os
import unittest
from unittest.mock import MagicMock, patch

from database.connection import engine
from database.models import User
from pydantic import ValidationError
from schemas.auth import RegisterRequest
from services.auth_service import (
    create_access_token,
    decode_access_token,
    get_jwt_secret,
    hash_password,
    verify_password,
)
from services.database_service import check_database_connection


class AuthServiceTests(unittest.TestCase):
    def test_registration_email_respects_database_column_limit(self):
        with self.assertRaises(ValidationError):
            RegisterRequest(
                name="Example User",
                email=f"{'a' * 245}@example.com",
                password="secure-password",
            )

    def test_password_hashing_and_verification(self):
        password = "correct horse battery staple"
        password_hash = hash_password(password)

        self.assertNotEqual(password_hash, password)
        self.assertTrue(verify_password(password, password_hash))
        self.assertFalse(verify_password("incorrect", password_hash))

    def test_password_hashing_rejects_more_than_72_utf8_bytes(self):
        with self.assertRaises(ValueError):
            hash_password("é" * 37)

    def test_production_requires_a_configured_strong_jwt_secret(self):
        with patch.dict(os.environ, {"APP_ENV": "production"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "JWT_SECRET"):
                get_jwt_secret()

        with patch.dict(
            os.environ,
            {"APP_ENV": "production", "JWT_SECRET": "short"},
            clear=True,
        ):
            with self.assertRaisesRegex(RuntimeError, "32 bytes"):
                get_jwt_secret()

        with patch.dict(
            os.environ,
            {"APP_ENV": "production", "JWT_SECRET": "s" * 32},
            clear=True,
        ):
            self.assertEqual(get_jwt_secret(), "s" * 32)

    def test_access_token_contains_user_identity(self):
        user = User(user_id=42, role="candidate", email="candidate@example.com")
        with patch.dict(
            os.environ,
            {
                "JWT_SECRET": "test-secret-for-talentmatch-service-tests-32-bytes",
                "JWT_ALGORITHM": "HS256",
                "ACCESS_TOKEN_EXPIRE_MINUTES": "5",
            },
        ):
            payload = decode_access_token(create_access_token(user))

        self.assertEqual(payload["sub"], "42")
        self.assertEqual(payload["role"], "candidate")
        self.assertEqual(payload["email"], "candidate@example.com")


class DatabaseServiceTests(unittest.TestCase):
    def test_sqlite_connections_enforce_foreign_keys(self):
        if engine.dialect.name != "sqlite":
            self.skipTest("SQLite-specific connection behavior")

        with engine.connect() as connection:
            self.assertEqual(
                connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one(),
                1,
            )

    def test_database_check_executes_a_simple_query(self):
        connection_context = MagicMock()
        with patch("services.database_service.engine.connect", return_value=connection_context):
            check_database_connection()

        connection_context.__enter__.return_value.execute.assert_called_once()


if __name__ == "__main__":
    unittest.main()
