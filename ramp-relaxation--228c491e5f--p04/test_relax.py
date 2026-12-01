import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent


class CommandLine(unittest.TestCase):
    def fit(self, rows, duration=1.2, taus=("0.3", "2")):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hold.csv"
            with path.open("w", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["hold_s", "stress_pa"])
                writer.writerows(rows)
            return subprocess.run([
                sys.executable, str(HERE / "relax.py"), "fit", str(path),
                "--strain", ".01", "--duration", str(duration), "--taus", *taus,
            ], capture_output=True, text=True)

    def test_recovers_known_ramp_from_physical_stress(self):
        t = [0, .08, .25, .5, 1, 2, 5, 12]
        def stress(u):
            signal = .35
            for e, tau in [(1.2, .3), (.6, 2)]:
                signal += e * math.exp(-u/tau) * tau/1.2 * (1-math.exp(-1.2/tau))
            return 1e4 * signal
        p = self.fit([(u, stress(u)) for u in t])
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        for a, b in zip(result["ramp"]["moduli_mpa"], [.35, 1.2, .6], strict=True):
            self.assertAlmostEqual(a, b, 12)
        self.assertLess(result["step"]["moduli_mpa"][1], .3)
        self.assertLess(result["ramp"]["rmse_pa"], 1e-8)

    def test_step_limit_and_negative_estimates(self):
        rows = [(u, 1e4*(.35-.1*math.exp(-u/.3)+.6*math.exp(-u/2)))
                for u in [0, .2, .4, 1, 2, 6, 12]]
        p = self.fit(rows, duration=0)
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["step"], data["ramp"])
        self.assertAlmostEqual(data["ramp"]["moduli_mpa"][1], -.1)

    def test_unidentifiable_times_rejected(self):
        p = self.fit([(25, 1)] * 4)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("rank", p.stderr)

    def test_non_finite_and_equal_taus_rejected(self):
        for rows, taus in [([(0, "NaN"), (.25, 9), (1, 8)], (".3", "2")),
                           ([(0, 10), (.25, 9), (1, 8)], ("2", "2"))]:
            p = self.fit(rows, taus=taus)
            self.assertNotEqual(p.returncode, 0)
            self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
