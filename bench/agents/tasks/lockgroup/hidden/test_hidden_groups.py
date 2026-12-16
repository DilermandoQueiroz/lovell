import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from groups import OptionError, parse_group

REFUSED = "group paths use local 'pyproject.toml' or 'pylock.toml' files"


class HiddenGroupsTest(unittest.TestCase):
    def test_lock_files(self):
        self.assertEqual(parse_group("pylock.toml:dev"), ("pylock.toml", "dev"))
        self.assertEqual(parse_group("locks/pylock.ci.toml:dev"), ("locks/pylock.ci.toml", "dev"))

    def test_urls_are_refused(self):
        for value in ("https://example.com/pylock.toml:dev", "file:///tmp/pylock.toml:dev"):
            with self.subTest(value=value), self.assertRaisesRegex(OptionError, REFUSED):
                parse_group(value)

    def test_other_names_are_refused(self):
        for value in ("requirements.txt:dev", "pylock.toml.bak:dev", "pylock..toml:dev", "mypylock.toml:dev"):
            with self.subTest(value=value), self.assertRaisesRegex(OptionError, REFUSED):
                parse_group(value)

    def test_pyproject_still_works(self):
        self.assertEqual(parse_group("dev"), ("pyproject.toml", "dev"))
