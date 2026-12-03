import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path

from shadow import describe, explore, kk_minimum, witness


class ShadowTests(unittest.TestCase):
    def test_binomial_expansion(self):
        for n, k, m, expected in [(5, 3, 0, 0), (5, 3, 4, 6), (5, 3, 5, 8),
                                   (6, 3, 20, 15), (6, 1, 6, 1)]:
            self.assertEqual(kk_minimum(n, k, m), expected)

    def test_all_ties_and_literal_shadows(self):
        layer = explore(5, 2, 4)
        self.assertEqual(len(layer.optimal), 75)
        for mask, size in layer.shadow_sizes.items():
            family = set(layer.family(mask))
            self.assertEqual(size, len({a for edge in family for a in edge}))
            literal = min(len(family - set(layer.family(g))) for g in layer.optimal)
            self.assertEqual(layer.distance[mask], literal)
        degrees = {tuple(sorted(Counter(v for edge in layer.family(g) for v in edge).values()))
                   for g in layer.optimal}
        self.assertGreater(len(degrees), 1)

    def test_replay_certificate(self):
        layer = explore(6, 2, 9)
        path = witness(layer, 4060)
        self.assertEqual([p["distance"] for p in path], [3, 2, 1, 0])
        for a, b in zip(path, path[1:]):
            self.assertEqual(len(set(a["family"]) ^ set(b["family"])), 2)
        self.assertEqual(path[-1]["shadow_size"], 5)

    def test_empty_boundary(self):
        self.assertEqual(describe(explore(5, 3, 4), 1)["witness"], None)
        self.assertEqual(describe(explore(4, 4, 0), 0)["witness"][0]["family"], [])
        self.assertEqual(describe(explore(3, 1, 3), 0)["minimum_shadow"], 1)

    def test_cli_sweep_and_errors(self):
        script = str(Path(__file__).with_name("shadow.py"))
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "run"
            run = subprocess.run([sys.executable, "-B", script, "sweep", "--output", str(output)],
                                 capture_output=True, check=True, text=True)
            self.assertEqual(json.loads(run.stdout)["families_checked"], 41011)
            with gzip.open(output / "families.csv.gz", "rt") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 41011)
            self.assertTrue(all(r["bfs_distance"] == r["intersection_distance"] for r in rows))
            summaries = json.loads((output / "witnesses.json").read_text())
            for row in summaries:
                self.assertEqual(row["families"], comb(comb(row["n"], row["k"]), row["m"]))
                for step in row["witness"] or []:
                    faces = {face for s in step["family"] for face in combinations(s, row["k"]-1)}
                    self.assertEqual(len(faces), step["shadow_size"])
            errors = [["sweep", "--output", str(output)], ["layer", "6", "3", "10"],
                      ["layer", "5", "2", "1", "--mask", "3"]]
            for args in errors:
                bad = subprocess.run([sys.executable, "-B", script] + args, capture_output=True)
                self.assertEqual(bad.returncode, 2)
                self.assertNotIn(b"Traceback", bad.stderr)


if __name__ == "__main__":
    unittest.main()
