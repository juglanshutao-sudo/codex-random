import json
import unittest
from pathlib import Path
from itertools import combinations, product
from ledger import analyze, read_case

EXAMPLE = json.loads((Path(__file__).parent/"examples/nested.json").read_text())


class LedgerTests(unittest.TestCase):
    def test_each_unit_and_every_short_drive(self):
        grid = [0, 1, 2, 3]
        paths = {str(k): list(v) for k, v in enumerate(product(grid, repeat=3))}
        for lo, hi in combinations(grid, 2):
            result = analyze(dict(grid=grid, weights=[[lo, hi, 1]], paths=paths))
            self.assertEqual(result["metrics"]["full_weight_l1"], 0)
            self.assertEqual(result["metrics"]["paired_steps"], 192)
            self.assertEqual(result["metrics"]["paired_max_error"], 0)

    def test_hole_affects_four_specific_cells(self):
        report = analyze(dict(EXAMPLE, drop=[[1,3]]))
        unknown = {(c["lo"],c["hi"]) for c in report["cells"] if c["needs"]}
        self.assertEqual(unknown, {(0,3),(0,4),(1,3),(1,4)})
        self.assertEqual(report["metrics"]["predicted_steps"], 21)
        self.assertIsNone(report["metrics"]["full_weight_l1"])

    def test_signed_noise(self):
        report = analyze(dict(EXAMPLE, perturb=[[1,3,-6]]))
        self.assertEqual(report["metrics"]["full_negative_mass"], -5)
        self.assertEqual(report["metrics"]["full_weight_l1"], 12)

    def test_observed_only(self):
        obs = analyze(EXAMPLE)["observations"]
        _, sat, _, _, paths = read_case(EXAMPLE)
        replay = analyze(dict(grid=EXAMPLE["grid"], saturation=int(sat), observations=obs, paths=paths))
        self.assertTrue(all(s["truth"] is None for s in replay["steps"]))
        self.assertEqual([s["predicted"] for s in replay["steps"]], [s["truth"] for s in analyze(EXAMPLE)["steps"]])

    def test_empty_grid_of_weights(self):
        case = dict(grid=[0, 1], weights=[], paths={"x": [0, 1]})
        self.assertEqual(analyze(case)["metrics"]["paired_max_error"], 0)

    def test_impossible_scan_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze(dict(grid=[0,1], saturation=1, observations=[[1,0,0]], paths={"a":[0]}))


if __name__ == "__main__":
    unittest.main()
