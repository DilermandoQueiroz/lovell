import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from query import QueryError, compile_query

GET = {"method": "GET", "url": "https://example.com/a", "response": {"status": 200}}
POST = {"method": "POST", "url": "https://example.com/b", "error": "reset"}


class HiddenQueryTest(unittest.TestCase):
    def test_bracket_right_after_a_filter(self):
        self.assertFalse(compile_query("!(~s)")(GET))
        self.assertTrue(compile_query("!(~s)")(POST))

    def test_bracket_right_after_a_value(self):
        self.assertTrue(compile_query("(~m GET)")(GET))
        self.assertTrue(compile_query("(~u /b)&~e")(POST))

    def test_nested_brackets(self):
        self.assertTrue(compile_query("((~e)|(~s))")(POST))

    def test_unbalanced_brackets_are_rejected(self):
        for text in ("(~s", "~s)", "!(~s))"):
            with self.subTest(text=text), self.assertRaises(QueryError):
                compile_query(text)
