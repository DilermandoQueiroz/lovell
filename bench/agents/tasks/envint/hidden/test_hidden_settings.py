import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from settings import Settings, SettingsError


class HiddenSettingsTest(unittest.TestCase):
    def test_invalid_integer_names_the_variable(self):
        with self.assertRaises(SettingsError) as caught:
            Settings(environ={"APP_TIMEOUT": "soon"}).get("timeout")
        self.assertEqual(
            str(caught.exception), "Invalid value for environment variable APP_TIMEOUT: 'soon'"
        )

    def test_every_integer_setting_is_checked(self):
        with self.assertRaisesRegex(SettingsError, "APP_MAX_WORKERS"):
            Settings(environ={"APP_MAX_WORKERS": "many"}).get("max-workers")

    def test_booleans_keep_coercing(self):
        self.assertIs(Settings(environ={"APP_PARALLEL": "maybe"}).get("parallel"), False)

    def test_valid_integer_still_works(self):
        self.assertEqual(Settings(environ={"APP_TIMEOUT": " 30 "}).get("timeout"), 30)
