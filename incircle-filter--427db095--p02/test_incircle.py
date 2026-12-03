import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from incircle import points_from
from predicates import baseline, filtered, oracle

HERE = Path(__file__).resolve().parent


class CircleTests(unittest.TestCase):
    def test_one_ulp_witness_and_permutations(self):
        pts = points_from(json.loads((HERE/"evidence/v0.json").read_text()))
        self.assertEqual(baseline(pts).label, "on")
        self.assertEqual(oracle(pts).label, "outside")
        for tri in itertools.permutations(pts[:3]):
            reordered = [*tri, pts[3]]
            ans, stages = filtered(reordered)
            self.assertEqual(ans, oracle(reordered))
            self.assertEqual(ans.label, "outside")
            self.assertIn("incircle", stages)

    def test_degenerate_and_repeated(self):
        for coords in [[(0.,0.),(2.,2.),(4.,4.),(1.,9.)], [(1.,1.)]*4]:
            res, why = filtered(coords)
            self.assertEqual(res, oracle(coords))
            self.assertEqual(res.label, "degenerate")
            self.assertIn("orientation", why)

    def test_range_safeguard(self):
        scales = [math.ulp(0.), 2.0**-101, 2.0**101, sys.float_info.max/4]
        for scale in scales:
            points = [(scale,0.),(0.,scale),(-scale,0.),(0.,0.)]
            result, stages = filtered(points)
            self.assertEqual(result, oracle(points))
            self.assertEqual((result.label, stages), ("inside", ("range",)))

    def test_nearly_collinear_orientation(self):
        # Floating cross products differ by less than the orientation bound.
        pts = [(0.,0.),(1.,1.),(2.,math.nextafter(2., math.inf)),(-2.,1.)]
        result, stages = filtered(pts)
        self.assertEqual(result,oracle(pts))
        self.assertIn("orientation",stages)

    def test_seeded_mixed_exponents_and_on_boundary(self):
        rng = random.Random(299)
        for _ in range(240):
            points = [tuple(math.ldexp(rng.uniform(-1,1), rng.randint(-99,99))
                            for _ in range(2)) for _ in range(4)]
            self.assertEqual(filtered(points)[0], oracle(points))
        pts = [(0.,1.),(1.,0.),(0.,-1.),(0.,1.)]
        self.assertEqual(filtered(pts)[0].label, "on")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(HERE/"incircle.py"), *args],
                              capture_output=True, text=True)

    def test_io_and_measurement(self):
        with tempfile.TemporaryDirectory(prefix="p02-") as tmp:
            path = Path(tmp)/"mismatch.jsonl"
            scan = self.run_cli("scan", "--count", "8", "--reps", "1", "--failures", str(path))
            self.assertEqual(scan.returncode, 0, scan.stderr)
            summary = json.loads(scan.stdout)["groups"]
            self.assertEqual(summary["ordinary"]["exact_cases"], 0)
            self.assertEqual(summary["ring"]["exact_cases"], 8)
            self.assertIn("median_ns_per_case", summary["ordinary"]["timing"]["always_exact"])
            self.assertTrue(path.read_text())
            replay = self.run_cli("replay", str(path), "--line", "1")
            self.assertEqual(replay.returncode, 0, replay.stderr)
            self.assertFalse(json.loads(replay.stdout)["baseline_matches"])
            self.assertTrue(json.loads(replay.stdout)["filtered_matches"])
            path.write_text('{"points":[[1,0],[0,1],[0,0],[1,NaN]]}')
            bad = self.run_cli("replay", str(path))
            self.assertEqual(bad.returncode, 2)
            self.assertIn("point 4", bad.stderr)
            self.assertEqual(self.run_cli("scan","--steps","-1").returncode, 2)

    def test_quantization(self):
        scan = self.run_cli("scan", "--offset", str(2**40), "--count", "9", "--reps", "1")
        summary = json.loads(scan.stdout)["groups"]
        self.assertEqual(summary["local-before-offset"]["rounded_back_to_unperturbed"], 9)
        self.assertEqual(summary["local-before-offset"]["truth_labels"], {"on":9})

    def test_real_sample(self):
        run = self.run_cli("replay", str(HERE/"samples/manhattan-beach.json"))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["oracle"]["label"], "outside")


if __name__ == "__main__":
    unittest.main()
