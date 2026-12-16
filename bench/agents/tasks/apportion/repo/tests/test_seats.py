import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fractions import Fraction

from seats import percentages


class SeatsTest(unittest.TestCase):
    def test_percentages(self):
        self.assertEqual(percentages([1, 3]), [Fraction(25), Fraction(75)])
        self.assertEqual(percentages([0, 0]), [0, 0])
