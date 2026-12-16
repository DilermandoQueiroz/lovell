import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import warnings

from marks import Mark, SkipReasonWarning, skip_reason


class MarksTest(unittest.TestCase):
    def test_reason(self):
        self.assertEqual(skip_reason([Mark("skip", "slow")]), "slow")
        self.assertEqual(skip_reason([Mark("skip")]), "unconditional skip")
        self.assertIsNone(skip_reason([Mark("xfail")]))

    def test_positional_condition_warns(self):
        with self.assertWarns(SkipReasonWarning):
            skip_reason([Mark("skip", "sys.platform == 'win32'")])

    def test_keyword_reason(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            skip_reason([Mark("skip", reason="needs os.fork")])
        self.assertEqual(caught, [])
