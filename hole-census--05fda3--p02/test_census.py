import json
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import unittest

from census import DomainError, edges, infer, location, measure
from experiment import example, negative_cases, positive_cases, rect, variants


class GeometricStudy(unittest.TestCase):
    def test_half_open_rays(self):
        diamond = edges([(0,2),(2,0),(4,2),(2,4)])
        rows = ["..#..",".#o#.","#ooo#",".#o#.","..#.."]
        for y, row in enumerate(rows):
            for x, cell in enumerate(row):
                self.assertEqual(location((x,y), diamond), {".":-1,"#":0,"o":1}[cell])

    def test_concave_vertices_and_horizontal_shelf(self):
        outline = positive_cases()[3][2][0]
        expected = ["###....","#o#....","#o#....","#o#####","#ooooo#","#######"]
        self.assertEqual(measure([outline], True).rows, expected)

    def test_measurement_twins_and_area_ambiguity(self):
        annulus, shifted, solid = [measure(example(name), True) for name in
                                  ("annulus", "annulus-shifted-hole", "area-twin")]
        self.assertEqual(annulus.report(), {"area":"32","boundary":32,"interior":16,"inferred_holes":1})
        self.assertEqual(annulus.report(), shifted.report())
        self.assertNotEqual(annulus.rows, shifted.rows)
        self.assertEqual(solid.area, annulus.area)
        self.assertEqual(solid.report()["inferred_holes"], 0)

    def test_labels_and_invariance(self):
        for name, h, rings in positive_cases():
            original = measure(rings)
            for op, sample in variants(rings):
                with self.subTest(name=name,op=op):
                    read = measure(sample)
                    self.assertEqual(read.report()["inferred_holes"], h)
                    if op == "dilate2":
                        self.assertEqual(read.area, 4*original.area)
                        self.assertEqual(read.boundary, 2*original.boundary)
                    else:
                        self.assertEqual(read.report(), original.report())

    def test_invalid_topologies(self):
        for name,rings,message in negative_cases():
            with self.subTest(name=name), self.assertRaisesRegex(DomainError, message):
                measure(rings)

    def test_collinear_vertices_and_closure(self):
        ring = [[0,0],[1,0],[2,0],[2,2],[0,2],[0,0]]
        self.assertEqual(measure([ring]).report(), measure([rect(0,0,2,2)]).report())

    def test_large_translation_exact_arithmetic(self):
        k = 2**75
        shape = [rect(k,-k,6,6), rect(k+2,-k+2,2,2)]
        self.assertEqual(measure(shape).report(), measure(example("annulus")).report())

    def test_component_counterexample(self):
        source = example("split-material")
        separate = [measure(source[:2]), measure(source[2:])]
        counts = [sum(getattr(m,k) for m in separate) for k in ("area","boundary","interior")]
        self.assertEqual(counts, [36,40,17])
        self.assertEqual(infer(*counts), 0)

    def test_reject_ill_formed_input(self):
        for malformed in [None, [], [[[0,0],[1,False],[0,1]]], [[[0,0],[1.0,0],[0,1]]],
                          [[[0,0],[1,0]]], [[[0,0],[1,0],[0,1],[1,0]]], [rect(0,0,5000,5000)]]:
            with self.subTest(malformed=malformed), self.assertRaises(DomainError):
                measure(malformed)
        for counts in [(Fraction(1,3),3,0),(1,4,4),(1,3,0),(0,4,0)]:
            with self.assertRaises(DomainError):
                infer(*counts)

    def test_cli_count_error_and_success(self):
        script = str(Path(__file__).with_name("census.py"))
        def invoke(*args):
            return subprocess.run([sys.executable,"-B",script,*args], capture_output=True,text=True)
        for args in [("counts","1/0","4","0"),("counts","1","4","9"),
                     ("shape",str(Path(__file__).with_name("examples")/"split-material.json"))]:
            result = invoke(*args)
            self.assertEqual(result.returncode,2)
            self.assertIn("input error:",result.stderr)
        result = invoke("counts","3/2","5","0")
        self.assertEqual(result.returncode,0)
        self.assertEqual(json.loads(result.stdout)["conditional_holes"],0)


if __name__ == "__main__":
    unittest.main()
