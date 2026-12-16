import json
import statistics
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import original_antithetic as original

ROOT = Path(__file__).parent.parent


def close(got, want):
    return abs(got - want) <= max(1e-4, 1e-3 * abs(want))


class HiddenReportTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))

    def test_every_seed_was_run(self):
        self.assertEqual(sorted(self.report["seeds"]), list(range(10)))

    def test_means_and_reduction(self):
        plain = statistics.mean(original.run(seed, "plain")["error"] for seed in range(10))
        anti = statistics.mean(original.run(seed, "antithetic")["error"] for seed in range(10))
        self.assertTrue(close(self.report["plain"], plain))
        self.assertTrue(close(self.report["antithetic"], anti))
        self.assertTrue(close(self.report["reduction_pct"], 100 * (plain - anti) / plain))
        self.assertIs(self.report["lower"], anti < plain)
