import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace

from optics import band, bands, focus_window, load_setup, minimum_stop, sample_report
from card import directed

ROOT = Path(__file__).resolve().parent
CASE = json.loads((ROOT / "examples/valley.json").read_text())


def ray_diameter(f, n, focus, object_distance):
    """Propagate marginal rays from an on-axis point through a thin lens."""
    plane = f if math.isinf(focus) else 1 / (1/f - 1/focus)
    pupil_height = f/(2*n)
    slope_in = 0 if math.isinf(object_distance) else pupil_height/object_distance
    slope_out = slope_in - pupil_height/f
    return 2 * abs(pupil_height + plane * slope_out)


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.s = load_setup(CASE)

    def test_ray_cross_check(self):
        for focus in [150.001, 280, 900, 8000, 25000, 8000000, math.inf]:
            for n in [1.4, 8, 16, 22, 45]:
                s = replace(self.s, focus=focus)
                row = band(s, n)
                self.assertAlmostEqual(ray_diameter(s.f,n,focus,row.near), s.coc, delta=5e-8)
                blur = ray_diameter(s.f,n,focus,row.far)
                if math.isfinite(row.far):
                    self.assertAlmostEqual(blur, s.coc, delta=5e-8)
                else:
                    self.assertLessEqual(blur, s.coc + 1e-10)
                expected = all(ray_diameter(s.f,n,focus,k) <= s.coc for k in (s.near,s.far))
                self.assertEqual(expected, row.covers)

    def test_hyperfocal_adjacent_floats(self):
        n = 16
        h = band(self.s, n).hyperfocal
        for setting, infinite in [(math.nextafter(h,0),False), (h,True),
                                  (math.nextafter(h,math.inf),True)]:
            row = band(replace(self.s, focus=setting), n)
            self.assertEqual(math.isinf(row.far), infinite)
        self.assertAlmostEqual(band(replace(self.s, focus=h),n).near, h/2)

    def test_infinity_focus(self):
        s = load_setup(dict(CASE, focus="inf", subject_far="∞"))
        self.assertEqual(s.extension, 0)
        b = band(s, 16)
        self.assertEqual(b.near, b.hyperfocal - s.f)
        self.assertTrue(math.isinf(b.far))

    def test_equivalent_units(self):
        labels = ("1 ft","12 in","0.3048 m","30.48 cm","304.8mm")
        values = [load_setup(dict(CASE, print_width=v)).coc for v in labels]
        for v in values:
            self.assertAlmostEqual(v, values[0])

    def test_print_geometry(self):
        self.assertAlmostEqual(self.s.print_coc, .196349543964544)
        wider = load_setup(dict(CASE, print_width="32 in"))
        farther = load_setup(dict(CASE, print_width="32 in", viewing_distance="90 cm"))
        self.assertEqual(wider.coc, self.s.coc/2)
        self.assertEqual(farther.coc, self.s.coc)
        self.assertGreater(band(wider,16).near, band(self.s,16).near)

    def test_choose_widest_or_none(self):
        self.assertEqual(sample_report(self.s, bands(self.s))["widest_covering_f_number"],22)
        bad = replace(self.s, stops=(5.6, 8))
        self.assertIsNone(sample_report(bad, bands(bad))["widest_covering_f_number"])

    def test_auto_focus_minimax_via_ray_sweep(self):
        for a, b in [("5m","inf"),("6m","12m"),("2m","2m"),("160mm","400mm")]:
            s = load_setup(dict(CASE, subject_near=a, subject_far=b, focus="auto"))
            worst = lambda distance: max(ray_diameter(s.f,8,distance,u) for u in (s.near,s.far))
            self.assertAlmostEqual(ray_diameter(s.f,8,s.focus,s.near),
                                   ray_diameter(s.f,8,s.focus,s.far), places=10)
            for j in range(101):
                other = s.f + (s.focus-s.f)*(.5+j/100)
                self.assertLessEqual(worst(s.focus), worst(other)+1e-12)
            self.assertAlmostEqual(minimum_stop(s), 8*worst(s.focus)/s.coc, places=9)

    def test_inverse_window(self):
        s = load_setup(json.loads((ROOT/"examples/ridge.json").read_text()))
        self.assertEqual(s.focus, 10000)
        self.assertEqual(sample_report(s, bands(s))["widest_covering_f_number"],16)
        for n in [16,22,32]:
            left,right = focus_window(s,n)
            probes = [(left*.999,False), (left*1.0001,True)]
            if math.isfinite(right):
                probes.extend([(right*.9999,True),(right*1.001,False)])
            else:
                probes.append((math.inf,True))
            for t, verdict in probes:
                self.assertEqual(max(ray_diameter(s.f,n,t,u) for u in (s.near,s.far)) <= s.coc,
                                 verdict)
            for bound, up in [(left,True),(right,False)]:
                label = float(directed(bound, "m", up))*1000
                self.assertTrue(left <= label <= right)

    def test_unlimited_and_unattainable_windows(self):
        point = load_setup(dict(CASE,focus="auto",subject_near="1000m",
                                subject_far="1000m"))
        self.assertEqual(minimum_stop(point),0)
        self.assertTrue(math.isinf(focus_window(point,32)[1]))
        hard = load_setup(dict(CASE,focus="auto",subject_near="200mm",subject_far="inf"))
        report = sample_report(hard, bands(hard))
        self.assertIsNone(report["selected_stop_focus_window_mm"])
        self.assertGreater(report["minimum_f_number_with_optimal_focus"],max(hard.stops))

    def test_bad_data(self):
        for key, val in [("focus","150mm"),("focus","nan m"),("focus","1e600m"),
                         ("subject_near","inf"),("subject_near","20m"),("focus",0),
                         ("stops",[]),("stops",[False]),("stops",[float("nan")]),
                         ("viewing_distance","1000000000 m"),("distance_unit",{}),
                         ("print_width","16"),("unknown","1 m")]:
            with self.subTest(key=key,val=val), self.assertRaises(ValueError):
                load_setup(dict(CASE, **{key:val}))

    def test_cli_output_compatible_json_and_pdf(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/"test.pdf"
            invoke = [sys.executable, "-B", str(ROOT/"focus.py"),str(ROOT/"examples/valley.json"),
                      "--pdf", str(output)]
            result = subprocess.run(invoke, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["widest_covering_f_number"],22)
            first = output.read_bytes()
            self.assertTrue(first.startswith(b"%PDF-"))
            subprocess.run(invoke, capture_output=True, check=True)
            self.assertEqual(first, output.read_bytes())

if __name__ == "__main__":
    unittest.main()
