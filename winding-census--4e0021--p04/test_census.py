import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import unittest

from geometry import analyze, read_contours, winding_at

BOW = [[[0, 0], [3, 2], [0, 2], [2, 0]]]
UNIT = [[0, 0], [1, 0], [1, 1], [0, 1]]

def paths(raw):
    return read_contours({"contours": raw})

class GeometryTests(unittest.TestCase):
    def test_rational_crossing_heights_and_lobes(self):
        result = analyze(paths(BOW), include_bands=True)
        self.assertEqual(result["area_by_winding"], {"-1": "4/5", "1": "9/5"})
        self.assertIn("4/5", result["cuts_y"])
        self.assertEqual(result["signed_area"], "1")
        self.assertEqual(result["disagreement_area"], "0")
        self.assertIsNone(result["disagreement_witness"])
        for band in result["bands"]:
            point = tuple(map(F, band["point"]))
            self.assertEqual(winding_at(paths(BOW), point), band["winding"])

    def test_coincident_retraced_degenerate(self):
        for raw, expected in [([UNIT*2], {"2":"1"}), ([UNIT, UNIT[::-1]], {}),
                              ([[[1,1],[1,1],[1,1]]], {}),
                              ([[[0,0],[1,1],[2,2],[0,0]]], {})]:
            with self.subTest(raw=raw):
                self.assertEqual(analyze(paths(raw))["area_by_winding"], expected)

    def test_rational_inputs_and_spur(self):
        ring = [[0,0],["1/2",0],["1/2",1],["1/4",1],["1/4",2],["1/4",1],[0,1]]
        self.assertEqual(analyze(paths([ring]))["area_by_winding"], {"1":"1/2"})

    def test_ray_vertices_edges_and_interior(self):
        shape = paths([UNIT])
        for point,value in [((0,0),None), ((0,F(1,3)),None), ((F(1,2),0),None),
                            ((1,2),0), ((0,-1),0), ((F(1,2),F(1,2)),1)]:
            self.assertEqual(winding_at(shape,point),value)

    def test_negative_fractional_cli_point(self):
        cli = [sys.executable, str(Path(__file__).with_name("census.py"))]
        source = str(Path(__file__).with_name("examples")/"star.json")
        response = subprocess.run([*cli,"point",source,"0","-91/75"],capture_output=True)
        self.assertEqual(response.returncode,0,response.stderr)
        self.assertEqual(json.loads(response.stdout)["winding"],2)

    def test_bad_input(self):
        for raw in [None, {}, {"contours":[]}, {"contours":[[[1,2]]]},
                    {"contours":[[[1,2],[0,0],[1,False]]]},
                    {"contours":[[[1,2],[0,0],["1/0",1]]]}]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                read_contours(raw)

    def test_cli_reverse_and_replay_witness(self):
        cli = [sys.executable, str(Path(__file__).with_name("census.py"))]
        source = str(Path(__file__).with_name("examples")/"nested.json")
        report = json.loads(subprocess.check_output([*cli, "area", source]))
        probe = report["disagreement_witness"]
        answer = json.loads(subprocess.check_output([*cli, "point", source, *probe["point"]]))
        self.assertEqual((answer["winding"], answer["nonzero"], answer["evenodd"]), (2,True,False))
        hole = json.loads(subprocess.check_output([*cli,"area",source,"--reverse","2"]))
        self.assertEqual((hole["nonzero_area"],hole["evenodd_area"]), ("12","12"))
        bad = subprocess.run([*cli,"area",source,"--reverse","3"],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertNotIn(b"Traceback",bad.stderr)

if __name__ == "__main__":
    unittest.main()
