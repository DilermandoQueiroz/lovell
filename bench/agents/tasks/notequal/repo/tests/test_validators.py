import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from validators import gt, in_, le, lt, max_len


class ValidatorsTest(unittest.TestCase):
    def test_bounds(self):
        lt(3)("count", 2)
        with self.assertRaisesRegex(ValueError, r"'count' must be < 3: 3"):
            lt(3)("count", 3)
        le(3)("count", 3)
        self.assertEqual(repr(gt(0)), "<Validator(> 0)>")

    def test_other_validators(self):
        in_({"a", "b"})("mode", "a")
        with self.assertRaises(ValueError):
            max_len(2)("tag", "abc")
