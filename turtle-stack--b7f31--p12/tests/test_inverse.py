import unittest
from pathlib import Path
from affine import device_probe, point
from interpreter import compile_source, explain

ROOT = Path(__file__).resolve().parents[1]


class InverseTests(unittest.TestCase):
    def test_mirror_stack_and_restoration(self):
        doc = compile_source((ROOT/"examples/inverse.tstk").read_text())
        first, second = [e for e in doc["events"] if e["op"] == "M"]
        self.assertEqual(first["segment"][1], [-5,9])
        inv = explain(doc["events"],first["step"],device=[-5,9])["device_probe"]
        self.assertEqual(inv["local"], [1,4])
        self.assertEqual(inv["rank"], 2)
        after_pop = explain(doc["events"],len(doc["events"]),device=[-5,9])["device_probe"]
        self.assertEqual(after_pop["local"], [-2,12])
        collapsed = explain(doc["events"],second["step"],device=second["segment"][1])["device_probe"]
        self.assertEqual(collapsed["preimage"], "line")
        self.assertEqual(collapsed["anchor"], [0,4])

    def test_singular_oblique_and_unreachable(self):
        m = [2,4,-3,-6,9,-1]
        probe = device_probe(m, 11,3)
        self.assertEqual(probe["rank"],1)
        for t in (-4,0,11):
            xy = [a+t*d for a,d in zip(probe["anchor"], probe["direction"])]
            for actual, expected in zip(point(m, *xy), [11,3]):
                self.assertAlmostEqual(actual,expected)
        self.assertEqual(device_probe(m, 11,4)["preimage"],"empty")
        self.assertEqual(device_probe([0,2,0,1,3,4],3,6)["preimage"],"line")

    def test_total_collapse(self):
        for xy, state in [([7,9],"plane"), ([7,10],"empty")]:
            result = device_probe([0,0,0,0,7,9], *xy)
            self.assertEqual((result["rank"],result["preimage"]), (0,state))

    def test_small_scale_and_outside_supported_domain(self):
        self.assertEqual(device_probe([1e-250,0,0,1e-250,0,0],1e-250,1e-250)["local"],[1,1])
        p = device_probe([1e-320,0,0,1,0,0],1,0)
        self.assertFalse(p["local_in_range"])
        self.assertIsInstance(p["local"][0],str)
        self.assertEqual(p["rank"],2)
