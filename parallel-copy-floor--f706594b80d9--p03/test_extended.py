import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from extended import run_extended
from oracle import Oracle
from packed_oracle import shortest_lengths
from representatives import schedule
from structure import cycle_bound

ROOT = Path(__file__).resolve().parent


class ExtendedTests(unittest.TestCase):
    def test_v1_graph_bound_and_new_oracle_against_parent_paths(self):
        with (ROOT / "evidence/cases.csv").open() as fp:
            small_rows = list(csv.DictReader(fp))
        for n in range(1, 5):
            packed, states = shortest_lengths(n)
            paths = Oracle(n)
            self.assertEqual(len(paths.parents), states)
            for row in (r for r in small_rows if int(r["n"]) == n):
                goal = tuple(map(int, row["goal"].split()))
                changed, pure = cycle_bound(goal)
                counts = [int(row["bfs_moves"]), packed[goal], len(paths.witness(goal)),
                          len(schedule(goal)), changed + len(pure)]
                self.assertEqual(len(set(counts)), 1, (goal, counts))

    def test_real_value_replay_multiple_components(self):
        # One branched swap, one pure swap and an unchanged register.
        goal = (1, 0, 0, 4, 3, 5)
        initial = ["elm", "ash", "fir", "elm", "oak", "maple"]
        state = initial + [object()]
        moves = schedule(goal)
        for dst, src in moves:
            state[dst] = state[src]
        self.assertEqual(state[:6], [initial[src] for src in goal])
        self.assertEqual((5, [[3, 4]]), cycle_bound(goal))
        self.assertEqual(6, len(moves))

    def test_normal_cli_and_optional_six_register_distance(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "copyfloor.py"), "solve",
                                 str(ROOT / "examples/double-fanout.json"), "--distance", "--json"],
                                check=True, capture_output=True, text=True)
        report = json.loads(result.stdout)
        self.assertEqual(6, report["integer_bfs_distance"])
        self.assertEqual(6, report["structural_bound"]["moves"])
        self.assertEqual(0, report["schedules"]["representative"]["scratch_used"])
        self.assertEqual(8, report["schedules"]["greedy"]["moves"])

    def test_full_regeneration(self):
        expected = ROOT / "evidence/v3"
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            rows = run_extended(out)
            self.assertEqual(sum(r["cases"] for r in rows), 50069)
            self.assertEqual(rows[-1]["greedy_gap_counts"], {0: 20256, 1: 26040, 2: 360})
            self.assertEqual((out / "extended-summary.json").read_bytes(),
                             (expected / "extended-summary.json").read_bytes())
            # Compare decompressed CSV; gzip deflaters may differ across systems.
            with gzip.open(out / "extended-cases.csv.gz") as regenerated, \
                 gzip.open(expected / "extended-cases.csv.gz") as saved:
                self.assertEqual(regenerated.read(), saved.read())
