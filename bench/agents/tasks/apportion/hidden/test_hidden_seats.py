import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from fractions import Fraction

from seats import apportion


class HiddenSeatsTest(unittest.TestCase):
    def test_largest_remainders(self):
        self.assertEqual(apportion([1, 2, 3], 7), [1, 2, 4])
        self.assertEqual(apportion([53, 24, 23], 10), [5, 3, 2])

    def test_shares_sum_to_the_total(self):
        weights = [7, 11, 13, 17, 19, 23]
        for total in range(0, 40):
            with self.subTest(total=total):
                self.assertEqual(sum(apportion(weights, total)), total)

    def test_ties_go_to_the_larger_weight_then_the_earlier_position(self):
        self.assertEqual(apportion([1, 1, 1], 2), [1, 1, 0])
        self.assertEqual(apportion([2, 1, 2, 1], 3), [1, 1, 1, 0])
        self.assertEqual(apportion([1, 3], 2), [0, 2])

    def test_exact_arithmetic(self):
        self.assertEqual(apportion([Fraction(1, 10), Fraction(2, 10), Fraction(7, 10)], 10), [1, 2, 7])
        self.assertEqual(apportion([Fraction(1, 3), Fraction(1, 3), Fraction(1, 3)], 1), [1, 0, 0])

    def test_edges(self):
        self.assertEqual(apportion([0, 0], 0), [0, 0])
        self.assertEqual(apportion([0, 5], 3), [0, 3])
        for weights, total in (([1, -1], 3), ([0, 0], 2)):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                apportion(weights, total)
