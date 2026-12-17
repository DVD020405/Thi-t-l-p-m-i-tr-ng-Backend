"""Unit checks of local-only configuration; never start containers."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dev


class DevConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        (directory / ".env.example").write_text(
            (dev.DOCKER / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")
        self.env_file = directory / ".env"
        self.patch1 = patch.object(dev, "DOCKER", directory)
        self.patch2 = patch.object(dev, "ENV_FILE", self.env_file)
        self.patch1.start()
        self.patch2.start()
        self.addCleanup(self.patch1.stop)
        self.addCleanup(self.patch2.stop)

    def test_init_random_credentials_and_no_overwrite(self):
        dev.init()
        first = self.env_file.read_bytes()
        cfg = dev.parse_env(self.env_file)
        self.assertNotEqual(cfg["POSTGRES_ADMIN_PASSWORD"], cfg["POSTGRES_APP_PASSWORD"])
        self.assertRegex(cfg["DEV_HTTP_PASSWORD"], r"^[0-9a-f]{48}$")
        dev.init()
        self.assertEqual(first, self.env_file.read_bytes())

    def test_only_local_database_and_profile(self):
        dev.init()
        with patch.dict(os.environ, {"DB_URL": "jdbc:postgresql://bank.invalid/db",
                                     "SPRING_PROFILES_ACTIVE": "oidc"}):
            cfg, env = dev.local_env()
        self.assertEqual("dev", env["SPRING_PROFILES_ACTIVE"])
        self.assertTrue(env["DB_URL"].startswith("jdbc:postgresql://127.0.0.1:"))
        self.assertEqual("false", env["CAMUNDA_CLIENT_ENABLED"])
        self.assertEqual(cfg["POSTGRES_APP_USER"], env["DB_USERNAME"])

    def test_placeholder_credentials_fail(self):
        dev.init()
        entries = dev.parse_env(self.env_file)
        old = entries["POSTGRES_APP_PASSWORD"]
        self.env_file.write_text(self.env_file.read_text().replace(old, "change-me"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "POSTGRES_APP_PASSWORD"):
            dev.local_env()

    def test_duplicate_env_keys_fail(self):
        dev.init()
        with self.env_file.open("a", encoding="utf-8") as stream:
            stream.write("POSTGRES_PORT=5433\n")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            dev.local_env()


if __name__ == "__main__":
    unittest.main()
