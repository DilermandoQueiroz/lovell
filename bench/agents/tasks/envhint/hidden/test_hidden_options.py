import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from options import Option


class HiddenOptionTest(unittest.TestCase):
    def test_several_envvars(self):
        option = Option("token", envvar=["APP_TOKEN", "TOKEN"], show_envvar=True)
        self.assertEqual(option.error_hint(), "'--token' (env var: 'APP_TOKEN', 'TOKEN')")
        self.assertEqual(option.help_extra(), "[env var: APP_TOKEN, TOKEN]")

    def test_tuple_of_envvars(self):
        option = Option("token", envvar=("A",), show_envvar=True)
        self.assertEqual(option.error_hint(), "'--token' (env var: 'A')")

    def test_empty_list_is_no_envvar(self):
        option = Option("token", envvar=[], show_envvar=True)
        self.assertEqual(option.error_hint(), "'--token'")
        self.assertEqual(option.help_extra(), "")
        self.assertEqual(option.help_extra(prefix="APP"), "[env var: APP_TOKEN]")

    def test_single_envvar_is_unchanged(self):
        option = Option("token", envvar="APP_TOKEN", show_envvar=True)
        self.assertEqual(option.error_hint(), "'--token' (env var: 'APP_TOKEN')")
