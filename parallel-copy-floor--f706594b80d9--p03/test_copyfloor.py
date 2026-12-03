import csv
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from moves import greedy, parse, scratch_count, snapshot, verify
from oracle import Oracle
from study import run_study

ROOT = Path(__file__).resolve().parent


class ParallelCopyTests(unittest.TestCase):
    def test_cycle_lower_bounds(self):
        for n in (2, 3, 4):
            goal = tuple(range(1, n)) + (0,)
            moves = greedy(goal)
            self.assertEqual(n + 1, len(moves))
            self.assertEqual(n + 1, len(Oracle(n).witness(goal)))
            self.assertIsNone(Oracle(n, 0).witness(goal))
            verify(goal, moves)

    def test_duplicate_source_on_cycle_witness(self):
        goal = (1, 0, 0)
        for compiler, cost, slots in [(greedy, 4, 1), (snapshot, 5, 2)]:
            emitted = compiler(goal)
            self.assertEqual((len(emitted), scratch_count(3, emitted)), (cost, slots))
            verify(goal, emitted)
        path = Oracle(3, 0).witness(goal)
        self.assertEqual(3, len(path))
        verify(goal, path)

    def test_same_scratch_reused_for_two_disjoint_cycles(self):
        goal = (1, 0, 3, 2)
        path = greedy(goal)
        self.assertEqual((len(path), scratch_count(4, path)), (6, 1))
        self.assertEqual(6, len(Oracle(4).witness(goal)))
        verify(goal, path)

    def test_partial_specs_have_implicit_identity(self):
        for copies in ([], [["b", "b"]], [["a", "b"]], [["c", "b"], ["a", "c"]]):
            names = ["a", "b", "c"]
            _, goal = parse({"registers": names, "copies": copies})
            # Independent assignment to arbitrary nonnumeric entry symbols.
            initial = ["maple", "oak", "ash"]
            expected = initial[:]
            for dst, src in copies:
                expected[names.index(dst)] = initial[names.index(src)]
            for compiler in (snapshot, greedy):
                storage = initial + [None] * 3
                for dst, src in compiler(goal):
                    storage[dst] = storage[src]
                self.assertEqual(expected, storage[:3])
            self.assertEqual(sum(d != s for d, s in enumerate(goal)), len(greedy(goal)))

    def test_exhaustive_with_arbitrary_values_and_duplicate_values(self):
        for n in range(1, 5):
            oracle = Oracle(n)
            for goal in itertools.product(range(n), repeat=n):
                for moves in [snapshot(goal), greedy(goal), oracle.witness(goal)]:
                    for before in (list(range(10, 10+n)), ["oak", "elm", "oak", "fir"][:n]):
                        state = before + [object() for _ in range(n)]
                        for dst, src in moves:
                            state[dst] = state[src]
                        self.assertEqual(state[:n], [before[src] for src in goal])

    def test_outputs_reproduce(self):
        with tempfile.TemporaryDirectory() as out:
            summary = run_study(out)
            self.assertEqual([1, 4, 27, 256], [r["totals"]["cases"] for r in summary])
            for name in ["cases.csv", "summary.json"]:
                self.assertEqual((ROOT/"evidence"/name).read_bytes(), (Path(out)/name).read_bytes())
            rows = list(csv.DictReader(io.StringIO((Path(out)/"cases.csv").read_text())))
            self.assertEqual(102, sum(int(r["gap"]) > 0 for r in rows))

    def test_command_interface(self):
        for name in ("chain", "two-cycles", "cycle-with-fanout", "invalid-duplicate"):
            result = subprocess.run([sys.executable, "-B", str(ROOT/"copyfloor.py"), "solve",
                                     str(ROOT/"examples"/(name+".json")), "--json"],
                                    capture_output=True, text=True)
            if name == "invalid-duplicate":
                self.assertEqual(2, result.returncode)
                self.assertIn("duplicate destination", result.stderr)
            else:
                self.assertEqual(0, result.returncode)
                self.assertTrue(json.loads(result.stdout)["schedules"]["greedy"]["verified"])

    def test_reject_malformed_inputs(self):
        for doc in ({}, {"registers":[], "copies":[]}, {"registers":["a", "a"],"copies":[]},
                    {"registers":["@t0"], "copies":[]}, {"registers":["a"], "copies":[["a","b"]]},
                    {"registers":["a"], "copies":[["a"]]}, {"registers":["a"], "copies":[{}]}):
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                parse(doc)

    def test_large_graph_semantic_validation_without_exponential_search(self):
        from copyfloor import solve
        n = 127
        names = [f"r{i}" for i in range(n)]
        report = solve({"registers": names, "copies": [[name, names[(i+1)%n]] for i,name in enumerate(names)]})
        self.assertFalse(report["exact_search"])
        self.assertEqual(report["schedules"]["greedy"]["moves"], n+1)


if __name__ == "__main__":
    unittest.main()
