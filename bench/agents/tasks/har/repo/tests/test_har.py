import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from har import Request, entry


class HarTest(unittest.TestCase):
    def test_get(self):
        request = entry(Request("GET", "https://example.com/?q=1"))["request"]
        self.assertEqual(request["queryString"], [{"name": "q", "value": "1"}])
        self.assertNotIn("postData", request)

    def test_form_post(self):
        headers = {"content-type": "application/x-www-form-urlencoded"}
        request = entry(Request("POST", "https://example.com/", headers, b"a=1&b=2"))["request"]
        self.assertEqual(request["postData"]["params"][1], {"name": "b", "value": "2"})
