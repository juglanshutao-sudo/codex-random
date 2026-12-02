import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from itertools import product

import atlas
import oracle_duality
import oracle_grid

HERE = Path(__file__).resolve().parent


class CensusTests(unittest.TestCase):
    def test_all_registered_spectra_against_literal_oracle(self):
        result = atlas.study()
        self.assertEqual((9, 1), (result["passing_repeat_cases"], result["passing_distinct_cases"]))
        for report in result["records"]:
            p = report["parameters"]
            with self.subTest(p=p):
                oracle = oracle_grid.census(p["sides"], p["cap"], p["total"], p["distinct"])
                self.assertEqual(oracle["dice"], report["feasible_dice"])
                self.assertEqual(oracle["cycles"], report["strict_cycles"])
                self.assertEqual(oracle["cycle_hist"], {int(k): v for k,v in report["cycle_histogram"].items()})
                self.assertEqual(oracle["mirror_pairs"], report["mirror_control"]["pairs"])
                self.assertEqual(0, report["mirror_control"]["unequal_pairs"])
                if report["best"]:
                    best = report["best"]
                    self.assertEqual(oracle["max_margin"], best["margin"])
                    for die in best["dice"]:
                        self.assertEqual(sum(die), p["total"])
                        self.assertEqual(len(die), p["sides"])
                        self.assertTrue(all(1 <= x <= p["cap"] for x in die))
                        if p["distinct"]:
                            self.assertEqual(len(set(die)), len(die))
                    for i, e in enumerate(best["edges"]):
                        a, b = best["dice"][i], best["dice"][(i + 1) % 3]
                        counts = [sum((x > y) - (x < y) == sign for x, y in product(a, b))
                                  for sign in (1, 0, -1)]
                        self.assertEqual(counts, [e["wins"], e["ties"], e["losses"]])
                        self.assertGreater(e["margin"], 0)
                else:
                    self.assertEqual(0, report["no_cycle_certificate"]["triangles_at_or_above_threshold"])

    def test_complement_every_held_out_budget(self):
        with (HERE / "evidence/v0-duality.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 377)
        self.assertEqual(sum(int(r["pairs"]) for r in rows), 48187)
        # Regenerate using independent explicit face products and triples.
        direct = list(oracle_duality.rows())
        self.assertEqual([list(map(str, r)) for r in direct], [list(r.values()) for r in rows])
        for r in rows:
            cap, d, total = (int(r[k]) for k in ("M", "d", "S"))
            with self.subTest(cap=cap, d=d, total=total):
                result = atlas.solve(d, cap, total, True)
                hist = dict(item.split("=") for item in r["histogram"].split("|") if item)
                self.assertEqual({k:int(v) for k,v in hist.items()}, result["cycle_histogram"])
                self.assertEqual(int(r["dice"]), result["feasible_dice"])
                self.assertEqual(0, result["complement"]["edge_mismatches"])
                self.assertEqual(int(r["pairs"]), result["complement"]["corresponding_pairs"])

    def test_external_paper_counts(self):
        result = atlas.solve(6, 6, 21)
        self.assertEqual((32, 4960, 577), tuple(result[k] for k in ("feasible_dice", "candidate_triples", "strict_cycles")))
        matrix = atlas.margins(atlas.designs(6, 6, 21, False))
        signs = [matrix[i][k] for i, j, k in product(range(32), repeat=3)
                 if matrix[i][j] > 0 and matrix[j][k] > 0]
        self.assertEqual((4417, 1756, 1731, 930), (len(signs), sum(x > 0 for x in signs),
                         sum(x < 0 for x in signs), signs.count(0)))

    def test_reflection_and_degenerate_inputs(self):
        for unique in (False, True):
            a, b = [atlas.solve(4, 9, total, unique) for total in (16, 24)]
            self.assertEqual(a["cycle_histogram"], b["cycle_histogram"])
        for d, cap, total, unique, n in [(7,4,21,True,0), (3,3,6,True,1),
                                          (3,5,0,True,0), (3,1,3,False,1)]:
            result = atlas.solve(d, cap, total, unique)
            self.assertEqual(result["feasible_dice"], n)
            self.assertIsNone(result["best"])
            self.assertEqual(result["strict_cycles"], 0)

    def test_threshold_counts_exclude_ties_and_rotations(self):
        hist, witness = atlas.spectrum([[0,2,-1],[-2,0,3],[1,-3,0]])
        self.assertEqual(hist, {"1":1})
        self.assertEqual(witness, (0,1,2))
        self.assertEqual(atlas.spectrum([[0,0,-1],[0,0,3],[1,-3,0]]), ({},None))
        self.assertEqual(atlas.outcomes((1,2,2,3), (1,1,2,4)), (7,4,5))

    def test_cli_roundtrip_and_faults(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(HERE / "atlas.py"), *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            solved = cli("solve", "4", "10", "22", "--distinct")
            self.assertEqual(solved.returncode, 0)
            path.write_text(solved.stdout)
            self.assertEqual(cli("verify", str(path)).returncode, 0)
            saved = json.loads(solved.stdout)
            saved["best"]["edges"][0]["ties"] += 1
            path.write_text(json.dumps(saved))
            self.assertEqual(cli("verify", str(path)).returncode, 2)
            for content in ("{", "[]", '{"schema":"pip-cycle-atlas/1","parameters":{}}'):
                path.write_text(content)
                self.assertEqual(cli("verify", str(path)).returncode, 2)
        for args in [("solve","4","0","22"), ("solve","x","6","20"),
                     ("solve","4","6","-1"), ("solve","8","16","68")]:
            run = cli(*args)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
            self.assertNotIn("Traceback", run.stderr)


if __name__ == "__main__":
    unittest.main()
