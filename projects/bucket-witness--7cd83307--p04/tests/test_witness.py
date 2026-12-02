from itertools import product
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model import (augment, check_online, instance, kick_walk, matching,
                   verify_matching)
from study import graph


ROOT = Path(__file__).resolve().parents[1]


class Certificates(unittest.TestCase):
    def test_all_small_ordered_multigraphs(self):
        endpoints = list(product((0, 1), (2, 3)))
        for length in range(6):
            for pairs in product(endpoints, repeat=length):
                # Independent enumeration: maximum number of distinct slots
                # touched equals the maximum number of keys one can retain.
                expected = max(len(set(slots)) for slots in product(*pairs))
                oracle = matching(pairs)
                self.assertEqual(expected, oracle["maximum_placed"])
                self.assertTrue(verify_matching(pairs, oracle))
                bfs = augment(pairs)
                self.assertTrue(check_online(pairs, bfs))
                self.assertEqual(expected == length, bfs["completed"])
                for budget in (0, 1, 4):
                    walk = kick_walk(pairs, budget, [0] * length, trace=True)
                    self.assertTrue(check_online(pairs, walk))
                    if walk["completed"]:
                        self.assertEqual(expected, length)

    def test_two_disjoint_deficits(self):
        pairs = [(0, 10)] * 4 + [(1, 11)] * 3 + [(2, 12)]
        exact = matching(pairs)
        self.assertEqual([2, 1], [c["deficit"] for c in exact["hall_obstructions"]])
        self.assertTrue(verify_matching(pairs, exact))
        for mutate in (lambda r: r["hall_obstructions"].pop(),
                       lambda r: r["hall_obstructions"][0]["slots"].pop(),
                       lambda r: r["layout"].__setitem__(0, 77)):
            damaged = copy.deepcopy(exact)
            mutate(damaged)
            self.assertFalse(verify_matching(pairs, damaged))

    def test_failed_attempt_restores_revisited_slots(self):
        pairs = [(0, 2)] * 3
        for cap in (0, 1, 2, 3, 10):
            walk = kick_walk(pairs, cap, [0] * 3, trace=True)
            self.assertEqual([0, 2, None], walk["layout"])
            self.assertEqual(cap, walk["failed_attempt"]["tentative_evictions"])

    def test_long_tree_and_sparse_address_space(self):
        pairs = [(i, i + 10000000000) for i in range(2000)]
        pairs += [(i + 1, i + 10000000000) for i in range(1999)]
        self.assertTrue(verify_matching(pairs, matching(pairs)))
        self.assertTrue(augment(pairs)["completed"])

    def test_invalid_inputs(self):
        for bad in ({}, [], {"width": 1, "pairs": [[0, 1]]},
                    {"width": True, "pairs": []}, {"width": 1, "pairs": [[False, 0]]}):
            with self.assertRaises(ValueError):
                instance(bad)


def command(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "witness.py"), *map(str, args)],
                          input=stdin, text=True, capture_output=True)


class CommandLine(unittest.TestCase):
    def test_inspect_separates_prefix_from_full(self):
        run = command("inspect", ROOT / "examples/mixed.json", "--budget", 1, "--seed", 1)
        self.assertEqual(0, run.returncode, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual("budget_exhausted_on_feasible_prefix", data["decision"])
        self.assertFalse(data["full_graph"]["feasible"])
        self.assertEqual(4, data["augment"]["first_failed_key"])

    def test_stdin_empty_and_invalid(self):
        for raw, code in [('{"width":1,"pairs":[]}', 0), ("{", 2),
                          ('{"width":1,"pairs":[[0,2]]}', 2)]:
            run = command("inspect", "-", stdin=raw)
            self.assertEqual(code, run.returncode, run.stderr)

    def test_sweep_replay_and_raw_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = command("sweep", "--out", tmp, "--width", 9, "--keys", "4,12",
                          "--trials", 3, "--budgets", "1,3")
            self.assertEqual(run.returncode, 0, run.stderr)
            with (Path(tmp) / "trials.csv").open() as raw:
                rows = list(csv.DictReader(raw))
            self.assertEqual(12, len(rows))
            for row in rows:
                gen = command("generate", "--width", row["width"], "--keys", row["keys"],
                              "--graph-seed", row["graph_seed"])
                data = json.loads(gen.stdout)
                self.assertEqual(instance(data)[1], graph(int(row["graph_seed"]), 9, int(row["keys"])))
                check = command("inspect", "-", "--budget", row["budget"], "--seed", row["walk_seed"],
                                stdin=gen.stdout)
                diag = json.loads(check.stdout)
                self.assertEqual(int(row["walk_probes"]), diag["walk"]["probes"])
                self.assertEqual(int(row["full_feasible"]), int(diag["full_graph"]["feasible"]))
                self.assertEqual(row["first_failed_key"],
                                 "" if diag["walk"]["completed"] else str(diag["walk"]["first_failed_key"]))


if __name__ == "__main__":
    unittest.main()
