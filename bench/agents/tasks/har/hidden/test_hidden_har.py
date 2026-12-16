import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from har import Request, entry


class HiddenHarTest(unittest.TestCase):
    def test_unavailable_payload_has_no_post_data(self):
        for method in ("POST", "PUT", "PATCH"):
            with self.subTest(method=method):
                request = entry(Request(method, "https://example.com/", content=None))["request"]
                self.assertNotIn("postData", request)
                self.assertEqual(request["method"], method)
                self.assertEqual(request["bodySize"], 0)

    def test_empty_payload_still_has_post_data(self):
        request = entry(Request("POST", "https://example.com/", content=b""))["request"]
        self.assertEqual(request["postData"]["text"], "")

    def test_json_post(self):
        headers = {"content-type": "application/json"}
        request = entry(Request("PUT", "https://example.com/", headers, b"{}"))["request"]
        self.assertEqual(request["postData"], {"mimeType": "application/json", "text": "{}"})
