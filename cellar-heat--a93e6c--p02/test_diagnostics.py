import cmath
import math
import subprocess
import sys
import unittest
from pathlib import Path

from conduction import Wall, exact, finite_volume, frequency, lag_hours
from diagnostics import modal_bounds, modal_roots, phase_sweep, sensitivities
from study import evaluate

CLI = str(Path(__file__).with_name("case.py"))


class RevisionTests(unittest.TestCase):
    def test_independent_roots_for_fixed_surfaces_and_mixed_boundary(self):
        fixed = Wall(outside_film=0, inside_film=0)
        roots = modal_roots(fixed, 40)
        for n, u in enumerate(roots, 1):
            self.assertAlmostEqual(u, n * math.pi, places=12)
        for films in ((0, .2), (.07, 0), (.22, .03)):
            w = Wall(.21, .54, 1.6e6, *films)
            om = frequency(36)
            phase = -cmath.phase(exact(w, om))
            a, b, c, d = modal_bounds(w, om, modal_roots(w, 256))
            self.assertLessEqual(a, phase)
            self.assertLessEqual(phase, b)
            measured = math.log(w.steady_gain / abs(exact(w, om)))
            self.assertLessEqual(c, measured)
            self.assertLessEqual(measured, d)

    def test_unfolding_multiple_turns(self):
        rows = list(phase_sweep())
        self.assertEqual(len(rows), 164)
        self.assertGreater(rows[-1]["continued_cycles"], 3)
        self.assertLess(rows[-1]["folded_cycles"], 1)
        self.assertTrue(all(abs(b["continued_cycles"] - a["continued_cycles"]) < .5 for a, b in zip(rows, rows[1:])))
        self.assertTrue(all(abs(r["continued_cycles"] - r["folded_cycles"] - r["whole_cycles"]) < 1e-14 for r in rows))

    def test_thresholds_and_nonmonotone_counterexample(self):
        rows = list(evaluate())
        counts = {(r["amplitude_limit_pct"], r["phase_limit_pct_period"]): r for r in sensitivities(rows)}
        self.assertEqual(len(counts), 25)
        self.assertEqual([counts[key]["joint_pass"] for key in [(5, 1), (10, 2), (11, 2.5), (15, 3), (20, 4)]],
                         [6, 6, 7, 9, 10])
        subset = [abs(r["lag_error_h"] / r["period_h"]) for r in rows if r["method"] == "2R1C"
                  and r["thickness_m"] == .36 and r["boundary"] == "air-film"]
        self.assertLess(subset[0], subset[1])
        self.assertGreater(subset[1], subset[2])

    def test_low_frequency_reference_and_film_dominated_grid(self):
        w = Wall()
        for hours in (1e10, 1e100, 1e308):
            self.assertAlmostEqual(lag_hours(exact(w, frequency(hours)), hours), 6.636, places=10)
        w = Wall(.0001, 1000, 1000, 10, 10)
        om = frequency(876600)
        result = finite_volume(w, om, 4096)
        self.assertLess(result.balance_residual, 1e-10)
        self.assertLess(abs(result.indoor_flux / exact(w, om) - 1), 1e-10)

    def test_cli_domain_and_user_resolution(self):
        p = subprocess.run([sys.executable, CLI, "--period", "1e308"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Supported period", p.stderr)
        p = subprocess.run([sys.executable, CLI, "--period", ".5", "--thickness", ".36",
                            "--flux-resolution", ".001"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertIn("peak timing is unresolved", p.stdout)
        p = subprocess.run([sys.executable, CLI, "--flux-resolution", "-1"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
