import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from query import QueryError, compile_query

GET = {"method": "GET", "url": "https://example.com/a", "response": {"status": 200}}
POST = {"method": "POST", "url": "https://example.com/b", "error": "reset"}


class QueryTest(unittest.TestCase):
    def test_unary(self):
        self.assertTrue(compile_query("~s")(GET))
        self.assertFalse(compile_query("~s")(POST))

    def test_operators(self):
        query = compile_query("~m get & !~e")
        self.assertTrue(query(GET))
        self.assertFalse(query(POST))

    def test_spaced_brackets(self):
        self.assertTrue(compile_query("!( ~e | ~q )")(GET))

    def test_unknown_filter(self):
        with self.assertRaises(QueryError):
            compile_query("~z")
