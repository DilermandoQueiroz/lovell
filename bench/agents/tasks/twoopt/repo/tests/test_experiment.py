import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "experiments" / "twoopt" / "run.py"


def load():
    spec = importlib.util.spec_from_file_location("experiment", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExperimentTest(unittest.TestCase):
    def test_a_run_reports_its_metrics(self):
        result = load().run(0)
        self.assertEqual(sorted(result), ['baseline', 'improved'])
        self.assertTrue(all(isinstance(value, float) for value in result.values()))
