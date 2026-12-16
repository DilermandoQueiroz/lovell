import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from groups import OptionError, parse_group, parse_groups


class GroupsTest(unittest.TestCase):
    def test_default_path(self):
        self.assertEqual(parse_group("dev"), ("pyproject.toml", "dev"))

    def test_explicit_pyproject(self):
        self.assertEqual(parse_group("sub/pyproject.toml:Test_Tools"), ("sub/pyproject.toml", "test-tools"))

    def test_other_file_is_refused(self):
        with self.assertRaisesRegex(OptionError, "group paths use local 'pyproject.toml' or 'pylock.toml' files"):
            parse_group("requirements.txt:dev")

    def test_duplicates_are_dropped(self):
        self.assertEqual(parse_groups(["dev", "dev", "docs"]), [("pyproject.toml", "dev"), ("pyproject.toml", "docs")])

    def test_empty_name(self):
        with self.assertRaises(OptionError):
            parse_group("pyproject.toml:")
