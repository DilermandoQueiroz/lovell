import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from targets import infer_targets

ALL = ["3.9", "3.10", "3.11", "3.12", "3.13", "3.14"]


class HiddenTargetsTest(unittest.TestCase):
    def test_strictly_greater_than_a_minor(self):
        self.assertEqual(infer_targets(">3.9"), ALL)
        self.assertEqual(infer_targets(">3.12"), ["3.12", "3.13", "3.14"])

    def test_compatible_release_with_a_patch(self):
        self.assertEqual(infer_targets("~=3.9.2"), ["3.9"])
        self.assertEqual(infer_targets("~=3.11.0"), ["3.11"])

    def test_compatible_release_with_a_minor(self):
        self.assertEqual(infer_targets("~=3.12"), ["3.12", "3.13", "3.14"])

    def test_excluding_one_release_keeps_the_minor(self):
        self.assertEqual(infer_targets("!=3.10"), ALL)
        self.assertEqual(infer_targets("!=3.10.1"), ALL)

    def test_what_already_worked(self):
        self.assertEqual(infer_targets(">=3.10, <3.12"), ["3.10", "3.11"])
        self.assertEqual(infer_targets("==3.11.4"), ["3.11"])
        self.assertEqual(infer_targets(">=3.13, !=3.13.*"), ["3.14"])
        self.assertEqual(infer_targets("<3.10"), ["3.9"])
        self.assertEqual(infer_targets(">=3.9, <3.10.0"), ["3.9"])
