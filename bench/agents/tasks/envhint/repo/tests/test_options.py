import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from options import Option


class OptionTest(unittest.TestCase):
    def test_single_envvar(self):
        option = Option("token", envvar="APP_TOKEN", show_envvar=True)
        self.assertEqual(option.error_hint(), "'--token' (env var: 'APP_TOKEN')")
        self.assertEqual(option.help_extra(), "[env var: APP_TOKEN]")

    def test_prefix_fallback(self):
        option = Option("token", show_envvar=True)
        self.assertEqual(option.help_extra(prefix="APP"), "[env var: APP_TOKEN]")
        self.assertEqual(option.error_hint(), "'--token'")

    def test_hidden_envvar(self):
        option = Option("token", envvar="APP_TOKEN")
        self.assertEqual(option.help_extra(), "")
        self.assertEqual(option.error_hint(), "'--token'")

    def test_resolve(self):
        option = Option("token", envvar=["A", "B"], default="x")
        self.assertEqual(option.resolve({"B": "b"}), "b")
        self.assertEqual(option.resolve({}), "x")
