import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from auth import Authenticator
from settings import Config


def config():
    return Config(
        {
            "repositories": {
                "internal": {"url": "https://pkg.example.com/simple/"},
                "team": {"url": "https://pkg.example.com/simple/team"},
            },
            "http-basic": {"team": {"username": "ann", "password": "secret"}},
        }
    )


class AuthTest(unittest.TestCase):
    def test_longest_matching_repository_wins(self):
        repository = Authenticator(config()).repository_for("https://pkg.example.com/simple/team/x")
        self.assertEqual(repository.name, "team")

    def test_credentials(self):
        auth = Authenticator(config())
        self.assertEqual(auth.auth_for("https://pkg.example.com/simple/team/x"), ("ann", "secret"))
        self.assertIsNone(auth.auth_for("https://pkg.example.com/simple/x"))
        self.assertIsNone(auth.auth_for("https://other.example.com/"))

    def test_config_set(self):
        settings = Config()
        settings.set("repositories.extra.url", "https://x")
        self.assertEqual(settings.get("repositories.extra.url"), "https://x")
