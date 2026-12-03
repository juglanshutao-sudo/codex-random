"""Regression tests and seeded independent comparisons. Run from the project root."""
import copy
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lts import Graph, Invalid, load_graph, read_json
from solve import compare
from verify import partitions, verify

BASE = Path(__file__).resolve().parent


def graph(states, edges, initial=0):
    return Graph({"states": list(range(states)), "initial": initial,
                  "transitions": list(map(list, edges))}, "fixture")


def final_partition(left, right):
    colors = list(partitions(left, right))[-1]
    return {(x, y) for x in range(len(left.states)) for y in range(len(right.states))
            if colors[x] == colors[len(left.states) + y]}


def exhaustive(left, right):
    """Enumerate candidate relations directly for two-state graphs."""
    domain = list(itertools.product(range(len(left.states)), range(len(right.states))))
    result = set()
    for mask in range(1 << len(domain)):
        relation = {pair for i, pair in enumerate(domain) if mask & (1 << i)}
        if all(all(any(b.label == a.label and (a.target, b.target) in relation
                       for b in right.out[y]) for a in left.out[x])
               and all(any(a.label == b.label and (a.target, b.target) in relation
                           for a in left.out[x]) for b in right.out[y])
               for x, y in relation):
            result.update(relation)
    return result


def random_samples():
    rng = random.Random(934922)
    for case in range(120):
        def generated():
            count = rng.randint(1, 6)
            return {"states": list(range(count)), "initial": rng.randrange(count),
                    "transitions": [[x, action, y] for x in range(count)
                                    for y in range(count) for action in ("a", "b")
                                    if rng.random() < 0.18]}
        left_data = generated()
        right_data = copy.deepcopy(left_data) if case % 3 == 0 else generated()
        if case % 3 == 0:
            rng.shuffle(right_data["transitions"])
            right_data["transitions"] += right_data["transitions"][:2]
        left = Graph(left_data, "L")
        right = Graph(right_data, "R")
        cert = compare(left, right)
        verify(left, right, cert)
        oracle = final_partition(left, right)
        expected = (left.initial, right.initial) in oracle
        yield {"case": case, "left": left_data, "right": right_data,
               "oracle": expected, "solver": cert["equivalent"],
               "proof_size": len(cert.get("nodes", cert.get("relation")))}


class BranchTests(unittest.TestCase):
    def setUp(self):
        self.left = load_graph(BASE / "examples/late.json")
        self.right = load_graph(BASE / "examples/early.json")
        self.cert = compare(self.left, self.right)

    def test_traces_fork_and_mutations(self):
        self.assertFalse(self.cert["equivalent"])
        root = self.cert["nodes"][0]
        self.assertEqual((root["round"], len(root["responses"])), (2, 2))
        for key, value in (("responses", root["responses"][:1]), ("round", 3),
                           ("side", "right"), ("edge", True),
                           ("responses", root["responses"] * 2),
                           ("responses", [{"edge": 0, "node": 2}, {"edge": 1, "node": 1}])):
            cert = copy.deepcopy(self.cert)
            cert["nodes"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(Invalid):
                verify(self.left, self.right, cert)
        cert = copy.deepcopy(self.cert)
        cert["nodes"].append(cert["nodes"][-1])
        with self.assertRaises(Invalid):
            verify(self.left, self.right, cert)

    def test_swap_clone_rename_unreachable(self):
        for left, right in ((self.right, self.left), (self.left, self.right)):
            verify(left, right, compare(left, right))
            self.assertFalse(compare(left, right)["equivalent"])
        data, digest = read_json(BASE / "examples/early.json")
        rename = {s: f"renamed-{i}" for i, s in enumerate(data["states"])}
        edges = [[rename[s], a, rename[t]] for s, a, t in data["transitions"]]
        changed = Graph({"initial": rename[data["initial"]],
                         "states": list(rename.values()) + ["island", "extra"],
                         "transitions": edges * 2 + [["island", "x", "island"],
                           [rename["start"], "a", "extra"], ["extra", "b", rename["done"]]]}, digest)
        for left, right, expected in ((self.right, changed, True), (self.left, changed, False)):
            cert = compare(left, right)
            verify(left, right, cert)
            self.assertEqual(cert["equivalent"], expected)

    def test_shared_dag_cycle_and_reverse_attack(self):
        left = graph(4, [(0,"a",1), (1,"c",2), (2,"d",3), (0,"hold",0)])
        right = graph(4, [(0,"a",1), (0,"a",2), (1,"c",3), (2,"c",3), (0,"hold",0)])
        cert = compare(left, right)
        verify(left, right, cert)
        self.assertEqual([node["round"] for node in cert["nodes"]], [3, 2, 2, 1])
        self.assertEqual([cert["nodes"][i]["responses"][0]["node"] for i in [1, 2]], [3, 3])
        dead, loop = graph(1, []), graph(1, [(0, "tau", 0)])
        cert = compare(dead, loop)
        verify(dead, loop, cert)
        self.assertEqual(cert["nodes"][0]["side"], "right")

    def test_closed_but_incomplete_positive(self):
        left, right = graph(2, []), graph(2, [])
        cert = compare(left, right)
        self.assertEqual(len(cert["relation"]), 4)
        cert["relation"].pop()
        with self.assertRaisesRegex(Invalid, "最大不动点"):
            verify(left, right, cert)
        left = load_graph(BASE / "examples/loop-split.json")
        right = load_graph(BASE / "examples/loop-single.json")
        cert = compare(left, right)
        cert["relation"].remove([1, 1])
        with self.assertRaisesRegex(Invalid, "应答"):
            verify(left, right, cert)

    def test_random_partitions(self):
        for row in random_samples():
            self.assertEqual(row["solver"], row["oracle"], row)

    def test_all_one_label_two_state_graphs(self):
        possible = [(x,"a",y) for x in [0, 1] for y in [0, 1]]
        graphs = [graph(2, [e for i,e in enumerate(possible) if mask & (1 << i)])
                  for mask in range(16)]
        for left, right in itertools.product(graphs, repeat=2):
            oracle = exhaustive(left, right)
            self.assertEqual(final_partition(left, right), oracle)
            cert = compare(left, right)
            verify(left, right, cert)
            self.assertEqual(cert["equivalent"], (0, 0) in oracle)

    def test_labels_and_states(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "value.json"
            def labelled(raw):
                path.write_text('{"states":[true,1],"initial":true,"transitions":[[true,' + raw + ',1]]}')
                return load_graph(path)
            for a,b,expected in [('false','0',False), ('"a"','"A"',False),
                    ('0.1000000000000000000001','0.1',False), ('1','1.000',True),
                    ('"é"','"e\\u0301"',False), ('{"b":[2],"a":1}','{"a":1,"b":[2]}',True),
                    ('"tau"','"τ"',False), ('[]','{}',False)]:
                left, right = labelled(a), labelled(b)
                cert = compare(left, right)
                verify(left, right, cert)
                self.assertEqual(cert["equivalent"], expected, (a,b))

    def test_cli_export_reopen_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert = Path(tmp) / "proof.json"
            bad = Path(tmp) / "bad.json"
            def run(*args):
                return subprocess.run([sys.executable, "-B", "branch_reply.py", *args],
                                      cwd=BASE, capture_output=True, text=True)
            for a,b in (("late","early"), ("loop-split","loop-single")):
                graphs = [f"examples/{a}.json", f"examples/{b}.json"]
                self.assertEqual(run("compare", *graphs, "-o", cert).returncode, 0)
                self.assertEqual(run("check", *graphs, cert).returncode, 0)
                args = ["--choose", "1"] if a == "late" else ["--pair", "1", "1"]
                self.assertEqual(run("walk", *graphs, cert, *args).returncode, 0)
                self.assertEqual(run("check", *reversed(graphs), cert).returncode, 2)
            self.assertEqual(run("walk", "examples/late.json", "examples/early.json",
                                 "examples/fork-proof.json", "--choose", "3").returncode, 2)
            for raw in ('{"states":[],"initial":1,"transitions":[]}',
                        '{"states":[1],"initial":1,"transitions":[[1,"a",2]]}',
                        '{"states":[1],"states":[1],"initial":1,"transitions":[]}',
                        '{"states":[true,true],"initial":true,"transitions":[]}',
                        '{"states":[NaN],"initial":1,"transitions":[]}', 'bad'):
                bad.write_text(raw)
                proc = run("compare", bad, "examples/early.json")
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(run("compare", "examples/late.json", "examples/early.json",
                                 "-o", "examples/late.json").returncode, 2)


if __name__ == "__main__":
    if sys.argv[1:] == ["--samples"]:
        for sample in random_samples():
            print(json.dumps(sample, separators=(",", ":")))
    else:
        unittest.main(verbosity=2)
