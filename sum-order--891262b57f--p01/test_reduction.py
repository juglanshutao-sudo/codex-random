import csv
import gzip
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from experiment import individual, infer, seeds, study
from reduction import (FAMILIES, ORDERS, POLICIES, base_arrays, compare, distance,
                       exact_units, kbn, pairwise, permutation, round_units,
                       run_policy, select, split)


class ReductionTests(unittest.TestCase):
    def test_reference_against_fraction_midpoints_and_boundaries(self):
        tiny = math.ulp(0.0)
        cases = [[0.0, -0.0], [1., 2.**-53], [1., 2.**-53, tiny],
                 [1., 2.**-53, -tiny], [math.nextafter(1., 2.), 2.**-53],
                 [sys.float_info.max, -sys.float_info.max, tiny],
                 [sys.float_info.min, -tiny], [-1., -2.**-53, -tiny]]
        rng = random.Random(416)
        for _ in range(100):
            cases.append([math.ldexp(rng.randint(-100, 100), rng.randint(-1074, 997))
                          for _ in range(50)])
        for values in cases:
            reference = float(sum(map(Fraction, values), Fraction()))
            self.assertEqual(round_units(exact_units(values)).hex(), reference.hex())

    def test_pairwise_tree_and_compensation(self):
        a = 2.**54
        self.assertEqual(kbn([a, 1., -a]), 1.)
        self.assertEqual(pairwise([a, 1., -a]), 0.)
        self.assertEqual(pairwise([1., 2., 3., 4., 5.]), 15.)

    def test_block_swap_preserves_true_answer_and_moves_selected_slot(self):
        a = 2.**54
        blocks = [[a, 1., -a, 0.], [1.]*4, [-1.]*4, [0.]*4]
        for order, slot in [(blocks, 0), (blocks[::-1], 3)]:
            result, selected = run_policy(order, "ratio", 1, 0)
            self.assertEqual((result, selected), (1., [slot]))
            self.assertEqual(run_policy(order, "plain", 0, 0)[0], 0.)
        self.assertEqual(distance(0., -0.), 0)
        self.assertEqual(distance(-math.ulp(0.), math.ulp(0.)), 2)

    def test_rank_zero_denominator_true_tie_and_huge_ratio(self):
        self.assertEqual(select([0., 2., 0., 3.], [0., 4., 1., 6.], "ratio", 3, 0),
                         [1, 2, 3])
        self.assertEqual(select([1., 2.], [1., 2.], "ratio", 1, 0), [0])
        self.assertEqual(select([2.**-1073, 2.**-1074], [1.e300]*2, "ratio", 1, 0), [1])

    def test_multiset_order_and_budget(self):
        arrays = base_arrays(64, 5)
        self.assertEqual(Counter(arrays[FAMILIES[0]]), Counter(arrays[FAMILIES[1]]))
        for order in ORDERS:
            values = permutation(arrays["concentrated"], order, 31)
            self.assertEqual(Counter(values), Counter(arrays["concentrated"]))
            blocks = split(values, 32, 4)
            for budget in (0, 4, 32):
                shared = compare(blocks, budget, 555)
                for p in POLICIES:
                    actual = run_policy(blocks, p, budget, 555)
                    self.assertEqual(shared[p], actual)
                    if p in ("mass", "ratio", "uniform"):
                        self.assertEqual(len(set(actual[1])), budget)

    def test_same_sign_exact_integer_negative_control(self):
        result = individual([float(i % 17) for i in range(4096)], 32, 4, "shuffled", 2, 1)
        self.assertTrue(all(v["correct"] for v in result["policies"].values()))

    def test_paired_estimate(self):
        differences = {p: {s: [0, 0] for s in (16, 64, 256)} for p in ("mass", "uniform")}
        intervals, decision = infer(differences, 500, 2)
        self.assertEqual(intervals["mass"]["ci95_pp"], [0.0, 0.0])
        self.assertEqual(decision, "refuted")

    def test_cli_rejects_invalid_inputs(self):
        entry = [sys.executable, "-B", str(Path(__file__).with_name("experiment.py")), "input", "-"]
        for payload, options in [("[]", []), ("[1,2,3]", ["--blocks", "2"]),
                                 ("[true]", []), ("[NaN]", ["--blocks", "1", "--budget", "1"]),
                                 ("[1e308,1e308]", ["--blocks", "1", "--budget", "1"]),
                                 ("[1]", ["--blocks", "1", "--budget", "2"])]:
            proc = subprocess.run(entry+options, input=payload, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse(proc.stdout)

    def test_study_row_replay_and_preserve_existing_directory(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "trial"
            study(path, 1, 2)
            with gzip.open(path / "observations.csv.gz", "rt") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 36)
            row = rows[-2]
            family, span, seed, order = row["family"], int(row["span"]), int(row["seed"]), row["order"]
            case = individual(base_arrays(span, seed)[family], 32, 4, order, *seeds(span, seed, order))
            self.assertEqual(row["reference"], case["reference"])
            for p in POLICIES:
                self.assertEqual(case["policies"][p]["value"], row[p+"_hex"])
            original = (path/"summary.json").read_bytes()
            with self.assertRaises(ValueError):
                study(path, 1, 2)
            self.assertEqual((path/"summary.json").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
