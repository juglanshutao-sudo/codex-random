import csv
import json
import math
from pathlib import Path
from fractions import Fraction as Q
import subprocess
import sys
import tempfile
import unittest

from gain import EnergyEnvelope
from model import floquet
from timepath import cycle, observe, trajectories

HERE = Path(__file__).resolve().parent


class Regression(unittest.TestCase):
    def test_gain_limits_and_periodic_return(self):
        # For u=w=1, the Verlet single-step angle is π/3; P³ is identity.
        bounded = EnergyEnvelope.from_steps(Q(1), Q(1))
        self.assertEqual(bounded.log_gain(0), 0.)
        self.assertEqual(bounded.log_gain(999999), 0.)
        self.assertGreater(bounded.log_gain(1), 0.)
        with self.assertRaises(ValueError):
            bounded.log_gain(-1)
        growing = EnergyEnvelope.from_steps(Q(4, 5), Q(19, 10))
        self.assertTrue(math.isfinite(growing.log_gain(1000000)))

    def test_extreme_velocity_scales(self):
        for omega, velocity in [(1e90, 1e-300), (1e-90, -1e300)]:
            with self.subTest(omega=omega, velocity=velocity):
                rows = list(trajectories(omega, .8/omega, 1./omega, 1, 0., velocity))
                exact = 2*math.log(abs(velocity)) - math.log(2.)
                for row in rows:
                    if row["cycle"] == 0 or row["scheme"] == "continuous":
                        self.assertAlmostEqual(row["log_energy"], exact, places=10)
                    self.assertTrue(math.isfinite(row["log_energy"]))

    def test_fraction_inside_band_when_float_trace_rounds_to_minus_one(self):
        u, w = Q(8, 5), Q(9, 10) + Q(1, 10**20)
        c, mode, growth, _ = floquet(u, w)
        self.assertEqual(float(c), -1.)
        self.assertEqual(mode, "exponential")
        self.assertGreater(growth, 0.)

    def test_exact_edge_distinguishes_eigenvector_from_general_state(self):
        # (x,p)=(20,-9) spans ker(P+I) for u=8/5,w=9/10.
        self.assertEqual(cycle(Q(20), Q(-9), Q(8,5), Q(9,10)), (-20, 9))
        c, mode, _, _ = floquet(Q(8, 5), Q(9, 10))
        self.assertEqual((c, mode), (-1, "linear"))

    def test_physical_time_and_energy(self):
        paths = list(trajectories(2, .4, .95, 9, .75, -1.25))
        alternate = [r for r in paths if r["scheme"] == "alternate"]
        mean = [r for r in paths if r["scheme"] == "fixed_mean"]
        self.assertEqual([r["time"] for r in alternate], [r["time"] for r in mean])
        initial_energy = ((2*.75)**2+1.25**2)/2
        for r in paths:
            if r["scheme"] == "continuous" or r["cycle"] == 0:
                self.assertAlmostEqual(math.exp(r["log_energy"]), initial_energy)
        zero = list(trajectories(1., .7, 1.5, 2, 0., 0.))
        self.assertTrue(all(r["log_energy"] == -math.inf for r in zero))

    def test_long_exponential_record_is_finite(self):
        result = observe(.8, 1.9, [2048, 4096])
        self.assertAlmostEqual((result[4096][0]-result[2048][0])/2048, .7062047246068743)

    def test_cli_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"trace.csv"
            proc = subprocess.run([sys.executable, str(HERE/"step_pair.py"), "--omega", "2",
                                   "--h1", "2/5", "--h2", ".95", "--cycles", "3", "--csv", str(path)],
                                  capture_output=True, text=True, check=True)
            answer = json.loads(proc.stdout)
            self.assertAlmostEqual(answer["log_max_energy_ratio_at_end"],
                                   EnergyEnvelope.from_steps(Q(4, 5), Q(19, 10)).log_gain(3))
            self.assertEqual(answer["half_trace_exact"], "-12599/10000")
            self.assertAlmostEqual(answer["log_growth_per_time"], .7062047246068743/1.35)
            with path.open(newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 20)

    def test_cli_bad_input(self):
        for h in ("0", "2", "nan", "5/0", "1e9999999"):
            proc = subprocess.run([sys.executable, str(HERE/"step_pair.py"),
                                   "--h1", h, "--h2", ".7"], capture_output=True)
            self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
