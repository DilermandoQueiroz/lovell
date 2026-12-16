import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import math
from fractions import Fraction

from approx import approximate


def brute(x, limit):
    x = Fraction(x)
    candidates = (
        Fraction(numerator, denominator)
        for denominator in range(1, limit + 1)
        for numerator in (math.floor(x * denominator), math.ceil(x * denominator))
    )
    return min(candidates, key=lambda f: (abs(f - x), f.denominator))


class HiddenApproxTest(unittest.TestCase):
    def test_semiconvergent(self):
        self.assertEqual(approximate(math.pi, 100), Fraction(311, 99))

    def test_against_brute_force(self):
        for x in (math.e, math.sqrt(2), 0.1, Fraction(1000, 1001), -2.718, 0.3141):
            for limit in (1, 2, 5, 13, 60, 97, 200):
                with self.subTest(x=x, limit=limit):
                    self.assertEqual(approximate(x, limit), brute(x, limit))

    def test_tie_goes_to_the_smaller_denominator(self):
        self.assertEqual(approximate(Fraction(1, 4), 3), Fraction(1, 3))
        self.assertEqual(approximate(Fraction(3, 4), 2), Fraction(1, 1))
