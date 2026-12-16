import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from settings import Settings, SettingsError


class SettingsTest(unittest.TestCase):
    def test_defaults_and_values(self):
        self.assertEqual(Settings(environ={}).get("timeout"), 15)
        self.assertEqual(Settings({"timeout": 3}, environ={}).get("timeout"), 3)

    def test_environment_overrides(self):
        environ = {"APP_MAX_WORKERS": "8", "APP_PARALLEL": "no"}
        self.assertEqual(Settings(environ=environ).get("max-workers"), 8)
        self.assertIs(Settings(environ=environ).get("parallel"), False)

    def test_invalid_integer_from_environment(self):
        with self.assertRaisesRegex(ValueError, "invalid literal"):
            Settings(environ={"APP_TIMEOUT": "soon"}).get("timeout")

    def test_unknown_setting(self):
        with self.assertRaises(SettingsError):
            Settings(environ={}).get("colour")
