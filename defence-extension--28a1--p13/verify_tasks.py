"""验证分量组合任务及跨分量改边的缓存失效。"""
import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

from defence import Graph, report
from tasks import SEM, run_task

ROOT = Path(__file__).resolve().parent


class TaskChecks(unittest.TestCase):
    def test_exhaustive_task_answers_and_witnesses(self):
        for n in range(4):
            nodes = list("abc"[:n])
            pairs = list(itertools.product(nodes, repeat=2))
            for mask in range(1 << len(pairs)):
                graph = Graph(nodes, [edge for i, edge in enumerate(pairs) if mask & (1 << i)])
                cache = {}
                queries = {q: report(graph, q)["semantics"] for q in nodes}
                full = report(graph, None)["semantics"]
                for sem, name in SEM.items():
                    groups = full[name]["extensions"]
                    count = run_task(graph, "CE-" + sem, None, cache)
                    self.assertEqual(count["extension_count"], len(groups))
                    one = run_task(graph, "SE-" + sem, None, cache)
                    self.assertEqual(one["exists"], bool(groups))
                    if groups:
                        self.assertIn(one["witness"], groups)
                    else:
                        self.assertIsNone(one["witness"])
                    for q in nodes:
                        truth = queries[q][name]["query"]
                        for mode, key, direction in (("DC", "credulous", "positive"),
                                                     ("DS", "skeptical", "negative")):
                            out = run_task(graph, f"{mode}-{sem}", q, cache)
                            for field in ("status", "positive_count", "negative_count", "forall_logical"):
                                self.assertEqual(out[field], truth[field])
                            self.assertEqual(out["answer"], truth[key])
                            if truth[direction]:
                                self.assertIn(out["witness"], truth[direction])
                            else:
                                self.assertIsNone(out["witness"])

    def test_join_then_split_then_restore(self):
        graph = Graph(list("abcde"), [["a","b"],["b","a"],["c","d"],["d","c"]])
        cache = {}
        before = run_task(graph, "CE-ST", None, cache)
        changed = graph.edit(("b", "c"), True)
        edited = run_task(changed, "CE-ST", None, cache)
        restored = run_task(changed.edit(("b","c"), False), "CE-ST", None, cache)
        self.assertEqual([before["components"], edited["components"], restored["components"]], [3,2,3])
        self.assertEqual([edited["recomputed_components"], edited["reused_components"]], [1,1])
        self.assertEqual(restored["reused_components"], 3)
        self.assertEqual(before["extension_count"], restored["extension_count"])
        self.assertEqual(edited["extension_count"], len(report(changed, None)["semantics"]["stable"]["extensions"]))

    def test_cli_large_product_and_empty_factor(self):
        def task(*args):
            p = subprocess.run([sys.executable, "-B", "tasks.py", "samples/pairs40.json", *args, "--json"],
                               cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        q = "00a"
        edit = ("--add", "孤立", "孤立")
        counts = task("CE-ST", *edit)
        self.assertEqual((counts["before"]["extension_count"], counts["after"]["extension_count"]), (2**40, 0))
        self.assertEqual((counts["after"]["reused_components"], counts["after"]["recomputed_components"]), (40, 1))
        pref = task("DS-PR", "--query", q, *edit)
        for stage in ("before", "after"):
            item = pref[stage]
            self.assertEqual((item["positive_count"], item["negative_count"], item["answer"]), (2**39, 2**39, False))
            w = item["witness"]["extension"]
            self.assertNotIn(q, w)
            self.assertEqual(len(w), 41 if stage == "before" else 40)
            self.assertEqual("孤立" in w, stage == "before")
            for i in range(40):
                self.assertEqual(sum(f"{i:02}{end}" in w for end in "ab"), 1)

    def test_task_input_contract(self):
        cases = [("CE-ST", "--query", "x"), ("DC-PR",), ("DS-ST", "--query", "missing")]
        for args in cases:
            p = subprocess.run([sys.executable, "-B", "tasks.py", "samples/mutual.json", *args],
                               cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(p.returncode, 2)
        data = {"arguments": [str(i) for i in range(17)], "attacks": [[str(i),str(i+1)] for i in range(16)]}
        p = subprocess.run([sys.executable, "-B", "tasks.py", "-", "CE-PR"], cwd=ROOT,
                           input=json.dumps(data), text=True, capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("分量", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
