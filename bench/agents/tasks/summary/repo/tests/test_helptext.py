import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from helptext import first_paragraph, indent, short_help


class HelpTextTest(unittest.TestCase):
    def test_first_sentence(self):
        self.assertEqual(short_help("Show the status. Also more."), "Show the status.")

    def test_truncation(self):
        text = "Synchronize every remote repository with the local mirror now"
        self.assertEqual(short_help(text), "Synchronize every remote repository with...")

    def test_short_text_is_kept(self):
        self.assertEqual(short_help("Run it"), "Run it")

    def test_helpers(self):
        self.assertEqual(first_paragraph("a\n\nb"), "a")
        self.assertEqual(indent("a\n\nb"), "  a\n\n  b")
