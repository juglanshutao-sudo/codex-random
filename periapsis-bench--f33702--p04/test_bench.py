import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mpmath as mp
from bench import METHODS, cases, study
from oracle import exact, metrics, reference
from solver import cubic_seed, residual, solve


class KeplerTests(unittest.TestCase):
    def test_exact_special_cases_and_domain(self):
        for method in METHODS:
            self.assertEqual(solve(0, .33, method).E, .33)
            self.assertEqual(solve(.9, 0., method).E, 0.)
        for args in ((1., 0.), (-1., 0.), (.1, math.inf), (math.nan, 0.), (.1, 4.)):
            with self.assertRaises(ValueError):
                solve(*args)

    def test_reference_residual_and_precision_sensitivity(self):
        with mp.workdps(150):
            for e, M in ((1-2.**-53, 1e-40), (.99, .1), (.9, -math.pi)):
                ref = reference(e, M)
                other = reference(e, M, 135)
                self.assertLess(abs(ref - other), mp.mpf("1e-70") * abs(other))
                f = ref - exact(e) * mp.sin(ref) - exact(M)
                self.assertLess(abs(f), mp.mpf("1e-70") * abs(exact(M)))

    def test_all_rows_and_odd_symmetry(self):
        for _, _, _, e, M in cases():
            ref = reference(e, M)
            for method in ("mean", "cubic", "bisect"):
                r = solve(e, M, method)
                self.assertNotEqual(r.status, "limit", (e, M, method))
                self.assertEqual(-r.E, solve(e, -M, method).E)
                m = metrics(e, M, r.E, ref)
                self.assertLess(m["angle_error"], 2e-14, (e, M, method))
                self.assertLess(m["position_error"], 2e-14, (e, M, method))

    def test_seed_and_stable_small_angle(self):
        with mp.workdps(90):
            for _, _, _, e, M in list(cases())[:40]:
                seed = exact(cubic_seed(e, M))
                difference = (1-exact(e))*seed + exact(e)*seed**3/6 - exact(M)
                self.assertLess(abs(difference), 5e-14*abs(exact(M)))
            e, E = 1-2.**-53, 1e-8
            hi = exact(E) - exact(e)*mp.sin(exact(E))
            self.assertLess(abs(exact(residual(E, e, 0))-hi), 3e-16*hi)

    def test_sharper_bracket_and_subnormal(self):
        for k, M in ((40, 1e-12), (48, 1e-12), (53, 1e-12), (53, 1e-16)):
            e = 1 - 2.0 ** -k
            self.assertEqual(solve(e, M, "bisect").status, "limit")
            improved = solve(e, M, "tight")
            self.assertNotEqual(improved.status, "limit")
            self.assertLess(abs(improved.E - float(reference(e, M))), 5*math.ulp(improved.E))
        for k in (8, 32, 53):
            e = 1 - 2.0 ** -k
            M = math.ulp(0.0)
            for method in ("mean", "cubic", "bisect", "tight"):
                self.assertEqual(solve(e, M, method).E, float(reference(e,M)))

    def test_oracle_resolves_sub_ulp_root_corrections(self):
        for M in (1e-80, 1e-160, 1e-300, math.ulp(0.)):
            e = 1 - 2.**-53
            E = M / (1 - e)
            m = metrics(e, M, E, reference(e, M))
            with mp.workdps(80):
                error = mp.mpf(m["E_error_decimal"])
                bound = mp.mpf(m["ref_residual_decimal"]) / (1 - e)
                self.assertGreater(error, 0)
                self.assertLessEqual(error, bound * (1 + mp.mpf("1e-16")))
                self.assertGreater(error, bound * (1 - mp.mpf("1e-16")))

    def test_reviewed_wrong_sign_is_auditable(self):
        cmd = [sys.executable, str(Path(__file__).with_name("bench.py")), "sign",
               "0x1.fffffffffffffp-1", "0x1.658b42bc95019p-6", "0.51"]
        row = json.loads(subprocess.check_output(cmd, text=True))
        self.assertGreater(row["binary64_residual"], 0)
        self.assertLess(float(row["reference_residual"]), 0)
        self.assertFalse(row["same_sign"])

    def test_failure_is_visible(self):
        r = solve(.99, .4, "bisect", limit=1)
        self.assertEqual(r.status, "limit")
        self.assertEqual(r.evaluations, 1)
        self.assertGreater(r.E, .4)

    def test_saved_study_and_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            report = study(Path(folder))
            self.assertEqual(report["grid_cases"], 40)
            self.assertTrue(report["H1"] and report["H2"])
            self.assertEqual(len((Path(folder)/"runs.csv").read_text().splitlines()), 273)
            self.assertEqual(len((Path(folder)/"sensitivity.csv").read_text().splitlines()), 121)
        cli = [sys.executable, str(Path(__file__).with_name("bench.py")), "case"]
        result = subprocess.check_output(cli+["--", ".9", "-1e-8"], text=True)
        self.assertEqual(len(json.loads(result)["results"]), 4)
        bad = subprocess.run(cli+["1", "0"], capture_output=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
