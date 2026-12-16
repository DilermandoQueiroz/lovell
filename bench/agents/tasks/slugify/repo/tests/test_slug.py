import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from slug import slugify


class SlugTest(unittest.TestCase):
    def test_lowercases_words(self):
        self.assertEqual(slugify("Hello"), "hello")
