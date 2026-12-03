import json
from pathlib import Path
import subprocess
import sys
import unittest


def call(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", "shelf.py", *args], input=stdin,
                          capture_output=True, text=True)


class CommandTests(unittest.TestCase):
    def test_unsorted_manifest(self):
        proc = call("analyze", "-", "--json", stdin='{"labels":[9,2,5],"k":2}')
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual([r["probability"] for r in data["law"]], ["1/3", "2/3"])
        self.assertEqual(data["estimators"]["maximum"]["risk"]["label_endpoint"]["mse"], "16/3")

    def test_layout_end_slots(self):
        data = json.loads(call("layout", "--count", "3", "--draw", "3",
                               "--gap", "2", "--after", "3", "--json").stdout)
        self.assertEqual(data["design"]["last_reserved_slot"], 5)
        self.assertEqual(data["targets"], {"eligible_count": 3, "label_endpoint": 3})

    def test_compact_support_and_layout_context(self):
        args = ("layout", "--count", "4", "--draw", "2", "--gap", "3", "--after", "2")
        compact = json.loads(call(*args, "--json", "--law", "compact").stdout)
        full = json.loads(call(*args, "--json", "--law", "full").stdout)
        self.assertEqual(compact["estimators"], full["estimators"])
        self.assertEqual(compact["law"]["support_runs_inclusive"], [[2, 2], [6, 7]])
        self.assertEqual(compact["law"]["first_probability"], full["law"][0]["probability"])
        self.assertEqual(compact["law"]["last_probability"], full["law"][-1]["probability"])
        self.assertIn("Unused slots=3 | after 2 copies | last reserved slot=7", call(*args).stdout)

    def test_preflight_and_oversize_input(self):
        for args in (("layout", "--count", "50001", "--draw", "1"),
                     ("witness", "1" + "0"*100)):
            proc = call(*args)
            self.assertEqual((proc.returncode, proc.stdout), (2, ""))
            self.assertIn("supported", proc.stderr)

    def test_input_errors(self):
        for raw in ("abc", '{"labels":[],"k":1}', '{"labels":[4,4],"k":1}',
                    '{"labels":[1,2],"k":0}', '{"labels":[true],"k":1}',
                    '{"labels":[1],"k":2}', '{"k":1}', '{"labels":[0],"k":1}'):
            proc = call("analyze", "-", "--json", stdin=raw)
            self.assertEqual((proc.returncode, proc.stdout), (2, ""), raw)
            self.assertIn("input error", proc.stderr, raw)
        for args in (("witness", "3", "3"), ("analyze", "examples/no-such-file.json"),
                     ("layout", "--count", "2", "--draw", "2", "--after", "3")):
            self.assertEqual(call(*args).returncode, 2)

    def test_observation_and_missing_copies(self):
        data = json.loads(call("witness", "15", "3", "14", "--json").stdout)
        a, b, c = data["worlds"]
        self.assertEqual(data["corrected"], "19")
        self.assertEqual((a["sample_probability"], b["sample_probability"], c["sample_probability"]),
                         ("1", "1/4", "1"))
        self.assertEqual(a["eligible_labels"], c["eligible_labels"])
        self.assertNotEqual(a["printed_count"], c["printed_count"])
        fallback = json.loads(call("witness", "1", "--json").stdout)
        self.assertEqual(fallback["worlds"][1]["printed_labels"], [1, 2])

    def test_examples_are_reproducible(self):
        p = call("analyze", "examples/middle.json", "--json")
        self.assertEqual(p.stdout, Path("evidence/middle.json").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
