import json
import subprocess
import sys
import unittest

from test_lattice import ROOT, model, run


class ExactGeometry(unittest.TestCase):
    def test_nonzero_height_has_no_exact_mechanism(self):
        code, out = run(model("shallow_pair"))
        self.assertEqual(code,2)
        error = json.loads(out)
        self.assertEqual(error["kind"],"ill_conditioned")
        comp, = error["components"]
        self.assertEqual((comp["rank"],comp["numerical_rank"]),(2,1))
        self.assertEqual(comp["modes"],[])

    def test_flat_has_one_exact_mode(self):
        code,out = run(model("flat_pair"))
        self.assertEqual(code,2)
        error = json.loads(out)
        self.assertEqual(error["kind"],"mechanism")
        comp, = error["components"]
        self.assertEqual(comp["rank_method"],"exact_rational")
        self.assertEqual(comp["nullity"],1)
        self.assertEqual(abs(error["mode"]["C.y"]),1)

    def test_decimal_coordinates_do_not_round_before_exact_check(self):
        raw = (ROOT/"examples/shallow_pair.json").read_text()
        raw = raw.replace("[-1,0]","[-1,1]").replace("[1,0]","[1,1]").replace("[0,1e-17]","[0,1.00000000000000001]")
        p = subprocess.run([sys.executable,str(ROOT/"lattice.py"),"-"],input=raw,text=True,capture_output=True)
        self.assertEqual(json.loads(p.stderr)["kind"],"ill_conditioned")

    def test_short_distinct_vertical_edge_retains_exact_horizontal_mode(self):
        raw = (ROOT/"examples/shallow_pair.json").read_text().replace("[-1,0]","[1,1]").replace("[0,1e-17]","[1,1.00000000000000001]")
        p = subprocess.run([sys.executable,str(ROOT/"lattice.py"),"-"],input=raw,text=True,capture_output=True)
        diagnostic = json.loads(p.stderr)
        self.assertEqual(diagnostic["kind"],"mechanism")
        self.assertEqual(abs(diagnostic["mode"]["C.x"]),1)

    def test_component_with_true_and_apparent_zero_modes(self):
        data = model("shallow_pair")
        data["nodes"]["D"] = [2,0]
        data["members"]["BD"] = {"nodes":["B","D"],"E":70000,"A":.01}
        _, out = run(data)
        part, = json.loads(out)["components"]
        self.assertEqual(part["rank_method"],"exact_rational")
        self.assertEqual((part["rank"],part["numerical_rank"]),(3,2))
        self.assertEqual(part["nullity"],1)
        self.assertEqual(len(part["modes"]),1)
        self.assertEqual(abs(part["modes"][0]["displacement"]["D.y"]),1)

    def test_large_unconfirmed_rank_has_no_mechanism_claim(self):
        data = model("flat_pair")
        data["supports"] = {}
        for i in range(40):
            name = f"N{i}"
            data["nodes"][name] = [i+2,0]
            data["members"][name] = {"nodes":["B",name],"E":70000,"A":.01}
        _, out = run(data)
        error = json.loads(out)
        self.assertEqual(error["kind"],"unresolved_rank")
        self.assertIsNone(error["components"][0]["nullity"])
