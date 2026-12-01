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
    def fit(self, rows, duration=1.2, taus=("0.3", "2"), header=("hold_s", "stress_pa")):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hold.csv"
            with path.open("w", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(header)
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

    def test_rejects_ambiguous_or_incomplete_csv(self):
        rows = [(0, 9000, 0), (1, 7000, 0), (2, 4000, 0), (3, 3000, 0)]
        for header, data, diagnostic in [
            (("hold_s", "stress_pa", "stress_pa"), rows, "duplicate"),
            (("hold_s", "stress_pa", "stress_mpa"), rows, "stress column"),
            (("hold_s", "stress_pa", ""), rows, "empty column"),
            (("hold_s", "stress_pa"), rows, "CSV row 2"),
            (("hold_s", "stress_pa", "operator"), rows[:3] + [(3, 3000)], "CSV row 5"),
        ]:
            with self.subTest(header=header):
                result = self.fit(data, header=header)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_named_metadata_and_column_order(self):
        rows = [(9000, "test-A", 0), (7000, "test-A", 1), (4000, "test-A", 2)]
        p = self.fit(rows, header=("stress_pa", "operator", "hold_s"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["n"], 3)

    def test_nonfinite_instrument_readout_has_line_location(self):
        for fault in [(1, "NaN"), ("inf", 8000), (1, "-inf")]:
            p = self.fit([(0, 9000), fault, (2, 3000)])
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("CSV row 3", p.stderr)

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
