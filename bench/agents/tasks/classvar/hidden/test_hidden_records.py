import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from typing import ForwardRef

from records import fields, record


def build(annotations):
    cls = type("Settings", (), {"__annotations__": annotations, "limit": 3})
    return record(cls)


class HiddenRecordTest(unittest.TestCase):
    def test_forward_reference_to_a_class_variable_is_skipped(self):
        cls = build({"limit": ForwardRef("ClassVar[int]"), "name": str})
        self.assertEqual(fields(cls), ("name",))
        self.assertEqual(cls("x").name, "x")

    def test_qualified_forward_reference_is_skipped(self):
        cls = build({"limit": ForwardRef("typing.ClassVar[int]"), "name": str})
        self.assertEqual(fields(cls), ("name",))

    def test_forward_reference_to_a_plain_type_stays_a_field(self):
        cls = build({"limit": ForwardRef("int"), "name": str})
        self.assertEqual(fields(cls), ("limit", "name"))
