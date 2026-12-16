import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from archive import UnsafeMemberError, check_members, is_inside


class HiddenArchiveTest(unittest.TestCase):
    def test_root_contains_everything(self):
        self.assertTrue(is_inside("/", "/etc/passwd"))
        self.assertEqual(check_members("/", ["tmp/report.txt"]), ["/tmp/report.txt"])

    def test_sibling_with_a_shared_prefix_is_outside(self):
        self.assertFalse(is_inside("/srv/data", "/srv/database"))

    def test_escaping_member_is_still_rejected(self):
        with self.assertRaises(UnsafeMemberError):
            check_members("/srv/out", ["../../etc/passwd"])

    def test_trailing_separator_on_the_destination(self):
        self.assertTrue(is_inside("/srv/out/", "/srv/out/a.txt"))
