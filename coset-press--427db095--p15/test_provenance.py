"""Cross-check explanation edges by reading the original trace, independently of History."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from certificate import replay
from provenance import explain

ROOT = Path(__file__).resolve().parent


class Provenance(unittest.TestCase):
    def test_triangle_inverse_evidence(self):
        a = json.loads((ROOT/"evidence/triangle.json").read_text())
        node = explain(a, 10)
        self.assertEqual(node["depends_on"], [5, 6, 8, 9])
        self.assertEqual([(edge["raw_source"], edge["raw_target"], edge["source_merges"])
                          for edge in node["arrows"]], [(5, 4, [6]), (7, 6, [9])])
        self.assertTrue(all(edge["direction"] == "inverse" for edge in node["arrows"]))
        self.assertEqual([x["step"] for x in explain(a, 10, True)["events"]], list(range(1, 11)))

    def test_every_merge_witness_against_raw_events(self):
        for sample in ("triangle", "square", "regular", "sympy-s4"):
            a = json.loads((ROOT/"evidence"/(sample+".json")).read_text())
            trace = a["trace"]

            def endpoint(raw, chain):
                for i in chain:
                    event = trace[i-1]
                    self.assertEqual((event["op"], event["drop"]), ("merge", raw))
                    raw = event["keep"]
                return raw

            for step, event in enumerate(trace, 1):
                if event["op"] != "merge":
                    continue
                with self.subTest(sample=sample, step=step):
                    nodes = explain(a, step, True)["events"]
                    node = nodes[-1]
                    self.assertEqual(node["step"], step)
                    prior = set()
                    for n in nodes:
                        self.assertLessEqual(set(n["depends_on"]), prior)
                        prior.add(n["step"])
                    state = replay(a, step-1)
                    for edge in node["arrows"]:
                        origin = trace[edge["definition_step"]-1]
                        self.assertEqual(origin["op"], "define")
                        i, x, j = origin["source"], origin["letter"], origin["new"]
                        if edge["direction"] == "inverse":
                            i, x, j = j, x.swapcase(), i
                        self.assertEqual((i, x, j), (edge["raw_source"], edge["letter"], edge["raw_target"]))
                        self.assertEqual(endpoint(i, edge["source_merges"]), edge["source_class"])
                        self.assertEqual(endpoint(j, edge["target_merges"]), edge["target_class"])
                        self.assertEqual((state.labels[i], state.labels[j]), (edge["source_class"], edge["target_class"]))
                    basis, edges = node["basis"], node["arrows"]
                    if basis["kind"] == "column":
                        self.assertEqual({(e["source_class"], e["letter"]) for e in edges},
                                         {(basis["start_class"], basis["letter"])})
                        self.assertEqual({e["target_class"] for e in edges}, {event["keep"], event["drop"]})
                    else:
                        start = basis["start_class"]
                        self.assertEqual("".join(e["letter"] for e in edges), basis["word"])
                        for e in edges:
                            self.assertEqual(start, e["source_class"])
                            start = e["target_class"]
                        self.assertEqual({start, basis["start_class"]}, {event["keep"], event["drop"]})

    def test_cli_first_partial_and_bad_step(self):
        sample = ROOT/"evidence/partial.json"
        def cli(step, *options):
            return subprocess.run([sys.executable, "-B", str(ROOT/"press.py"), "explain", str(sample), str(step),
                                   *options], text=True, capture_output=True)
        first = json.loads(cli(1).stdout)
        self.assertEqual((first["op"], first["depends_on"]), ("define", []))
        self.assertEqual(json.loads(cli(3, "--ancestry").stdout)["step"], 3)
        self.assertEqual(cli(4).returncode, 2)
        self.assertEqual(cli(0).returncode, 2)
