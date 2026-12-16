import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from typing import ClassVar

from records import fields, record


class RecordTest(unittest.TestCase):
    def test_fields_and_init(self):
        @record
        class Point:
            x: int
            y: int = 0

        self.assertEqual(Point(1), Point(x=1, y=0))
        self.assertEqual(repr(Point(1, 2)), "Point(x=1, y=2)")

    def test_class_variables_are_not_fields(self):
        @record
        class Counter:
            total: ClassVar[int] = 0
            label: "ClassVar[str]" = "c"
            value: int

        self.assertEqual(fields(Counter), ("value",))
