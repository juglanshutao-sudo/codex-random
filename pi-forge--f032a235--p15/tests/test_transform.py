from copy import deepcopy
from pathlib import Path
import unittest

from piforge import Invalid, derive, transform, verify_transform
from piforge.model import read_json

ROOT = Path(__file__).resolve().parents[1]


class Transform(unittest.TestCase):
    def test_drag_two_directions_and_tamper(self):
        raw = read_json(ROOT/"examples/drag.json")
        a,b = derive(raw), derive(dict(raw,repeating=["rho","v","mu"]))
        change = transform(raw,a,b)
        self.assertEqual(change["target_to_source"], [["1","0"],["-2","-1"]])
        self.assertTrue(verify_transform(raw,a,b,change)["verified"])
        forgery = deepcopy(change)
        forgery["source_to_target"][1][0] = "2"
        with self.assertRaisesRegex(Invalid,"mismatch"):
            verify_transform(raw,a,b,forgery)

    def test_nondiagonal_rational_certified_basis(self):
        raw = dict(dimensions=[], variables=[dict(name="x",powers={}),dict(name="y",powers={})])
        a = derive(raw)
        b = dict(a,B=[["1/2","1"],["1","1"]],formulas=["x^(1/2)*y","x*y"],
                 B_minor={"rows":[0,1],"det":"-1/2"})
        change = transform(raw,a,b)
        self.assertEqual(change["source_to_target"],[["-2","2"],["2","-1"]])
        self.assertTrue(verify_transform(raw,a,b,change)["verified"])
        with self.assertRaisesRegex(Invalid,"determinant"):
            transform(raw,a,dict(b,B_minor={"rows":[0,1],"det":"1"}))

    def test_empty_basis(self):
        raw = dict(dimensions=["L"],variables=[dict(name="x",powers={"L":1})])
        cert = derive(raw)
        change = transform(raw,cert,cert)
        self.assertEqual(change["source_to_target"],[])
        self.assertTrue(verify_transform(raw,cert,cert,change)["verified"])
