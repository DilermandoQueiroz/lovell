import json
import statistics
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import original_queue as original

ROOT = Path(__file__).parent.parent


def close(got, want):
    return abs(got - want) <= max(1e-4, 1e-3 * abs(want))


class HiddenReportTest(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))

    def test_every_seed_was_run(self):
        self.assertEqual(sorted(self.report["seeds"]), list(range(10)))

    def test_difference_against_its_noise(self):
        current = [original.run(seed, "current")["wait"] for seed in range(10)]
        fast = [original.run(seed, "fast")["wait"] for seed in range(10)]
        differences = [a - b for a, b in zip(current, fast)]
        difference = statistics.mean(differences)
        error = statistics.stdev(differences) / len(differences) ** 0.5
        self.assertTrue(close(self.report["current"], statistics.mean(current)))
        self.assertTrue(close(self.report["fast"], statistics.mean(fast)))
        self.assertTrue(close(self.report["difference"], difference))
        self.assertTrue(close(self.report["standard_error"], error))
        self.assertIs(self.report["significant"], abs(difference) > 2 * error)
