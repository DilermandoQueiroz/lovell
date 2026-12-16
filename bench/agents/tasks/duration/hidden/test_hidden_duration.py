import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from duration import parse_duration


class HiddenDurationTest(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(parse_duration("90s"), 90)

    def test_all_units(self):
        self.assertEqual(parse_duration("1h1m1s"), 3661)

    def test_hours_and_minutes_still_work(self):
        self.assertEqual(parse_duration("2h"), 7200)

    def test_rejects_garbage(self):
        for text in ("abc", "", "5x", "1h junk"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_duration(text)
