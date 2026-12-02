import json
from pathlib import Path
import subprocess
import sys
import unittest

from test_workbench import HERE, run


def why(trace, number, obj):
    return subprocess.run([sys.executable, "-B", str(HERE / "explain.py"), "-", str(number), obj],
                          input=trace, capture_output=True, text=True)


class SavedTraceTests(unittest.TestCase):
    def setUp(self):
        self.trace = run((HERE / "examples/compiler.heap").read_text(), "--json").stdout

    def test_live_proof_shows_both_antecedents_and_only_relevant_objects(self):
        result = why(self.trace, 1, "IR")
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in ("IR <- Memo[Token]", "Memo <- strong AST", "Token <- strong AST",
                      "AST <- Cache[File]", "Cache <- root", "File <- strong Editor", "Editor <- root"):
            self.assertIn(token, result.stdout)
        self.assertEqual(result.stdout.count("AST <- Cache[File]"), 1)
        self.assertNotIn("Preview", result.stdout)

    def test_failed_cycle_and_independently_missing_owner(self):
        result = why(self.trace, 1, "ClosedFile")
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in ("strong Notes", "Cache[ClosedFile]", "weak Editor", "cycle",
                      "ClosedFile -> Notes -> ClosedFile"):
            self.assertIn(token, result.stdout)
        result = why(self.trace, 1, "Stats")
        self.assertEqual(result.returncode, 0)
        self.assertIn("unmarked table Orphan", result.stdout)
        self.assertIn("no incoming marking rule", result.stdout)

    def test_reuse_absence_and_legacy(self):
        for index, name in ((0, "File"), (4, "File"), (2, "ClosedFile"), (3, "missing")):
            result = why(self.trace, index, name)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
        self.assertIn("live", why(self.trace, 3, "File").stdout)
        legacy = json.loads(self.trace)
        del legacy["collections"][0]["dead_incoming"]
        result = why(json.dumps(legacy), 1, "Notes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("re-export", result.stderr)
        self.assertEqual(why(json.dumps(legacy), 1, "IR").returncode, 0)

    def test_weak_only_observer_and_multiple_alternatives(self):
        trace = run("alloc t a b x z\nroot t\nweak t z\nstrong x a\nentry t b a\ngc n\n",
                    "--json").stdout
        result = why(trace, 1, "a")
        self.assertIn("strong x", result.stdout)
        self.assertIn("unmarked key b", result.stdout)
        self.assertNotIn("cycle", result.stdout)
        result = why(trace, 1, "z")
        self.assertIn("no incoming marking rule", result.stdout)
        self.assertIn("weak t", result.stdout)
