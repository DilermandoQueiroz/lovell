import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from archive import UnsafeMemberError, check_members, common_prefix, is_inside


class ArchiveTest(unittest.TestCase):
    def test_members_inside_the_destination(self):
        self.assertEqual(check_members("/srv/out", ["a.txt"]), ["/srv/out/a.txt"])

    def test_escaping_member_is_rejected(self):
        with self.assertRaises(UnsafeMemberError):
            check_members("/srv/out", ["../a.txt"])

    def test_directory_is_inside_itself(self):
        self.assertTrue(is_inside("/srv/out", "/srv/out"))

    def test_common_prefix(self):
        self.assertEqual(common_prefix(["pkg/a.py", "pkg/b/c.py"]), "pkg")
