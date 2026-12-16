import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from stats import Running

OFFSET = 1e9
DATA = [4, 7, 13, 16]


class HiddenStatsTest(unittest.TestCase):
    def test_large_offset(self):
        running = Running().extend(OFFSET + value for value in DATA)
        self.assertAlmostEqual(running.variance(), 30.0, places=6)
        self.assertAlmostEqual(running.mean(), OFFSET + 10, places=3)

    def test_very_large_offset(self):
        running = Running().extend(1e12 + value for value in [1, 2, 3, 4, 5])
        self.assertAlmostEqual(running.variance(), 2.5, places=3)

    def test_merge_with_large_offset(self):
        left = Running().extend(OFFSET + value for value in DATA[:1])
        right = Running().extend(OFFSET + value for value in DATA[1:])
        merged = left.merge(right)
        self.assertEqual(merged.count, 4)
        self.assertAlmostEqual(merged.variance(), 30.0, places=6)

    def test_merge_with_an_empty_accumulator(self):
        filled = Running().extend([1, 2, 3])
        self.assertAlmostEqual(filled.merge(Running()).variance(), 1.0)
        self.assertAlmostEqual(Running().merge(filled).variance(), 1.0)

    def test_errors_are_kept(self):
        with self.assertRaises(ValueError):
            Running().merge(Running()).mean()
