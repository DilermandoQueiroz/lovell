import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from jobs import CycleError, plan


class HiddenJobsTest(unittest.TestCase):
    def test_priorities_without_dependencies(self):
        self.assertEqual(plan({"b": 1, "a": 1, "c": 0}, []), ["c", "a", "b"])

    def test_dependencies_win_over_priorities(self):
        self.assertEqual(
            plan({"build": 5, "test": 0, "lint": 1}, [("build", "test")]),
            ["lint", "build", "test"],
        )

    def test_choice_is_made_at_each_step(self):
        priorities = {"a": 3, "b": 1, "c": 2, "d": 0}
        self.assertEqual(plan(priorities, [("a", "d"), ("b", "c")]), ["b", "c", "a", "d"])

    def test_cycle_reports_every_blocked_job(self):
        with self.assertRaises(CycleError) as caught:
            plan({"a": 0, "b": 0, "c": 0, "d": 0}, [("a", "b"), ("b", "c"), ("c", "b"), ("c", "d")])
        self.assertEqual(caught.exception.blocked, ["b", "c", "d"])

    def test_unknown_job(self):
        with self.assertRaises(ValueError):
            plan({"a": 0}, [("a", "z")])

    def test_repeated_dependency(self):
        self.assertEqual(plan({"a": 1, "b": 0}, [("a", "b"), ("a", "b")]), ["a", "b"])
