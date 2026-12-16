import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from jobs import CycleError, parse_dependencies


class JobsTest(unittest.TestCase):
    def test_parse_dependencies(self):
        self.assertEqual(parse_dependencies("a -> b\n\n b->c "), [("a", "b"), ("b", "c")])

    def test_cycle_error_message(self):
        self.assertEqual(str(CycleError(["a", "b"])), "cycle among: a, b")
