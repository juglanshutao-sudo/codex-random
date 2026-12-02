import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from span_micrometer import Gear, inspect, plan


def gear(**overrides):
    drawing = json.loads((ROOT / "examples/pinion.json").read_text())
    drawing.update(overrides)
    return Gear(drawing)


class Geometry(unittest.TestCase):
    def test_manufacturer(self):
        for z, k, expected in [(24, 3, 7.7165), (30, 4, 10.7526), (64, 8, 23.0373)]:
            g = gear(teeth=z, profile_shift=0, nominal_thinning_mm=0, active_radii_mm=None)
            self.assertAlmostEqual(g.width(k), expected, delta=.00005)

    def test_increment(self):
        g = gear()
        self.assertAlmostEqual(g.width(5) - g.width(4), math.pi * math.cos(math.radians(20)))

    def test_contact_excludes(self):
        g = gear()
        p = plan(g)
        self.assertEqual(p["recommended_k"], 4)
        self.assertEqual(g.contact(g.width(8)), "outside-active-flank")
        self.assertEqual(plan(gear(active_radii_mm=[15.50, 15.51]))["recommended_k"], None)

    def test_unknown_flank(self):
        p = plan(gear(active_radii_mm=None))
        self.assertIsNone(p["recommended_k"])
        self.assertEqual(p["theoretical_k"], 4)

    def test_limits(self):
        for bad in [dict(pressure_angle_deg=0), dict(module_mm=-1), dict(teeth=True),
                    dict(type="helical"), dict(active_radii_mm=[8, 20]), dict(nominal_thinning_mm=3)]:
            with self.assertRaises(ValueError):
                gear(**bad)


class Inverse(unittest.TestCase):
    def row(self, g, k=4, shift=0, u=.001, pos="0 deg"):
        return {"position": pos, "k": k, "span_mm": g.width(k) + shift, "bound_mm": u}

    def test_known(self):
        g = gear()
        r = inspect(g, [self.row(g, k) for k in [3, 4, 5]])
        a, b = r["inverse"]["x_interval"]
        self.assertLess(a, .25)
        self.assertGreater(b, .25)
        self.assertLess(b - a, .003)
        self.assertEqual(r["rows"][0]["decision"], "within-limits")

    def test_alias(self):
        g = gear(inverse_thinning_mm=None)
        r = inspect(g, [self.row(g)])
        self.assertIsNone(r["inverse"]["x_interval"])
        self.assertAlmostEqual(r["inverse"]["x_at_zero_thinning"], .112626129)
        self.assertEqual(r["inverse"]["status"], "unidentified-thinning")

    def test_conflicting_positions(self):
        g = gear()
        r = inspect(g, [self.row(g), self.row(g, shift=.060, pos="180 deg")])
        self.assertEqual(r["inverse"]["status"], "inconsistent")
        self.assertEqual(r["rows"][1]["decision"], "outside-limits")
        self.assertAlmostEqual(r["residual_range_mm"], .060)

    def test_limits_overlap(self):
        g = gear()
        r = inspect(g, [self.row(g, shift=.012, u=.002)])
        self.assertEqual(r["rows"][0]["decision"], "straddles-limit")

    def test_impossible_contacts_excluded(self):
        g = gear()
        r = inspect(g, [self.row(g, k=8)])
        self.assertEqual(r["rows"][0]["decision"], "hold-contact")
        self.assertEqual(r["inverse"]["status"], "no-usable-readings")

    def test_cli(self):
        proc = subprocess.run([sys.executable, "-B", "span_micrometer.py", "inspect",
                               "examples/pinion.json", "examples/readings.csv", "--json"],
                              cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(len(r["rows"]), 6)
        self.assertEqual(r["data_source"], "simulated")


if __name__ == "__main__":
    unittest.main()
