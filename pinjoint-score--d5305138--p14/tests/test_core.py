import copy
import math
import unittest
import numpy as np
from pinjoint.ik import solve_chain, reconcile_contacts, forward
from pinjoint.engine import sample, evaluate
from pinjoint.templates import make_template
from pinjoint.score import validate, ScoreError, set_key, interpolate

class CoreSemantics(unittest.TestCase):
    def setUp(self):
        self.leg = {"anchor":[0,0],"lengths":[1,1],"rest":[-53.1301024,-73.7397952],"limits":[[-180,0],[-160,0]]}

    def test_known_two_link_endpoint(self):
        result = solve_chain([0,0],[1,-1],self.leg)
        self.assertLess(result["residual"],1e-8)
        self.assertTrue(np.allclose(result["points"][-1],[1,-1]))
        for a,b in zip(result["points"], result["points"][1:]):
            self.assertAlmostEqual(math.dist(a,b),1,places=10)

    def test_contact_moves_root_instead_of_stretching(self):
        root,q,report = reconcile_contacts([3,0],0,{"leg":self.leg},{"leg":{"point":[0,-1.6]}})
        p = forward(root,[1,1],q["leg"])
        self.assertLess(math.dist(p[-1],[0,-1.6]),2e-4)
        self.assertGreater(math.dist(root,[3,0]),1.0)
        for a,b in zip(p,p[1:]):
            self.assertAlmostEqual(math.dist(a,b),1,places=9)
        self.assertEqual(report["status"],"locked")

    def test_real_unreachable_residual(self):
        r = solve_chain([0,0],[4,0],self.leg)
        self.assertEqual(r["status"],"outside_length_reach")
        self.assertAlmostEqual(r["residual"],2,places=6)
        self.assertAlmostEqual(math.dist(r["points"][-1],[4,0]),r["residual"])

    def test_joint_bound_cannot_be_hidden(self):
        c = copy.deepcopy(self.leg)
        c["limits"] = [[-100,-80],[-100,-80]]
        c["rest"] = [-90,-90]
        r = solve_chain([0,0],[1,1],c)
        self.assertGreater(r["residual"],1)
        deg = np.degrees(r["angles"])
        self.assertTrue(np.all(deg >= -100-1e-8) and np.all(deg <= -80+1e-8))

    def test_general_ccd_three_links(self):
        c = {"lengths":[1,1,1],"limits":[[-180,180]]*3,"rest":[30,40,20]}
        r = solve_chain([0,0],[1.5,1.5],c)
        self.assertLess(r["residual"],2e-5)
        self.assertGreater(r["iterations"],0)
        for a,b in zip(r["points"],r["points"][1:]):
            self.assertAlmostEqual(math.dist(a,b),1,places=9)

    def test_range_equals_full_trajectory(self):
        s = make_template("step")
        full = sample(s,fps=8)
        partial = sample(s,start=2,end=3,fps=8)
        self.assertEqual(full[16:24],partial)

    def test_root_priority_reports_slip(self):
        s = make_template()
        s["contact_priority"] = "root-first"
        s = set_key(s,"root",0,[3,1.57])
        p = evaluate(s,0)
        self.assertEqual(p["root"],[3,1.57])
        self.assertEqual(p["contact"]["status"],"pin_slip_root_priority")
        self.assertGreater(p["contact"]["max_residual"],1)

    def test_incompatible_contacts_report_conflict(self):
        c = {"anchor":[0,0],"lengths":[1,1],"rest":[-60,-60],"limits":[[-180,180],[-180,180]]}
        _,_,report = reconcile_contacts([0,0],0,{"a":c,"b":c},{"a":{"point":[-5,0]},"b":{"point":[5,0]}})
        self.assertEqual(report["status"],"contact_conflict")
        self.assertGreater(report["max_residual"],2)

    def test_invalid_inputs_and_hold(self):
        s = make_template()
        s["rig"]["chains"]["left_arm"]["lengths"][0] = -1
        with self.assertRaises(ScoreError): validate(s)
        self.assertEqual(interpolate([{"time":0,"value":[0,0],"curve":"hold"},{"time":1,"value":[2,2]}],.9),[0,0])
        s = make_template()
        s["contacts"].append(dict(s["contacts"][0]))
        with self.assertRaisesRegex(ScoreError,"overlapping"): validate(s)
        for field in ("title", "cues"):
            s = make_template(); s[field] = None
            with self.assertRaises(ScoreError): validate(s)
        s = make_template(); s["stage"]["props"] = None
        with self.assertRaises(ScoreError): validate(s)

if __name__ == "__main__": unittest.main(verbosity=2)
