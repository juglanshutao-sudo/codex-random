import json
import unittest

import numpy as np

from test_lattice import model, run


class DisconnectedDiagnostics(unittest.TestCase):
    def test_local_zero_extension_witnesses(self):
        data = model("floating_parts")
        code, out = run(data)
        self.assertEqual(code, 2)
        error = json.loads(out)
        self.assertIn("components", error)
        self.assertEqual(error["nullity"], 6)
        self.assertEqual([p["nullity"] for p in error["components"]], [3,3])
        for part in error["components"]:
            self.assertEqual(part["fixed_dofs"], [])
            self.assertEqual(part["nullity"], len(part["modes"]))
            axes = [name+"."+axis for name in part["nodes"] for axis in "xy"]
            basis = []
            for mode in part["modes"]:
                v = mode["displacement"]
                self.assertTrue(set(v) <= set(axes))
                basis.append([v.get(a,0) for a in axes])
                self.assertAlmostEqual(max(map(abs,v.values())),1)
                for bar in part["members"]:
                    a,b = data["members"][bar]["nodes"]
                    delta = np.subtract(data["nodes"][b],data["nodes"][a])
                    diff = [v.get(b+"."+axis,0)-v.get(a+"."+axis,0) for axis in "xy"]
                    self.assertLess(abs(delta@diff/np.linalg.norm(delta)),1e-12)
            self.assertEqual(np.linalg.matrix_rank(basis), part["nullity"])

    def test_stable_panel_and_two_isolated_nodes(self):
        data = model("crossed_panel")
        data["nodes"].update({"loose":[20,20],"clamped":[21,21]})
        data["supports"]["loose"]="x"
        data["supports"]["clamped"]="xy"
        _, out = run(data)
        error = json.loads(out)
        self.assertIn("components", error)
        p,q,r = error["components"]
        self.assertEqual([p["nullity"],q["nullity"],r["nullity"]],[0,1,0])
        self.assertEqual(q["fixed_dofs"],["loose.x"])
        self.assertEqual(abs(q["modes"][0]["displacement"]["loose.y"]),1)
