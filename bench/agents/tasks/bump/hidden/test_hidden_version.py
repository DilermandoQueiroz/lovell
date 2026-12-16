import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from version import bump


class HiddenVersionTest(unittest.TestCase):
    def test_prerelease_of_a_development_release(self):
        self.assertEqual(bump("1.2.3.dev1", "prerelease"), "1.2.3a0")
        self.assertEqual(bump("2.0.dev0", "prerelease"), "2.0a0")

    def test_next_phase_of_a_development_release(self):
        self.assertEqual(bump("1.2.3.dev1", "prerelease", next_phase=True), "1.2.3a0")

    def test_existing_rules_still_hold(self):
        self.assertEqual(bump("1.2.3", "prerelease"), "1.2.4a0")
        self.assertEqual(bump("1.2.3b2", "prerelease"), "1.2.3b3")
        self.assertEqual(bump("1.2.3b2", "prerelease", next_phase=True), "1.2.3rc0")
        self.assertEqual(bump("1.2.3.dev1", "patch"), "1.2.3")
