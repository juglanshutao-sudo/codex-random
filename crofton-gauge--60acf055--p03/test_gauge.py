import contextlib
import csv
import io
import itertools
import json
import math
from pathlib import Path
import tempfile
import unittest

from core import crossings, estimates
from gauge import read_design, sweep
from geometry import Shape, raster, reference


class Crossings(unittest.TestCase):
    def test_exhaustive_three_by_three(self):
        # Independent oracle: every exposed end of a foreground run contributes
        # one transition. No bit shifts and no assumptions about convexity.
        for bits in itertools.product((False, True), repeat=9):
            points = {(i % 3, i // 3) for i, v in enumerate(bits) if v}
            rows = [sum(1 << x for x in range(3) if (x, y) in points) for y in range(3)]
            wanted = tuple(sum((x+sign*dx, y+sign*dy) not in points
                               for x, y in points for sign in (-1, 1))
                           for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)))
            self.assertEqual(crossings(rows), wanted)

    def test_reference_disk_table(self):
        # ImageDev's diameter 11 specimen lists one-sided counts 11,11,15,15.
        rows, _ = raster(Shape("circle", 11, 11), 1, 0, 0, 0)
        self.assertEqual(crossings(rows), (22, 22, 30, 30))
        self.assertAlmostEqual(estimates(crossings(rows), 1)["crofton4"], 33.94, delta=0.005)


class Geometry(unittest.TestCase):
    def test_rotation_translation_axis_exchange(self):
        for kind in ("ellipse", "rectangle"):
            a = Shape(kind, 13, 5)
            b = Shape(kind, 5, 13)
            for angle in (0, 17, 45, 90):
                r, _ = raster(a, .7, angle, .25, .5)
                h, v, up, down = crossings(r)
                turned, _ = raster(a, .7, angle+90, -.5, .25)
                self.assertEqual(crossings(turned), (v, h, down, up))
                self.assertEqual(r, raster(a, .7, angle, 5.25, -2.5)[0])
                self.assertEqual(crossings(r), crossings(raster(b, .7, angle+90, .25, .5)[0]))

    def test_empty_and_closed_boundary(self):
        r, _ = raster(Shape("circle", 0.1, 0.1), 1, 0, .5, .5)
        self.assertEqual(crossings(r), (0, 0, 0, 0))
        r, width = raster(Shape("rectangle", 2, 2), 1, 0, 0, 0)
        self.assertEqual(sum(row.bit_count() for row in r), 9)
        self.assertEqual(r[0], 0)
        self.assertEqual(r[-1], 0)
        self.assertTrue(all(not row & ((1 << (width-1)) | 1) for row in r))

    def test_scale_equivariance(self):
        r, _ = raster(Shape("ellipse", 16, 7), 2, 37, .125, .5)
        rows, _ = raster(Shape("ellipse", 40, 17.5), 5, 37, .125, .5)
        self.assertEqual(rows, r)
        a = estimates(crossings(r), 2)
        b = estimates(crossings(rows), 5)
        for m in a:
            self.assertAlmostEqual(2.5*a[m], b[m])

    def test_ellipse_bracket(self):
        # Exact ellipse lies between its inscribed and circumscribed polygons.
        n = 65_536
        for a, b in ((4, 3), (16, 4), (1, .125)):
            length, bound = reference(Shape("ellipse", 2*a, 2*b))
            step = math.tau / n
            vertices = [(a*math.cos(i*step), b*math.sin(i*step)) for i in range(n)]
            chord = math.fsum(math.dist(p, vertices[i-1]) for i, p in enumerate(vertices))
            # Tangent polygon for arclength-parameter angles offset by half a step:
            # it is an affine image of the corresponding regular n-gon.
            upper = chord / math.cos(step/2)
            self.assertLessEqual(chord, length + bound)
            self.assertLessEqual(length - bound, upper)
            self.assertLess(bound / chord, 1.01e-8)


class Export(unittest.TestCase):
    def test_full_cli_data_and_no_clobber(self):
        design = {"shapes": [{"id": "test", "kind": "circle", "width": 11, "height": 11}],
                  "pitches": [1], "angles_deg": [0, 45], "phases": [0, .5]}
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            src, out = root / "input.json", root / "run"
            src.write_text(json.dumps(design))
            with contextlib.redirect_stdout(io.StringIO()):
                sweep(src, out)
            self.assertEqual((out/"design.json").read_bytes(), src.read_bytes())
            with (out/"raw.csv").open() as handle:
                raw = list(csv.DictReader(handle))
            self.assertEqual(len(raw), 24)
            with (out/"summary.csv").open() as handle:
                for rec in csv.DictReader(handle):
                    vals = [float(r["abs_relative_pct"]) for r in raw if r["method"] == rec["method"]]
                    self.assertAlmostEqual(float(rec["mean_abs_pct"]), sum(vals)/len(vals))
                    self.assertEqual(float(rec["worst_abs_pct"]), max(vals))
            with self.assertRaisesRegex(ValueError, "exists"):
                sweep(src, out)
            design["pitches"].append(1e-9)
            src.write_text(json.dumps(design))
            with self.assertRaisesRegex(ValueError, "budget"):
                sweep(src, root/"failed")
            self.assertEqual({p.name for p in root.iterdir()}, {"run", "input.json"})

    def test_invalid_design(self):
        with self.assertRaises(ValueError):
            read_design({})
        with self.assertRaises(ValueError):
            Shape("circle", 4, 2)
        with self.assertRaises(ValueError):
            Shape("ellipse", math.nan, 4)


if __name__ == "__main__":
    unittest.main()
