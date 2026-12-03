import copy
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from lab import play
from replay import check
from ring import MAX_STATES, analyze, choices, trace
from v0_probe import probe


HERE = Path(__file__).resolve().parent


class GraphTests(unittest.TestCase):
    def test_every_transition_including_legal_closure(self):
        for n, k in [(4, 2), (4, 3), (4, 4)]:
            edges = 0
            escapes = 0
            for state in itertools.product(range(k), repeat=n):
                reference = {}
                for i in range(n):
                    predecessor = state[(i+n-1) % n]
                    if (i == 0) == (predecessor == state[i]):
                        next_state = list(state)
                        next_state[i] = (state[0] + 1) % k if i == 0 else predecessor
                        reference[i] = next_state
                self.assertEqual(set(dict(choices(state, k))), set(reference))
                for node, expected in reference.items():
                    doc = trace(state, k, [node])
                    self.assertEqual(check(doc), 1)
                    self.assertEqual(doc["frames"][1]["state"], expected)
                    escapes += doc["frames"][0]["legal"] and not doc["frames"][1]["legal"]
                    edges += 1
            result = analyze(n, k)
            self.assertEqual((edges, escapes), (result["transitions"], 0))
            self.assertEqual(result["closure_violations"], escapes)

    def test_independent_elimination_layers(self):
        for n in range(2, 6):
            for k in range(2, 6):
                with self.subTest(n=n, k=k):
                    ref = probe(n, k)
                    actual = analyze(n, k)
                    self.assertEqual((actual["states"], actual["transitions"], actual["legal_states"]),
                                     (ref["states"], ref["edges"], ref["legal"]))
                    self.assertEqual(actual["worst_steps"], ref["worst"])
                    layers = ref["unsafe_path_starts_by_min_length"]
                    self.assertEqual(actual["unbounded_starts"], layers[-1])
                    counts = {0: ref["legal"]}
                    counts.update({d: a-b for d, (a, b) in enumerate(zip(layers, layers[1:]), 1) if a > b})
                    self.assertEqual(actual["finite_rank_counts"], counts)
                    check(actual["witness"])

    def test_known_bound_and_counterexample(self):
        a = analyze(4, 4)
        self.assertEqual((a["states"], a["worst_steps"], len(a["witness"]["moves"])), (256, 13, 13))
        self.assertEqual(analyze(4, 3)["worst_steps"], 13)
        cycle = analyze(4, 2)["witness"]
        twice = trace(cycle["frames"][0]["state"], 2, cycle["moves"] * 2, "illegal-cycle")
        self.assertEqual(check(twice), 16)
        exit_path = trace(cycle["frames"][0]["state"], 2, [2])
        self.assertTrue(exit_path["frames"][-1]["legal"])
        self.assertTrue(trace([0, 0, 2, 2], 4, [])["frames"][0]["legal"])

    def test_zero_recovery_and_budget(self):
        r = analyze(2, 2)
        self.assertEqual((r["worst_steps"], check(r["witness"])), (0, 0))
        with self.assertRaisesRegex(ValueError, str(MAX_STATES)):
            analyze(8, 4)
        with self.assertRaisesRegex(ValueError, "模数"):
            trace([0, 0], 1, [])


class ReplayTests(unittest.TestCase):
    def test_bundled_witnesses_and_tampering(self):
        for file in (HERE / "samples").glob("*.json"):
            doc = json.loads(file.read_text())
            check(doc)
            self.assertEqual(doc, analyze(doc["n"], doc["k"])["witness"])
        cycle = analyze(4, 2)["witness"]
        mutations = [
            ("guard", lambda c: c["frames"][1]["enabled"].clear()),
            ("counter", lambda c: c["frames"][0].update(tokens=True)),
            ("other node", lambda c: c["frames"][1]["state"].__setitem__(2, 0)),
            ("scheduler", lambda c: c["moves"].__setitem__(0, 1)),
            ("open cycle", lambda c: (c["frames"].pop(), c["moves"].pop())),
            ("false recovery", lambda c: c.update(kind="max-recovery")),
        ]
        for label, mutate in mutations:
            with self.subTest(case=label):
                doc = copy.deepcopy(cycle)
                mutate(doc)
                with self.assertRaises(ValueError):
                    check(doc)

    def test_live_back_and_retry_disabled(self):
        with patch("builtins.input", side_effect=["1", "0", "b", "2", "q"]), redirect_stdout(io.StringIO()) as out:
            doc = play([0, 0, 1, 0], 2, [], True)
        self.assertIn("请输入已标", out.getvalue())
        self.assertEqual(doc, trace([0, 0, 1, 0], 2, [2]))

    def test_end_to_end_and_failure(self):
        def run(script, *args):
            return subprocess.run([sys.executable, str(HERE / script), *args], text=True, capture_output=True)
        with tempfile.TemporaryDirectory() as d:
            file = str(Path(d) / "witness.json")
            self.assertEqual(run("lab.py", "analyze", "--n", "4", "--k", "2", "--save", file).returncode, 0)
            self.assertIn("8 步", run("replay.py", file).stdout)
            self.assertEqual(run("lab.py", "play", "--state", "0,0,1,0", "--k", "2", "--moves", "2",
                                 "--save", file).returncode, 0)
            self.assertIn("1 步", run("replay.py", file).stdout)
            self.assertEqual(run("lab.py", "play", "--state", "0,0,1,0", "--k", "2",
                                 "--moves", "1").returncode, 2)
            self.assertEqual(run("lab.py", "play", "--state", "0,9", "--k", "2").returncode, 2)
            Path(file).write_text("{}", encoding="utf-8")
            self.assertEqual(run("replay.py", file).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
