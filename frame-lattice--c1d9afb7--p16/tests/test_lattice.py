import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def model(name="three_joint"):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def run(data, *args):
    proc = subprocess.run([sys.executable, str(ROOT / "lattice.py"), "-", *args],
                          input=json.dumps(data), text=True, capture_output=True)
    return proc.returncode, proc.stdout if proc.returncode == 0 else proc.stderr


class TrussCLI(unittest.TestCase):
    def report(self, data, *args):
        code, output = run(data, *args)
        self.assertEqual(code, 0, output)
        return json.loads(output)

    def test_asymmetric_gravity(self):
        case = self.report(model(), "--case", "gravity")["cases"]["gravity"]
        self.assertAlmostEqual(case["reaction_N"]["A"][1], 2000)
        self.assertAlmostEqual(case["reaction_N"]["B"][1], 1000)
        self.assertAlmostEqual(case["axial_N"]["AC"], -2000*math.sqrt(13)/3)
        self.assertAlmostEqual(case["axial_N"]["AB"], 4000/3)
        self.assertAlmostEqual(case["axial_N"]["BC"], -5000/3)
        self.assertLess(abs(case["moment_residual_Nm"]), 1e-8)

    def test_superposition(self):
        cases = self.report(model())["cases"]
        for node in "ABC":
            for i in (0,1):
                self.assertAlmostEqual(cases["gravity"]["displacement_m"][node][i]
                                       + cases["side"]["displacement_m"][node][i],
                                       cases["combined"]["displacement_m"][node][i], places=14)

    def test_unit_roundtrip(self):
        data = model()
        baseline = self.report(data)["cases"]
        data["units"] = "mm-N-MPa"
        for coord in data["nodes"].values():
            coord[:] = [1000*x for x in coord]
        for member in data["members"].values():
            member["A"] *= 1e6
            member["E"] /= 1e6
        result = self.report(data)["cases"]
        for name in baseline:
            for field in ("displacement_m","reaction_N"):
                for node in data["nodes"]:
                    for value, reference in zip(result[name][field][node], baseline[name][field][node]):
                        self.assertTrue(math.isclose(value, reference, abs_tol=1e-10, rel_tol=1e-12))
            for bar, value in result[name]["axial_N"].items():
                self.assertAlmostEqual(value, baseline[name]["axial_N"][bar], places=9)

    def test_four_bar_mode(self):
        code, out = run(model("four_bar"))
        self.assertEqual(code, 2, out)
        error = json.loads(out)
        self.assertEqual(error["kind"], "mechanism")
        self.assertEqual(error["nullity"], 1)
        self.assertGreater(abs(error["mode"]["C.x"]), .99)

    def test_floating_triangle(self):
        data = model()
        data["supports"].clear()
        self.assertEqual(json.loads(run(data)[1])["nullity"], 3)

    def test_all_restrained(self):
        data = model()
        data["supports"] = dict.fromkeys(data["nodes"], "xy")
        case = self.report(data, "--case", "gravity")["cases"]["gravity"]
        self.assertEqual(case["reaction_N"]["C"], [0,3000])
        self.assertEqual(case["strain_energy_J"], 0)

    def test_duplicate_length_zero(self):
        data = model()
        data["nodes"]["B"] = data["nodes"]["A"]
        code, out = run(data)
        self.assertEqual(code, 2, out)
        self.assertIn("length", json.loads(out)["message"])

    def test_support_load(self):
        data = model()
        data["cases"] = {"only":{"A":[-125,90]}}
        case = self.report(data)["cases"]["only"]
        self.assertEqual(case["reaction_N"]["A"], [125,-90])
        self.assertEqual(case["strain_energy_J"], 0)
