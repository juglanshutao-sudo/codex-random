from fractions import Fraction as Q
from itertools import product
import unittest
from ledger import analyze, integral, transfer, widths
from pulse_phase import run


class BoxTests(unittest.TestCase):
    def test_signed_box_against_corners(self):
        source, target = (-3,-1,2,9), (-3,-2,0,3,9)
        box = [(-3,-1), (-4,3), (2,7)]
        result = analyze(source, target, [-2,0,4], box)
        for method in result["methods"].values():
            def diff(u):
                return integral(widths(target), transfer(method["weights"], u)) - integral(widths(source), u)
            errors = [diff(u) for u in product(*box)]
            ext = method["box_extrema"]
            self.assertEqual((min(errors), max(errors)), (ext["minimum"], ext["maximum"]))
            self.assertEqual((diff(ext["argmin"]), diff(ext["argmax"])), (min(errors), max(errors)))

    def test_subcell_sweep(self):
        rows = [r for r in run() if r["method"] == "overlap"]
        self.assertTrue(all(r["mass_error"] == 0 for r in rows))
        self.assertTrue(all(r["shape_error"] == 0 for r in rows if r["phase"] == 0))
        self.assertTrue(any(r["shape_error"] > Q(0) for r in rows if r["phase"]))
