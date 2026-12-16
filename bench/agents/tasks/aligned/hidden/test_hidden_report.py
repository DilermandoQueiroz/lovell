import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from report import report


class HiddenReportTest(unittest.TestCase):
    def test_numbers_are_right_aligned(self):
        records = [{"name": "ann", "runs": 3, "score": 0.5}, {"name": "bo", "runs": 120, "score": 12.25}]
        self.assertEqual(
            report(records, ["name", "runs", "score"]),
            "name  runs  score\n----  ----  -----\nann      3   0.50\nbo     120  12.25",
        )

    def test_header_wider_than_numbers(self):
        self.assertEqual(report([{"count": 7}], ["count"]), "count\n-----\n    7")

    def test_mixed_and_boolean_columns_stay_left(self):
        records = [{"id": 1, "ok": True}, {"id": "x2", "ok": False}]
        self.assertEqual(report(records, ["id", "ok"]), "id  ok\n--  -----\n1   True\nx2  False")

    def test_text_columns_are_unchanged(self):
        self.assertEqual(report([{"name": "ann"}], ["name"]), "name\n----\nann")
