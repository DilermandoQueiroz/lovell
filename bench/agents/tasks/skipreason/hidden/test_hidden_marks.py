import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import warnings

from marks import Mark, SkipReasonWarning, skip_reason


class HiddenMarksTest(unittest.TestCase):
    def test_keyword_reason_never_warns(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.assertEqual(skip_reason([Mark("skip", reason="needs os.fork")]), "needs os.fork")

    def test_positional_warning_explains_the_keyword(self):
        with self.assertWarnsRegex(SkipReasonWarning, "keyword"):
            skip_reason([Mark("skip", "sys.platform == 'win32'")])

    def test_plain_positional_reason_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.assertEqual(skip_reason([Mark("skip", "slow network")]), "slow network")
