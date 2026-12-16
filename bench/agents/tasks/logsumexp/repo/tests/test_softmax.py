import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import math

from softmax import argmax, log_softmax, logsumexp, softmax


class SoftmaxTest(unittest.TestCase):
    def test_small_values(self):
        self.assertAlmostEqual(logsumexp([0, 0]), math.log(2))
        for got, want in zip(softmax([1, 2, 3]), [0.0900306, 0.2447285, 0.6652409]):
            self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(sum(math.exp(v) for v in log_softmax([1, 2])), 1.0)

    def test_argmax(self):
        self.assertEqual(argmax([1, 3, 2]), 1)

    def test_empty(self):
        with self.assertRaises(ValueError):
            logsumexp([])
