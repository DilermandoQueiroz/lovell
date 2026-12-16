import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import math
from fractions import Fraction

from approx import approximate, continued_fraction, convergents


class ApproxTest(unittest.TestCase):
    def test_continued_fraction(self):
        self.assertEqual(continued_fraction(Fraction(415, 93)), [4, 2, 6, 7])

    def test_convergents(self):
        self.assertEqual(convergents([3, 7, 16]), [3, Fraction(22, 7), Fraction(355, 113)])

    def test_exact_values(self):
        self.assertEqual(approximate(0.5, 10), Fraction(1, 2))
        self.assertEqual(approximate(Fraction(3, 7), 7), Fraction(3, 7))

    def test_convergent_is_best(self):
        self.assertEqual(approximate(math.pi, 7), Fraction(22, 7))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            approximate(1.5, 0)
