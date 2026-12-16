import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent


class ProofsTest(unittest.TestCase):
    def test_the_file_compiles(self):
        done = subprocess.run(
            ["lean", "Proofs.lean"], cwd=ROOT, capture_output=True, text=True, timeout=300
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
