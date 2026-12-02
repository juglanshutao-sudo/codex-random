import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from baseline import RECTANGLE
from hydrostatics import moments, solve, water_spans
from section_input import polygon, read_case, sweep

ROOT = Path(__file__).resolve().parents[1]
TWO_FEET = [(-3, 0), (-1, 0), (-1, 2), (1, 2), (1, 0), (3, 0), (3, 3), (-3, 3)]


class Physics(unittest.TestCase):
    def test_rectangle_upright_and_wallsided(self):
        for heel in (-20, -15, -1, 0, 1, 15, 20):
            a = math.radians(heel)
            bm = 4 ** 2 / (12 * 0.8)
            predicted = (0.4 + bm - 0.95 + bm * math.tan(a) ** 2 / 2) * math.sin(a)
            state = solve(RECTANGLE, 3.2, (0, .95), heel)
            self.assertAlmostEqual(state.gz, predicted, places=10)
            self.assertAlmostEqual(state.water_z, .8 * math.cos(a), places=10)
            self.assertAlmostEqual(state.area, 3.2, places=10)
        upright = solve(RECTANGLE, 3.2, (0, .95), 0)
        self.assertAlmostEqual(upright.b[1], .4)
        self.assertEqual(upright.spans, [(-2, 2)])

    def test_mirror_and_offcenter_load(self):
        case = read_case(ROOT / "examples/chine.json")
        for a in range(0, 181, 7):
            right = solve(case.points, case.target, (.18, 1.03), a)
            left = solve(case.points, case.target, (-.18, 1.03), -a)
            self.assertAlmostEqual(right.gz, -left.gz, places=10)
            self.assertAlmostEqual(right.water_z, left.water_z, places=10)
            raised = solve(case.points, case.target, (.18, 1.53), a)
            self.assertAlmostEqual(right.gz - raised.gz, .5 * math.sin(math.radians(a)), places=10)

    def test_split_wet_area(self):
        s = solve(TWO_FEET, 4, (0, 2), 0)
        self.assertAlmostEqual(s.water_z, 1, places=10)
        self.assertAlmostEqual(s.b[0], 0, places=10)
        self.assertAlmostEqual(s.b[1], .5, places=10)
        self.assertEqual(s.spans, [(-3, -1), (1, 3)])
        self.assertEqual(water_spans(TWO_FEET, 2), [(-3, 3)])
        shelf = solve(TWO_FEET, 8, (0, 2), 0)
        self.assertEqual(shelf.water_z, 2)
        self.assertEqual(shelf.spans, [(-3, 3)])

    def test_reversal_translation_and_vertex_tangent(self):
        s = solve(TWO_FEET, 5, (0, 1.6), 37.5)
        shifted = [(x + 9200, z - 7900) for x, z in reversed(TWO_FEET)]
        other = solve(shifted, 5, (9200, -7898.4), 37.5)
        self.assertAlmostEqual(s.gz, other.gz, places=10)
        self.assertAlmostEqual(s.area, other.area, places=10)
        self.assertEqual(water_spans([(-1, 0), (0, 1), (1, 0)], 1), [])

    def test_area_extremes_and_cardinal_heel(self):
        for area in (1e-5, 3.1, 7.99999):
            for angle in (-180, -90, 0, 90, 180):
                s = solve(RECTANGLE, area, (0, 1), angle)
                self.assertLess(abs(s.area - area), 1e-9 * area)
                self.assertTrue(s.spans)

    def test_nearly_dry_all_orderings_and_datums(self):
        for dx, dz in [(0, 0), (9990, -8200)]:
            p = [(x + dx, z + dz) for x, z in RECTANGLE]
            for heel in (-180, -90, 0, 90, 180):
                for area in (8.001e-8, 1.6e-7):
                    for k in range(4):
                        shifted = p[k:] + p[:k]
                        for ring in (shifted, list(reversed(shifted))):
                            state = solve(ring, area, (dx, 1 + dz), heel)
                            self.assertLess(abs(state.area / area - 1), 1e-9)
                            self.assertAlmostEqual(state.gz, 0, places=10)

    def test_vertex_on_waterline(self):
        points = [(-2, 0), (2, 0), (1, 1), (2, 2), (-2, 2), (-1, 1)]
        s = solve(points, 3, (0, 1), 0)
        self.assertAlmostEqual(s.water_z, 1)
        self.assertEqual(s.spans, [(-1, 1)])
        self.assertAlmostEqual(s.b[1], 4 / 9)


class Validation(unittest.TestCase):
    def test_geometry(self):
        for bad in ([(-1, -1), (1, 1), (-1, 1), (1, -1)],
                    [(0, 0), (1, 0), (.4, 0), (.4, 1)],
                    [(0, 0), (3, 0), (3, 2), (2, 0), (0, 2)],
                    [(0, 0), (1, 0), (2, 0)], [(0, 0), (float("nan"), 3), (3, 1)]):
            with self.assertRaises(ValueError):
                polygon(bad)
        self.assertEqual(polygon(RECTANGLE + RECTANGLE[:1])[1], 8)
        self.assertEqual(moments(TWO_FEET)[0], 14)

    def test_ranges(self):
        self.assertEqual(sweep([-2, 2, 1.5]), [-2, -.5, 1, 2])
        self.assertEqual(sweep([1, 1, 1]), [1])
        self.assertEqual(len(sweep([-180, 180, .5])), 721)
        for bad in ([3, 2, 1], [-181, 1, 1], [0, 1, 1e-20], [0, 1, 0]):
            with self.assertRaises(ValueError):
                sweep(bad)

    def test_duplicate_load(self):
        source = (ROOT / "examples/rectangle.json").read_text()
        dupe = source.replace('"area_m2":', '"area_m2": 4.0, "area_m2":')
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "case.json"
            path.write_text(dupe)
            with self.assertRaisesRegex(ValueError, "duplicate JSON field: area_m2"):
                read_case(path)

    def test_impossible_inputs(self):
        path = ROOT / "examples/rectangle.json"
        for overrides in ({"area": 0}, {"area": 8}, {"area": 1e-10}, {"focus": 181},
                          {"gravity": (False, 1)}, {"gravity": (0, math.inf)}):
            with self.assertRaises(ValueError):
                read_case(path, **overrides)


class EndToEnd(unittest.TestCase):
    def test_export_reopen_and_conflict(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "result"
            command = [sys.executable, "-B", str(ROOT / "heel_table.py"),
                       str(ROOT / "examples/rectangle.json"), "--out", str(target),
                       "--sweep", "-10", "10", "10", "--focus", "5", "--gravity", ".1", "1"]
            subprocess.run(command, check=True, capture_output=True)
            with (target / "curve.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 3)
            self.assertAlmostEqual(float(rows[1]["signed_GZ_m"]), -.1)
            with (target / "waterlines.csv").open() as f:
                lines = list(csv.DictReader(f))
            self.assertEqual(float(lines[1]["right_x_m"]), 2)
            section = json.loads((target / "section.json").read_text())
            self.assertEqual(section["heel_deg"], 5)
            self.assertEqual((target / "plate.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            events = json.loads((target / "equilibria.json").read_text())["events"]
            self.assertEqual([e["classification"] for e in events], ["stable"])
            saved = read_case(target / "case.json")
            self.assertEqual(saved.angles, [-10, 0, 10])
            self.assertEqual(saved.gravity, (.1, 1))
            subprocess.run(command, check=True, capture_output=True)
            different = subprocess.run(command + ["--area", "2.5"], capture_output=True)
            self.assertEqual(different.returncode, 2)
            self.assertIn(b"choose a new directory", different.stderr)
            self.assertEqual(read_case(target / "case.json").target, 3.2)
            invalid = subprocess.run(command + ["--area", "99"], capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn(b"area_m2", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
