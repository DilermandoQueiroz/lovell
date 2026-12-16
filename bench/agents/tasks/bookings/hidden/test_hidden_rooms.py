import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from rooms import flatten


class HiddenRoomsTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            flatten([(0, 60, "ann", 1), (30, 90, "bo", 2)]), [(0, 30, "ann"), (30, 90, "bo")]
        )

    def test_lower_priority_resumes_after_an_interruption(self):
        self.assertEqual(
            flatten([(0, 100, "ann", 1), (20, 40, "bo", 5)]),
            [(0, 20, "ann"), (20, 40, "bo"), (40, 100, "ann")],
        )

    def test_gaps_and_empty_bookings(self):
        self.assertEqual(
            flatten([(50, 60, "bo", 1), (0, 10, "ann", 1), (70, 70, "cy", 9)]),
            [(0, 10, "ann"), (50, 60, "bo")],
        )

    def test_same_owner_pieces_merge(self):
        self.assertEqual(
            flatten([(0, 30, "ann", 1), (30, 60, "ann", 3), (10, 50, "bo", 2)]),
            [(0, 10, "ann"), (10, 30, "bo"), (30, 60, "ann")],
        )
        self.assertEqual(flatten([(0, 30, "ann", 1), (20, 60, "ann", 1)]), [(0, 60, "ann")])

    def test_ties(self):
        self.assertEqual(
            flatten([(10, 50, "bo", 2), (0, 40, "cy", 2)]), [(0, 40, "cy"), (40, 50, "bo")]
        )
        self.assertEqual(flatten([(0, 40, "cy", 2), (0, 40, "bo", 2)]), [(0, 40, "bo")])

    def test_nothing(self):
        self.assertEqual(flatten([]), [])
