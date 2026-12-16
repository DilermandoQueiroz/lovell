import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from rooms import minutes, parse_booking


class RoomsTest(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual(minutes("09:30"), 570)

    def test_parse_booking(self):
        self.assertEqual(parse_booking("09:00-10:30 ann 2"), (540, 630, "ann", 2))
