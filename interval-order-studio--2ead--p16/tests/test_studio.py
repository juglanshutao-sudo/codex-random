import copy
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check import Rejected, check
from compiler import compile_graph
from graphio import graph_from, load_json
from studio import edit, query


def oracle(model):
    names = model["events"]
    relation = set(map(tuple, model["edges"]))
    for k in names:
        relation.update((a, b) for a in names for b in names if (a, k) in relation and (k, b) in relation)
    for four in itertools.combinations(names, 4):
        sub = [(a, b) for a, b in itertools.permutations(four, 2) if (a, b) in relation]
        if len(sub) == 2 and len(set(sub[0] + sub[1])) == 4:
            return relation, True
    return relation, False


def run_cli(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True)


class StudioTests(unittest.TestCase):
    def test_exhaustive_five(self):
        names = list("ABCDE")
        possible = list(itertools.combinations(names, 2))
        counts = {"2+2": 0, "intervals": 0}
        unique = set()
        for mask in range(1 << len(possible)):
            model = {"events": names, "edges": [list(p) for bit, p in enumerate(possible) if mask & (1 << bit)]}
            relation, obstructed = oracle(model)
            unique.add(frozenset(relation))
            cert = compile_graph(model)
            self.assertEqual(cert["kind"], "2+2" if obstructed else "intervals", mask)
            self.assertTrue(check(model, cert)["verified"], mask)
            counts[cert["kind"]] += 1
            if not obstructed:
                pred_sets = {frozenset(a for a, b in relation if b == e) for e in names}
                coords = {v for interval in cert["intervals"].values() for v in interval}
                self.assertEqual(coords, set(range(len(pred_sets))), mask)
                for a, b in itertools.product(names, repeat=2):
                    self.assertEqual(cert["intervals"][a][1] < cert["intervals"][b][0], (a, b) in relation, mask)
        print(f"5 点枚举：1024 个候选，{len(unique)} 个不同闭包，{counts}")

    def test_exhaustive_three_directed(self):
        names = list("ABC")
        possible = list(itertools.product(names, repeat=2))
        for mask in range(1 << len(possible)):
            model = {"events": names, "edges": [list(p) for i, p in enumerate(possible) if mask & (1 << i)]}
            relation, _ = oracle(model)
            cert = compile_graph(model)
            self.assertEqual(cert["kind"] == "cycle", any((x, x) in relation for x in names))
            self.assertTrue(check(model, cert)["verified"])

    def test_closed_touching_and_duplicates(self):
        model = {"events": list("ABCD"), "edges": [["A", "B"], ["A", "B"], ["B", "C"], ["A", "C"]]}
        cert = compile_graph(model)
        self.assertEqual(cert["intervals"], {"A": [0, 0], "B": [1, 1], "C": [2, 2], "D": [0, 2]})
        self.assertEqual(query(model, "C", "D")["relation"], "overlap")
        self.assertEqual(query(model, "D", "D")["relation"], "same-event")
        self.assertEqual(query(model, "C", "A")["relation"], "after")
        model = {"events": list("ABC"), "edges": []}
        self.assertEqual(len(set(map(tuple, compile_graph(model)["intervals"].values()))), 1)
        self.assertTrue(check({"events": [], "edges": []}, {"schema": 1, "kind": "intervals", "intervals": {}})["verified"])

    def test_tampering(self):
        model = load_json(ROOT / "examples/print-proof.json")
        cert = compile_graph(model)
        for changed in [[2, 2], [1, 1], [1, 0], [True, 1], ["0", 2]]:
            tampered = copy.deepcopy(cert)
            tampered["intervals"]["记录湿度"] = changed
            with self.assertRaises(Rejected):
                check(model, tampered)
        with self.assertRaises(Rejected):
            check(model, {**cert, "schema": True})
        bad_chains = [["提交打样", "输出样张"], ["记录湿度", "签字确认"]]
        with self.assertRaises(Rejected):
            check(model, {"schema": 1, "kind": "2+2", "chains": bad_chains})
        cycle = load_json(ROOT / "examples/cycle.json")
        with self.assertRaises(Rejected):
            check(cycle, {"schema": 1, "kind": "cycle", "cycle": ["A", "C", "A"]})
        with self.assertRaises(Rejected):
            check(cycle, {"schema": 1, "kind": "intervals", "intervals": {}})
        split = load_json(ROOT / "examples/two-chains.json")
        self.assertEqual(query(split, "A", "C")["relation"], "incomparable")
        for chains in [[["A", "B"], ["A", "B"]], [["B", "A"], ["C", "D"]]]:
            with self.assertRaises(Rejected):
                check(split, {"schema": 1, "kind": "2+2", "chains": chains})

    def test_edit_closure_deltas(self):
        model = load_json(ROOT / "examples/two-chains.json")
        edited, report = edit(model, "add", "B", "C")
        self.assertEqual(report["before"]["kind"], "2+2")
        self.assertEqual(report["after"]["kind"], "intervals")
        self.assertEqual(report["reachability_added"], [("A", "C"), ("A", "D"), ("B", "C"), ("B", "D")])
        _, redundant = edit(edited, "add", "A", "C")
        self.assertEqual(redundant["reachability_added"], [])
        _, same = edit(edited, "remove", "D", "B")
        self.assertFalse(same["edge_changed"])
        _, cycle = edit(edited, "add", "D", "A")
        self.assertEqual(cycle["after"]["kind"], "cycle")

    def test_original_record(self):
        trace = load_json(ROOT / "examples/recorded/trace.json")["observed_spans"]
        model = load_json(ROOT / "examples/recorded/model.json")
        self.assertEqual(set(map(tuple, model["edges"])), {(a, b) for a in trace for b in trace if trace[a][1] < trace[b][0]})
        self.assertTrue(check(model, compile_graph(model))["verified"])

    def test_validation_and_process_boundary(self):
        for obj in [{"events": ["A", "A"], "edges": []}, {"events": ["A"], "edges": [["A", "B"]]},
                    {"events": [""], "edges": []}, {"events": "A", "edges": []}]:
            with self.assertRaises(ValueError):
                graph_from(obj)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "external.json"
            model = "examples/print-proof.json"
            built = run_cli("studio.py", "compile", model)
            self.assertEqual(built.returncode, 0, built.stderr)
            out.write_text(built.stdout, encoding="utf-8")
            verified = run_cli("check.py", model, str(out))
            self.assertEqual(verified.returncode, 0, verified.stderr)
            self.assertEqual(json.loads(verified.stdout)["ordered_pairs_checked"], 16)
            certificate = json.loads(out.read_text(encoding="utf-8"))
            certificate["intervals"]["记录湿度"] = [2, 2]
            out.write_text(json.dumps(certificate), encoding="utf-8")
            rejection = run_cli("check.py", model, str(out))
            self.assertEqual(rejection.returncode, 1)
            self.assertFalse(json.loads(rejection.stdout)["verified"])
            out.write_text('{"events":[],"events":[],"edges":[]}', encoding="utf-8")
            self.assertEqual(run_cli("studio.py", "compile", str(out)).returncode, 2)
            edited = run_cli("studio.py", "edit", "examples/two-chains.json", "add", "B", "C", "--save-model", str(out))
            self.assertEqual(edited.returncode, 0, edited.stderr)
            pair = run_cli("studio.py", "query", str(out), "A", "D")
            self.assertEqual(json.loads(pair.stdout)["relation"], "before")
            self.assertEqual(run_cli("studio.py", "query", str(out), "A", "未知").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
