import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from report import report


class ReportTest(unittest.TestCase):
    def test_text_columns(self):
        records = [{"name": "ann", "team": "core"}, {"name": "bo", "team": "docs"}]
        self.assertEqual(
            report(records, ["name", "team"]),
            "name  team\n----  ----\nann   core\nbo    docs",
        )

    def test_missing_values(self):
        self.assertEqual(report([{"name": "ann"}], ["name", "team"]), "name  team\n----  ----\nann")
