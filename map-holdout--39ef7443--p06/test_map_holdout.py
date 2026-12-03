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

    def test_antimeridian_endpoint_metric_and_direction(self):
        for sign in (1., -1.):
            a, _ = synthetic([(1,1),(0,0),(2,0),(0,2),(2,2)])
            plane = m.LocalPlane(180., 0.)
            marks = [(179.999,.001),(179.999,0),(-179.997,0),(179.999,.002),(-179.997,.002)]
            for f, (lon, lat) in zip(a["body"]["features"], marks):
                f["geometry"]["coordinates"] = [sign*lon, lat]
            _, rows, fc = m.analyze("meridian", a, plane)
            row = next(r for r in rows if r["point"] == 1)
            feature = next(f for f in fc["features"] if f["properties"]["point"] == 1)
            self.assertEqual(feature["geometry"]["type"], "MultiLineString")
            first, second = feature["geometry"]["coordinates"]
            self.assertEqual(first[0], [sign*179.999,.001])
            self.assertEqual(first[1], [-second[0][0], second[0][1]])
            self.assertEqual(first[1][0], sign*180.)
            for (x0,_),(x1,_) in (first, second):
                self.assertLess(abs(x1-x0), .002)
            delta = plane.forward(second[1]) - plane.forward(first[0])
            np.testing.assert_allclose(delta, [row["delta_e_m"], row["delta_n_m"]], atol=2e-8)
            self.assertAlmostEqual(np.linalg.norm(delta), feature["properties"]["held_m"], places=7)
            self.assertAlmostEqual(feature["properties"]["held_m"],222.639,places=3)

    def test_antimeridian_interpolation_and_cut_endpoints(self):
        self.assertEqual(m.vector_geometry([179., 2.],[-178., 5.])["coordinates"],
                         [[[179.,2.],[180.,3.]],[[-180.,3.],[-178.,5.]]])
        cases = [([180.,1.],[-179.,2.]), ([179.,1.],[-180.,2.]), ([-180.,1.],[180.,2.]),
                 ([12.,1.],[13.,2.]), ([179.,1.],[179.,1.])]
        for start, end in cases:
            g = m.vector_geometry(start,end)
            self.assertEqual(g["type"], "LineString")
            a,b = g["coordinates"]
            self.assertLess(abs(a[0]-b[0]), 2)
            np.testing.assert_allclose(m.ecef(*start), m.ecef(*a), atol=1e-8)
            np.testing.assert_allclose(m.ecef(*end), m.ecef(*b), atol=1e-8)

    def test_group_removes_adjacent_biased_marks(self):
        pts = [(0,0),(100,0),(0,100),(100,100),(2000,50),(2003,54)]
        a, plane = synthetic(pts, {4: (30.,40.), 5: (30.,40.)})
        _, individual, _ = m.analyze("double",a,plane)
        summary, grouped, vectors = m.analyze("double",a,plane,5.)
        for i in (5,6):
            r = next(g for g in grouped if g["point"]==i)
            self.assertEqual((r["withheld_points"],r["training_count"],r["hull"]), ("5 6",4,"outside"))
            self.assertAlmostEqual(r["held_m"],50.,places=7)
            self.assertLess(next(g["held_m"] for g in individual if g["point"]==i),1.)
            v = next(f for f in vectors["features"] if f["properties"]["point"]==i)
            self.assertEqual(v["properties"]["withheld_points"],[5,6])
        self.assertEqual(summary["valid_holdouts"],6)
        # At a radius below the 3-4-5 separation the neighbor remains in training.
        _, smaller, _ = m.analyze("double",a,plane,4.999)
        target = next(g for g in smaller if g["point"]==5)
        self.assertEqual(target["withheld_points"], "5")
        self.assertLess(target["held_m"],1.)

    def test_group_invalid_and_rank_deficient(self):
        a, plane = synthetic([(0,0),(1,0),(2,0),(1,1)])
        for radius, label in [(10.,"insufficient_training"),(.01,"refit_degenerate")]:
            _, rows, _ = m.analyze("group",a,plane,radius)
            self.assertEqual(rows[-1]["status"],label)
            self.assertIsNone(rows[-1]["held_m"])
        for v in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                m.analyze("group",a,plane,v)

    def test_real_iiif_crop_addresses_and_geometry(self):
        cases = [(BOSTON, 7, "1295,556,301,301/full", (150.375,150.)),
                 (SAIGON, 3, "10052,2593,301,301/max", (150.,150.))]
        for path, point, suffix, expected_local in cases:
            a = next(iter(m.annotations(json.loads(path.read_bytes())).values()))
            xy, _ = m.controls(a)[1][point-1]
            crop = m.crop_link(m.image_service(a["target"]),xy)
            self.assertEqual(crop["crop_status"],"ready")
            self.assertTrue(crop["crop_url"].endswith("/"+suffix+"/0/default.jpg"))
            self.assertEqual((crop["mark_in_crop_x"],crop["mark_in_crop_y"]),expected_local)
            l,t,w,h = map(int,crop["crop_region"].split(","))
            self.assertEqual((l + expected_local[0],t + expected_local[1]),xy)
            self.assertEqual((w,h),(301,301))

    def test_crop_fallbacks_and_clipping(self):
        source = {"id":"https://example.org/iiif/im","type":"ImageService3","width":80,"height":200}
        for xy,region in [((0,0),"0,0,80,151"),((79.9,199.9),"0,49,80,151")]:
            r=m.crop_link(m.image_service({"source":source}),xy)
            self.assertEqual(r["crop_region"],region)
        self.assertEqual(m.crop_link(m.image_service({"source":source}),[80,20])["crop_status"],"outside_image")
        for target, status in [({"source":"https://example.org/file.jpg"},"no_image_service"),
                               ({"source":dict(source,width=None)},"no_image_size"),
                               ({"source":dict(source,id="urn:example:file")},"no_image_service")]:
            row=m.crop_link(m.image_service(target),[25,30])
            self.assertEqual((row["crop_status"],row["crop_url"]), (status,None))

    def test_group_cli_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/"result"
            cmd=[sys.executable,str(ROOT/"map_holdout.py"),str(BOSTON),"--origin","-71.06","42.36",
                 "--neighbor-radius-px","150","--out",str(output)]
            proc=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            import csv
            with (output/"neighborhood.csv").open() as stream:
                top=next(csv.DictReader(stream))
            self.assertEqual((top["point"],top["withheld_points"],top["training_count"]),("1","1 2 8","5"))
            self.assertAlmostEqual(float(top["held_m"]),14.544,places=3)
            summary=json.loads((output/"summary.json").read_text())
            self.assertEqual(summary["neighborhood"]["valid_anchors"],8)
            fc=json.loads((output/"neighborhood.geojson").read_text())
            feature=next(f for f in fc["features"] if f["properties"]["point"]==1)
            self.assertEqual(feature["properties"]["crop_url"],top["crop_url"])
            self.assertEqual(feature["properties"]["withheld_points"],[1,2,8])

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
