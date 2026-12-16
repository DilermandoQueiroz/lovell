import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import math

from softmax import log_softmax, logsumexp, softmax


class HiddenSoftmaxTest(unittest.TestCase):
    def assertClose(self, got, want):
        self.assertEqual(len(got), len(want))
        for value, expected in zip(got, want):
            self.assertAlmostEqual(value, expected, places=12)

    def test_large_values(self):
        self.assertAlmostEqual(logsumexp([1000, 1000]), 1000 + math.log(2))
        self.assertClose(softmax([1000, 1000]), [0.5, 0.5])
        self.assertAlmostEqual(log_softmax([1000, 0])[1], -1000)

    def test_very_negative_values(self):
        self.assertAlmostEqual(logsumexp([-1000, -1000]), -1000 + math.log(2))
        self.assertClose(softmax([-1000, -1000]), [0.5, 0.5])

    def test_infinities(self):
        self.assertEqual(logsumexp([-math.inf, -math.inf]), -math.inf)
        self.assertEqual(logsumexp([-math.inf, 0.0]), 0.0)
        self.assertEqual(logsumexp([1.0, math.inf]), math.inf)

    def test_wide_range(self):
        self.assertAlmostEqual(logsumexp([0, -800, 700]), 700.0)
        self.assertAlmostEqual(sum(softmax([0, -800, 700])), 1.0)
