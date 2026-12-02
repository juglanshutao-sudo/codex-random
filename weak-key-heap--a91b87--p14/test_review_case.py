import json
from pathlib import Path
import unittest

from test_workbench import run


class ReviewCaseTests(unittest.TestCase):
    def test_nested_and_unreachable_table_witnesses_across_collections(self):
        scenario = Path(__file__).with_name("examples") / "nested.heap"
        script = scenario.read_text(encoding="utf-8")
        result = run(script, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        first, second = json.loads(result.stdout)["collections"]
        self.assertEqual(first["rounds"], [["K", "T"], ["Q", "U"], ["V"]])
        self.assertEqual(first["one_pass"]["missed"], ["V"])
        self.assertEqual(first["cleared_weak"], [["T", "Y"]])
        blocked = {(r["table"], r["key"]): r["missing"] for r in first["blocked_entries"]}
        self.assertEqual(blocked, {("Dead", "K"): ["table"], ("T", "X"): ["key"]})
        self.assertEqual(second["live"], ["T"])
        for bad in ("cut T K", "root X", "entry T T", "g!c bad", "alloc A A"):
            with self.subTest(bad=bad):
                result = run(script + bad + "\n", "--json")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("line 14:", result.stderr)
