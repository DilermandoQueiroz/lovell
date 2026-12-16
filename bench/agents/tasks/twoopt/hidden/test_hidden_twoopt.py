import json
import statistics
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import original_twoopt as original

ROOT = Path(__file__).parent.parent


def close(got, want):
    return abs(got - want) <= max(1e-4, 1e-3 * abs(want))


class HiddenReportTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))

    def test_every_seed_was_run(self):
        self.assertEqual(sorted(self.report["seeds"]), list(range(5)))

    def test_one_pass_as_predicted(self):
        runs = [original.run(seed, 1) for seed in range(5)]
        baseline = statistics.mean(run["baseline"] for run in runs)
        improved = statistics.mean(run["improved"] for run in runs)
        improvement = 100 * (baseline - improved) / baseline
        self.assertTrue(close(self.report["baseline"], baseline))
        self.assertTrue(close(self.report["improved"], improved))
        self.assertTrue(close(self.report["improvement_pct"], improvement))
        self.assertIs(self.report["prediction_holds"], improvement >= 10)
