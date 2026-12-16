import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from targets import SpecifierError, infer_targets


class TargetsTest(unittest.TestCase):
    def test_lower_bounds(self):
        self.assertEqual(infer_targets(">=3.12"), ["3.12", "3.13", "3.14"])
        self.assertEqual(infer_targets(">=3.12.4"), ["3.12", "3.13", "3.14"])
        self.assertEqual(infer_targets(">3.12.1"), ["3.12", "3.13", "3.14"])

    def test_ranges(self):
        self.assertEqual(infer_targets(">=3.10, <3.12"), ["3.10", "3.11"])
        self.assertEqual(infer_targets("<=3.10.2"), ["3.9", "3.10"])

    def test_wildcards(self):
        self.assertEqual(infer_targets("==3.11.*"), ["3.11"])
        self.assertEqual(infer_targets(">=3.13, !=3.13.*"), ["3.14"])

    def test_invalid(self):
        with self.assertRaises(SpecifierError):
            infer_targets(">= three")
