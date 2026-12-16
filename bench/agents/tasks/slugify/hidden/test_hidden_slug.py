import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from slug import slugify


class HiddenSlugTest(unittest.TestCase):
    def test_collapses_separators(self):
        self.assertEqual(slugify("Hello,  World!"), "hello-world")

    def test_strips_edges(self):
        self.assertEqual(slugify("  Trailing space "), "trailing-space")

    def test_keeps_digits(self):
        self.assertEqual(slugify("Top 10 Tips"), "top-10-tips")

    def test_empty(self):
        self.assertEqual(slugify("!!!"), "")
