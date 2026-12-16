import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from version import Version, bump


class VersionTest(unittest.TestCase):
    def test_round_trip(self):
        for text in ("1.2.3", "1.2.3rc1", "1.2.3.dev4", "2.0b1.dev2"):
            self.assertEqual(str(Version.parse(text)), text)

    def test_release_rules(self):
        self.assertEqual(bump("1.2.3", "major"), "2.0.0")
        self.assertEqual(bump("1.2.3", "minor"), "1.3.0")
        self.assertEqual(bump("1.2.3", "patch"), "1.2.4")
        self.assertEqual(bump("1.2.3rc1", "patch"), "1.2.3")

    def test_prerelease(self):
        self.assertEqual(bump("1.2.3", "prerelease"), "1.2.4a0")
        self.assertEqual(bump("1.2.3a1", "prerelease"), "1.2.3a2")
        self.assertEqual(bump("1.2.3a1", "prerelease", next_phase=True), "1.2.3b0")
