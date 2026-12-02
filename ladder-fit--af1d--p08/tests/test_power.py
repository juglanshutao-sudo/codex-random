from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json
import tempfile
import unittest

from circuit import Band, Part, power_bounds
from test_cli import ROOT, run
from test_corners import nodal


def power_at(v, r1, r2, rl):
    tap, source_a = nodal(v, r1, r2, rl)
    return 1000 * source_a**2 * r1, 1000 * tap**2 / r2


class Dissipation(unittest.TestCase):
    def test_interior_exceeds_nominal_and_both_endpoints(self):
        fixed = Part("fixed", Q(1000), Q(0), 1)
        trim = Part("trim", Q(1050), Q(10), 1)
        supply, load = Band(*[Q(12)] * 3), Band(None, None, None)
        for idx, pair in enumerate([(trim, fixed), (fixed, trim)]):
            peak = power_bounds(supply, load, *pair)[idx]
            self.assertEqual(peak.mw, 36)
            self.assertEqual((peak.top, peak.bottom), (1000, 1000))
            for observed in trim.band:
                values = [Q(1000), Q(1000)]
                values[idx] = observed
                self.assertLess(power_at(Q(12), *values, None)[idx], Q("35.99"))

    def test_finite_and_open_witnesses_dominate_kcl_samples(self):
        supply = Band(Q(9), Q(10), Q(12))
        for a, b, l in product((240, 510, 1000), (330, 1000, 1800), (Q(680), None)):
            top = Part("A", Q(a), Q(20), 1)
            bottom = Part("B", Q(b), Q(33), 1)
            load = Band(Q(300), Q(500), l)
            peaks = power_bounds(supply, load, top, bottom)
            for i, peak in enumerate(peaks):
                with self.subTest(peak=peak, position=i):
                    self.assertLessEqual(top.band.lo, peak.top)
                    self.assertLessEqual(peak.top, top.band.hi)
                    self.assertLessEqual(bottom.band.lo, peak.bottom)
                    self.assertLessEqual(peak.bottom, bottom.band.hi)
                    self.assertEqual(peak.mw, power_at(supply.hi, peak.top, peak.bottom, peak.load)[i])
            grid = [[band.lo + t * (band.hi - band.lo) / 8 for t in range(9)]
                    for band in (top.band, bottom.band)]
            for point in product(supply, *grid, load):
                for actual, peak in zip(power_at(*point), peaks):
                    self.assertLessEqual(actual, peak.mw)

    def test_fixture_orientation_and_counts(self):
        r = run(ROOT / "examples/fixture.json", ROOT / "examples/fixture.csv")
        self.assertEqual(r.returncode, 0, r.stderr)
        result = json.loads(r.stdout)
        counts = result["counts"]
        self.assertEqual((counts["assembled"], counts["voltage_only"], counts["power_only"]), (7, 4, 2))
        self.assertEqual(counts["assembled"], sum(n for k, n in counts.items() if k != "assembled"))
        p, = result["pairs"]
        self.assertEqual((p["top"], p["bottom"]), ("LAB-620-125", "LAB-620-63"))
        self.assertAlmostEqual(p["power"]["top"]["peak_mw"], 65.7512, places=4)
        self.assertEqual(p["power_rating_check"], "within_ratings")

    def test_rating_gate_exact_limit_and_invalid_inventory(self):
        design = ROOT / "examples/thermal.json"
        stock = ROOT / "examples/thermal.csv"
        rejected = run(design, stock)
        self.assertEqual(rejected.returncode, 1, rejected.stderr)
        data = json.loads(rejected.stdout)
        self.assertEqual(data["counts"]["power_only"], 2)
        p = data["diagnostics"]["least_power_excess_within_voltage_current"]
        self.assertEqual(p["power_rating_check"], "over_rating")
        thermal = p["power"]["top" if p["top"] == "TRIM" else "bottom"]
        self.assertEqual(thermal["headroom_mw"], -0.01)
        self.assertEqual(thermal["peak_mw"], 36)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / "stock.csv"
            for cap, status in [("36", 0), ("", 2), ("0", 2), ("-1", 2), ("NaN", 2)]:
                tmp.write_text(stock.read_text().replace("35.99", cap))
                r = run(design, tmp)
                self.assertEqual(r.returncode, status, r.stderr)
                if not status:
                    self.assertEqual(json.loads(r.stdout)["counts"]["feasible"], 2)
