import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import validators
from validators import ne


class HiddenValidatorsTest(unittest.TestCase):
    def test_rejects_the_value(self):
        with self.assertRaises(ValueError) as caught:
            ne(0)("count", 0)
        self.assertEqual(str(caught.exception), "'count' must be != 0: 0")

    def test_accepts_other_values(self):
        for value in (1, -1, 0.5):
            ne(0)("count", value)

    def test_repr_and_export(self):
        self.assertEqual(repr(ne(0)), "<Validator(!= 0)>")
        self.assertIn("ne", validators.__all__)
