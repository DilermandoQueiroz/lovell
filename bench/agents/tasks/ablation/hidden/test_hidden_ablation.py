import json
import statistics
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import original_ablation as original

ROOT = Path(__file__).parent.parent


def close(got, want):
    return abs(got - want) <= max(1e-4, 1e-3 * abs(want))


class HiddenReportTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))

    def test_every_seed_was_run(self):
        self.assertEqual(sorted(self.report["seeds"]), list(range(5)))

    def test_mean_drops_and_decision(self):
        drops = {
            feature: statistics.mean(
                original.run(seed)["accuracy"] - original.run(seed, feature)["accuracy"]
                for seed in range(5)
            )
            for feature in ("length", "recency", "votes")
        }
        self.assertEqual(sorted(self.report["drops"]), sorted(drops))
        for feature, drop in drops.items():
            self.assertTrue(close(self.report["drops"][feature], drop), feature)
        self.assertEqual(self.report["keep"], sorted(f for f, drop in drops.items() if drop >= 0.03))
