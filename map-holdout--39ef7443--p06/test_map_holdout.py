import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

import map_holdout as m

ROOT = Path(__file__).resolve().parent
BOSTON = ROOT / "examples/boston/annotation.json"
SAIGON = ROOT / "examples/saigon/annotation.json"


def synthetic(xy, xy_error=None):
    plane = m.LocalPlane(0., 0.)
    en = np.array(xy) @ [[2., 1.], [-1., 3.]] + [100., 500.]
    if xy_error:
        for i, dxdy in xy_error.items():
            en[i] += dxdy
    features = [dict(type="Feature", properties=dict(resourceCoords=list(p)),
                     geometry=dict(type="Point", coordinates=plane.inverse(y))) for p, y in zip(xy, en)]
    return dict(type="Annotation", motivation="georeferencing", id="synthetic",
                target=dict(source="https://example.org/synthetic"),
                body=dict(type="FeatureCollection", features=features)), plane


class AuditTests(unittest.TestCase):
    def test_real_legacy_page(self):
        maps = m.annotations(json.loads(BOSTON.read_bytes()))
        k = next(iter(maps))
        s, r, g = m.analyze(k, maps[k], m.LocalPlane(-71.06, 42.36))
        self.assertEqual((k, len(r), s["valid_holdouts"]), ("9e8b16102ca3f159", 8, 8))
        self.assertEqual((r[0]["point"], r[0]["hull"]), (7, "outside"))
        self.assertAlmostEqual(r[0]["held_m"], 20.835, places=3)
        self.assertEqual(len(g["features"]), 8)
        self.assertEqual(s["selector"], maps[k]["target"]["selector"])

    def test_modern_real_annotation_and_press_oracle(self):
        a = json.loads(SAIGON.read_bytes())
        plane = m.LocalPlane(106.7, 10.78)
        s, rows, _ = m.analyze(a["id"], a, plane)
        xy = np.array([x for x, _ in m.controls(a)[1]])
        en = np.array([plane.forward(y) for _, y in m.controls(a)[1]])
        design = np.column_stack((xy, np.ones(len(xy))))
        q, _ = np.linalg.qr(design)
        h = q @ q.T
        residuals = (h @ en - en) / (1.0 - h.diagonal())[:, None]
        for r in rows:
            np.testing.assert_allclose([r["delta_e_m"], r["delta_n_m"]], residuals[r["point"]-1], atol=1e-8)
        self.assertEqual(s["controls"], 6)

    def test_plant_and_clean_grid(self):
        pts = [(0, 0), (1, 0), (1, 1), (0, 1), (.5, .4), (7, .2)]
        for error in ({}, {5: (30., 40.)}):
            a, plane = synthetic(pts, error)
            _, rows, _ = m.analyze("synthetic", a, plane)
            if error:
                self.assertEqual((rows[0]["point"], rows[0]["hull"]), (6, "outside"))
                self.assertLess(rows[0]["fit_m"], 2)
                self.assertAlmostEqual(rows[0]["held_m"], 50, places=7)
            else:
                self.assertLess(max(r["held_m"] for r in rows), 1e-7)

    def test_inner_error_boundary(self):
        pts = [(0, 0), (20, 0), (20, 20), (0, 20), (10, 10), (10, 0)]
        a, plane = synthetic(pts, {4: (6., 8.)})
        _, rows, _ = m.analyze("synthetic", a, plane)
        byid = {r["point"]:r for r in rows}
        self.assertAlmostEqual(byid[5]["held_m"], 10.)
        self.assertEqual((byid[5]["hull"],byid[6]["hull"]), ("inside","boundary"))

    def test_degenerate_subsets(self):
        cases = [([(0,0),(1,0),(0,1)], 0, "refit_degenerate"),
                 ([(0,0),(1,0),(2,0),(1,1)], 3, "refit_degenerate"),
                 ([(0,0),(1,0),(2,0),(3,0)], 0, "full_degenerate"),
                 ([(0,0),(1,0),(2,1e-11),(3,0)], 0, "full_degenerate")]
        for xy, expected, status in cases:
            a, plane = synthetic(xy)
            s, rows, g = m.analyze("synthetic", a, plane)
            self.assertEqual((s["valid_holdouts"],len(g["features"])), (expected,expected))
            self.assertEqual(rows[-1]["status"], status)
            self.assertIsNone(rows[-1]["held_m"])
            self.assertIsNone(rows[-1]["rank"])

    def test_projection(self):
        # Independently known ellipsoid-axis construction at the equator.
        eq = m.LocalPlane(0., 0.)
        np.testing.assert_allclose(eq.forward([.5,0.]), [m.A*np.sin(np.deg2rad(.5)), 0.], atol=1e-9)
        for origin, target in [([179.95, 10.],[-179.95, 10.02]), ([-140.,85.],[-139.8,85.001])]:
            plane = m.LocalPlane(*origin)
            np.testing.assert_allclose(plane.inverse(plane.forward(target)), target, atol=1e-10,rtol=0)
        with self.assertRaisesRegex(ValueError, "100 km"):
            eq.forward([180.,0.])
        self.assertIsNone(eq.inverse([101000.,0.]))

    def test_reject_bad_controls(self):
        a, _ = synthetic([(0,0),(1,0),(0,1)])
        for value in ([None,0],[True,False],[1,float("nan")],[181,0],[1,0,0]):
            modified = copy.deepcopy(a)
            modified["body"]["features"][0]["geometry"]["coordinates"] = value
            with self.assertRaises(ValueError):
                m.controls(modified)
        a["body"]["features"].append(a["body"]["features"][0])
        with self.assertRaisesRegex(ValueError, "repeats"):
            m.controls(a)

    def test_cli_selection_and_exports(self):
        def run(*args):
            return subprocess.run([sys.executable,str(ROOT/"map_holdout.py"),*map(str,args)], capture_output=True,text=True)
        a, _ = synthetic([(0,0),(1,0),(0,1)])
        b = copy.deepcopy(a)
        b["id"] = "inset"
        with tempfile.TemporaryDirectory() as temp:
            page, folder = Path(temp)/"page.json", Path(temp)/"out"
            page.write_text(json.dumps(dict(type="AnnotationPage",items=[a,b])))
            self.assertEqual(run(page,"--list").stdout.splitlines(), ["synthetic","inset"])
            self.assertEqual(run(page,"--origin",0,0).returncode, 2)
            self.assertEqual(run(page,"--origin",0,0,"--map","inset","--out",folder).returncode, 1)
            self.assertEqual(json.loads((folder/"summary.json").read_text())["annotation"],"inset")
            self.assertEqual(run(BOSTON,"--origin",-71.06,42.36,"--out",folder).returncode, 2)


if __name__ == "__main__":
    unittest.main()
