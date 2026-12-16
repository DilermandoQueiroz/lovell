import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from stats import Running


class StatsTest(unittest.TestCase):
    def test_small_values(self):
        running = Running().extend([2, 4, 4, 4, 5, 5, 7, 9])
        self.assertEqual(running.mean(), 5)
        self.assertAlmostEqual(running.variance(), 32 / 7)

    def test_errors(self):
        with self.assertRaises(ValueError):
            Running().mean()
        with self.assertRaises(ValueError):
            Running().extend([1]).variance()

    def test_merge(self):
        merged = Running().extend([1, 2]).merge(Running().extend([3, 4, 5]))
        self.assertEqual(merged.count, 5)
        self.assertAlmostEqual(merged.variance(), 2.5)
