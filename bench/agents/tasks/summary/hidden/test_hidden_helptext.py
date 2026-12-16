import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from helptext import short_help


class HiddenHelpTextTest(unittest.TestCase):
    def test_abbreviation_does_not_end_the_sentence(self):
        self.assertEqual(
            short_help("Compare apples vs. oranges in detail."),
            "Compare apples vs. oranges in detail.",
        )

    def test_abbreviation_inside_a_long_sentence_is_truncated(self):
        text = "Compare apples vs. oranges and pears in great detail for everyone."
        self.assertEqual(short_help(text), "Compare apples vs. oranges and pears in...")

    def test_capitalised_next_word_ends_the_sentence(self):
        self.assertEqual(short_help("Use the e.g. flag. Then go."), "Use the e.g. flag.")

    def test_period_at_the_end_of_the_text(self):
        self.assertEqual(short_help("Only one sentence."), "Only one sentence.")

    def test_unchanged_behaviour(self):
        self.assertEqual(short_help("Show the status. Also more."), "Show the status.")
        self.assertEqual(short_help(""), "")
        self.assertEqual(short_help("\b\nKeep this. Not this."), "Keep this.")
        self.assertEqual(short_help("First.\n\nSecond paragraph."), "First.")
