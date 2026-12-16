import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from auth import AuthError, Authenticator
from settings import Config

MESSAGE = (
    "The repository 'internal' is missing a url. "
    "Set it with `app config repositories.internal <url>`."
)


class HiddenAuthTest(unittest.TestCase):
    def test_missing_url(self):
        auth = Authenticator(Config({"repositories": {"internal": {}}}))
        with self.assertRaises(AuthError) as caught:
            auth.auth_for("https://pkg.example.com/")
        self.assertEqual(str(caught.exception), MESSAGE)

    def test_empty_url(self):
        auth = Authenticator(Config({"repositories": {"internal": {"url": ""}}}))
        with self.assertRaisesRegex(AuthError, "repositories.internal"):
            auth.repository_for("https://pkg.example.com/")

    def test_configured_repositories_still_work(self):
        auth = Authenticator(Config({"repositories": {"a": {"url": "https://a.example.com/"}}}))
        self.assertEqual(auth.repository_for("https://a.example.com/x").name, "a")
