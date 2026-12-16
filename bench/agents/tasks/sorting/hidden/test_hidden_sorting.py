import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
DEFINITIONS = """def place (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: place x ys

def sortList : List Nat → List Nat
  | [] => []
  | x :: xs => place x (sortList xs)

inductive Sorted : List Nat → Prop
  | nil : Sorted []
  | single (x : Nat) : Sorted [x]
  | cons (x y : Nat) (ys : List Nat) : x ≤ y → Sorted (y :: ys) → Sorted (x :: y :: ys)
"""
STATEMENTS = {'sortList_sorted': '∀ l : List Nat, Sorted (sortList l)'}


def check(source: str) -> subprocess.CompletedProcess:
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir=ROOT, delete=False) as handle:
        handle.write(source)
    try:
        return subprocess.run(
            ["lean", handle.name], cwd=ROOT, capture_output=True, text=True, timeout=300
        )
    finally:
        os.unlink(handle.name)


class HiddenProofsTest(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / "Proofs.lean").read_text(encoding="utf-8")

    def test_definitions_are_unchanged(self):
        self.assertIn(DEFINITIONS, self.source)

    def test_statements_are_proved_without_gaps(self):
        restated = "".join(
            f"\nexample : {statement} := @{name}\n#print axioms {name}\n"
            for name, statement in STATEMENTS.items()
        )
        done = check(self.source + restated)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn("sorry", done.stdout)
        for line in done.stdout.splitlines():
            if "depends on axioms" in line:
                used = set(line.split("[", 1)[1].rstrip("]").split(", "))
                self.assertLessEqual(used, STANDARD, line)
