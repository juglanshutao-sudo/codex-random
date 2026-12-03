"""独立三值标号、直接谓词与真实 CLI 的一致性检验。"""
import itertools
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from defence import Graph, compare, report, solve
from v0 import canon, definitions

ROOT = Path(__file__).resolve().parent


def labelling(nodes, edges):
    """For each total labelling require IN iff all attackers OUT, OUT iff any IN."""
    attackers = {n: [a for a, b in edges if b == n] for n in nodes}
    complete = []
    stable = []
    for values in itertools.product(("in", "out", "undec"), repeat=len(nodes)):
        state = dict(zip(nodes, values))
        for node, sources in attackers.items():
            labels = {state[a] for a in sources}
            required = "out" if "in" in labels else ("undec" if "undec" in labels else "in")
            if state[node] != required:
                break
        else:
            accepted = frozenset(n for n in nodes if state[n] == "in")
            complete.append(accepted)
            if "undec" not in values:
                stable.append(accepted)
    grounded = [s for s in complete if all(s <= t for t in complete)]
    preferred = [s for s in complete if not any(s < t for t in complete)]
    return {"grounded": canon(grounded), "preferred": canon(preferred), "stable": canon(stable)}


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", "defence.py", *args], cwd=ROOT, input=stdin,
                          capture_output=True, text=True, check=False)


class Checks(unittest.TestCase):
    def check_graph(self, nodes, edges):
        graph = Graph(nodes, edges)
        families, _ = solve(graph)
        self.assertEqual(families, labelling(nodes, edges), (nodes, edges))
        self.assertEqual(families, {k: canon(s) for k, s in definitions(nodes, edges).items()})
        rename = {n: "改名" + str(len(nodes) - i) for i, n in enumerate(nodes)}
        renamed = Graph([rename[n] for n in reversed(nodes)],
                        [(rename[a], rename[b]) for a, b in reversed(edges)])
        expected = {k: canon([[rename[n] for n in s] for s in sets]) for k, sets in families.items()}
        self.assertEqual(solve(renamed)[0], expected)

    def test_531_all_directed_graphs_with_loops_through_3_nodes(self):
        count = 0
        for n in range(4):
            nodes = list("abc"[:n])
            pairs = list(itertools.product(nodes, repeat=2))
            for mask in range(1 << len(pairs)):
                self.check_graph(nodes, [e for i, e in enumerate(pairs) if (1 << i) & mask])
                count += 1
        self.assertEqual(count, 531)

    def test_48_seeded_graphs_sizes_4_to_7(self):
        rng = random.Random(213)
        for n in range(4, 8):
            nodes = list("abcdefg"[:n])
            for run in range(12):
                density = (run + 1) / 14
                self.check_graph(nodes, [e for e in itertools.product(nodes, repeat=2)
                                         if rng.random() < density])

    def test_unequal_maxima_and_empty_distinction(self):
        def output(sample, query):
            result = cli("samples/" + sample + ".json", "--query", query, "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)["semantics"]
        unequal = output("unequal", "a")
        self.assertEqual(unequal["preferred"]["extensions"], [["a"], ["b", "c"]])
        cycle = output("cycle", "a")
        self.assertEqual(cycle["preferred"]["extensions"], [[]])
        self.assertEqual(cycle["preferred"]["query"]["negative"][0]["label"], "undec")
        q = cycle["stable"]["query"]
        self.assertEqual((q["status"], q["credulous"], q["skeptical"], q["forall_logical"],
                          q["positive_count"], q["negative_count"]),
                         ("no_extensions", False, None, True, 0, 0))
        for data in json.loads(cli("samples/empty.json", "--json").stdout)["semantics"].values():
            self.assertEqual(data["extensions"], [[]])

    def test_witness_membership_edge_identity_and_exhaustion(self):
        for filename in ("hearing", "aspartix", "mutual", "cycle", "unequal"):
            graph = Graph.load(ROOT / "samples" / (filename + ".json"))
            for n in graph.nodes:
                section = report(graph, n)
                for data in section["semantics"].values():
                    q = data["query"]
                    self.assertEqual(q["positive_count"] + q["negative_count"], data["extension_count"])
                    seen = []
                    for sign in ("positive", "negative"):
                        for w in q[sign]:
                            group = w["extension"]
                            seen.append(group)
                            self.assertEqual(n in group, sign == "positive")
                            obligations = {tuple(r["attack"]): set(map(tuple, r["counterattacks"]))
                                           for r in w["defence_obligations"]}
                            self.assertEqual(set(obligations), {e for e in graph.edges if e[1] == n})
                            for (a, _), counters in obligations.items():
                                self.assertEqual(counters, {(b, a) for b in group if (b, a) in graph.edges})
                                if n in group:
                                    self.assertTrue(counters)
                            attacked = {(a, n) for a in group if (a, n) in graph.edges}
                            self.assertEqual(set(map(tuple, w["attacks_from_extension"])), attacked)
                            self.assertEqual(w["label"], "in" if n in group else "out" if attacked else "undec")
                    self.assertEqual(sorted(seen), data["extensions"])

    def test_edit_reversal_and_intermediate_grounded(self):
        baseline = cli("samples/hearing.json", "--add", "有顶棚", "雨天质疑", "--query", "应开放", "--json")
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        trace = json.loads(baseline.stdout)
        self.assertEqual([s["added"] for s in trace["after"]["grounded_rounds"]], [["有顶棚"], ["应开放"], []])
        self.assertTrue(trace["after"]["grounded_rounds"][-1]["fixed"])
        undo = cli("-", "--remove", "有顶棚", "雨天质疑", "--query", "应开放", "--json",
                   stdin=json.dumps(trace["after"]["graph"]))
        undo_trace = json.loads(undo.stdout)
        self.assertEqual(undo_trace["after"], trace["before"])
        for name, delta in trace["delta"].items():
            self.assertEqual(delta["removed"], undo_trace["delta"][name]["added"])
            self.assertEqual(delta["query_change"]["skeptical"], [False, True])

    def test_punctuation_in_default_certificates(self):
        case = cli("samples/punctuation.json", "--query", "a, b")
        self.assertEqual(case.returncode, 0, case.stderr)
        self.assertIn('{a, b} / {"a, b"}', case.stdout)
        self.assertIn('{"a, b"}  纳入', case.stdout)
        self.assertIn('{a, b}  被外延成员反驳', case.stdout)
        self.assertIn('a → "a, b"；外延反击："a, b" → a', case.stdout)
        special = 'a → "b" / {c}：、' + chr(92) + "d"
        encoded = json.dumps(special, ensure_ascii=False)
        data = {"arguments": ["x", special], "attacks": []}
        result = cli("-", "--query", special, "--add", "x", special, stdin=json.dumps(data))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("添加 x → " + encoded, result.stdout)
        self.assertIn(encoded + "：零个", result.stdout)
        self.assertIn("x → " + encoded + "；外延反击：无", result.stdout)

    def test_invalid_inputs_exit_2(self):
        samples = [{"arguments": ["a"], "attacks": [["a", "x"]]},
                   {"arguments": ["a", "a"], "attacks": []},
                   {"arguments": [str(n) for n in range(17)], "attacks": []},
                   {"arguments": ["a"], "attacks": [["a", "a"], ["a", "a"]]},
                   {"arguments": ["\n"], "attacks": []}, {"args": []}]
        for sample in samples:
            self.assertEqual(cli("-", stdin=json.dumps(sample)).returncode, 2)
        for args in (("--query", "z"), ("--remove", "a", "a"), ("--add", "a", "b")):
            self.assertEqual(cli("samples/mutual.json", *args).returncode, 2)
        self.assertEqual(cli("-", stdin="bad json").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
