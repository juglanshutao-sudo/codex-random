import json
import unittest

from test_lattice import model, run


class WorkComparison(unittest.TestCase):
    def test_mutual_energy_and_load_work(self):
        data = model("crossed_panel")
        code, out = run(data,"--work","east","west")
        self.assertEqual(code,0,out)
        report = json.loads(out)
        work = report["mutual_work"]
        self.assertEqual(list(report["cases"]),["east","west"])
        expected = sum(f*u for f,u in zip(data["cases"]["east"]["C"],
                              report["cases"]["west"]["displacement_m"]["C"]))
        self.assertAlmostEqual(work["force_a_on_displacement_b_J"],expected)
        self.assertAlmostEqual(work["force_b_on_displacement_a_J"],expected)
        self.assertAlmostEqual(work["axial_a_on_extension_b_J"],expected)
        self.assertGreater(abs(expected),.01)
        self.assertLess(work["max_abs_difference_J"],1e-12)

    def test_self_work_converts_kN(self):
        data = model("crossed_panel")
        data["units"]="m-kN-kPa"
        for member in data["members"].values():
            member["E"] /= 1000
        for case in data["cases"].values():
            for n,v in case.items():
                case[n]=[x/1000 for x in v]
        code,out = run(data,"--work","east","east")
        self.assertEqual(code,0,out)
        result=json.loads(out)
        self.assertAlmostEqual(result["mutual_work"]["force_a_on_displacement_b_J"],
                               2*result["cases"]["east"]["strain_energy_J"])

    def test_unknown_work_case(self):
        code,out = run(model("crossed_panel"),"--work","east","typo")
        self.assertEqual(code,2)
        self.assertIn("typo",json.loads(out)["message"])
