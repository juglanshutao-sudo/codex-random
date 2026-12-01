import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from piforge import Invalid, check_product, derive, verify
from piforge.model import read_json

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return read_json(ROOT / "examples" / (name + ".json"))


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "piforge", *args],
                          cwd=ROOT, capture_output=True, text=True)


class PhysicalExamples(unittest.TestCase):
    def test_drag(self):
        raw = example("drag")
        cert = derive(raw)
        self.assertEqual(cert["formulas"], ["F/(rho*v^2*ell^2)", "mu/(rho*v*ell)"])
        self.assertEqual((cert["rank"], cert["nullity"]), (3, 2))
        self.assertEqual(verify(raw, cert)["verified"], True)
        self.assertEqual(check_product(raw, example("reynolds"))["basis_powers"], ["0", "-1"])
        self.assertEqual(check_product(raw, example("pressure-mistake"))["residual"]["L"], "1")

    def test_pendulum(self):
        raw = example("pendulum")
        self.assertEqual(derive(raw)["formulas"], ["period^2*g/ell"])
        self.assertEqual(check_product(raw, {"period": 1, "g": "1/2", "ell": "-1/2"})
                         ["basis_powers"], ["1/2"])

    def test_pipe(self):
        raw = example("pipe")
        self.assertEqual(derive(raw)["nullity"], 4)
        self.assertEqual(check_product(raw, example("pipe-friction"))["basis_powers"],
                         ["1", "-1", "0", "0"])

    def test_changed_repeats_and_order(self):
        original = example("drag")
        reordered = copy.deepcopy(original)
        del reordered["repeating"]
        reordered["variables"] = list(reversed(reordered["variables"]))
        other = derive(reordered)
        old = derive(original)
        from piforge.algebra import reduce_rows
        B = [a + other["B"][other["variables"].index(v)]
             for a, v in zip(old["B"], old["variables"])]
        self.assertEqual(len(reduce_rows(B, 4)[1]), 2)
        self.assertTrue(verify(reordered, other)["verified"])

    def test_empty_dimensions_and_zero_columns(self):
        for dimensions in ([], ["L", "T"]):
            raw = example("dimensionless")
            raw["dimensions"] = dimensions
            cert = derive(raw)
            self.assertEqual(cert["B"], [["1", "0"], ["0", "1"]])
            self.assertTrue(verify(raw, cert)["verified"])

    def test_full_rank(self):
        raw = {"dimensions": ["M", "T"], "variables": [
            {"name": "x", "powers": {"M": 1}}, {"name": "y", "powers": {"T": 1}}]}
        cert = derive(raw)
        self.assertEqual(cert["B"], [[], []])
        self.assertTrue(verify(raw, cert)["verified"])

    def test_repeat_errors(self):
        for repeating, message in [
            (["length", "diameter", "rho"], "diameter/length witnesses dependence"),
            (["rho", "rho", "v"], "duplicate"), (["rho", "v"], "need 3"),
            (["unknown"], "unknown")]:
            raw = example("pipe")
            raw["repeating"] = repeating
            with self.subTest(repeating=repeating), self.assertRaisesRegex(Invalid, message):
                derive(raw)

    def test_fractional_and_close(self):
        raw = {"dimensions": ["L"], "variables": [{"name": "x", "powers": {"L": "1/2"}},
                                                 {"name": "y", "powers": {"L": "1/3"}}]}
        self.assertEqual(derive(raw)["formulas"], ["y^3/x^2"])
        raw["dimensions"].append("T")
        raw["variables"][0]["powers"]["T"] = "1/2"
        raw["variables"][1]["powers"]["T"] = "100000000000000000001/300000000000000000000"
        self.assertEqual(derive(raw)["rank"], 2)

    def test_input_schema(self):
        for invalid in [True, 0.3, {}, "NaN", "1/0", "x*x"]:
            raw = example("pendulum")
            raw["variables"][0]["powers"]["T"] = invalid
            with self.subTest(value=invalid), self.assertRaises(Invalid):
                derive(raw)
        raw = example("pendulum")
        raw["variables"][0]["powers"]["Mass"] = 1
        with self.assertRaisesRegex(Invalid, "unknown powers"):
            derive(raw)
        raw = example("pendulum")
        raw["variables"][0]["unit"] = "degC"
        with self.assertRaisesRegex(Invalid, "unknown fields"):
            derive(raw)


class CertificateChecks(unittest.TestCase):
    def test_tampering(self):
        raw = example("drag")
        for field, value in [("schema","2"), ("D", []), ("variables", []), ("rank", 2),
                             ("nullity", True), ("B", []), ("pivots", ["F", "v", "ell"]),
                             ("formulas", ["x", "y"]), ("D_minor", {"rows": [1, 1, 2], "det": "1"}),
                             ("B_minor", {"rows": [0, 4], "det": "0"})]:
            cert = derive(raw)
            cert[field] = value
            with self.subTest(field=field), self.assertRaises(Invalid):
                verify(raw, cert)

    def test_nonzero_residual_and_dependent_basis(self):
        raw = example("dimensionless")
        cert = derive(raw)
        cert["B"] = [["1", "1"], ["1", "1"]]
        cert["formulas"] = ["porosity*area_ratio"] * 2
        with self.assertRaisesRegex(Invalid, "invalid determinant"):
            verify(raw, cert)
        raw = example("pendulum")
        cert = derive(raw)
        cert["B"][2][0] = "0"
        cert["formulas"] = ["period^2*g"]
        with self.assertRaisesRegex(Invalid, "nonzero"):
            verify(raw, cert)

    def test_accept_changed_rational_basis(self):
        raw = example("dimensionless")
        cert = derive(raw)
        cert.update(B=[["1/2", "1"], ["0", "-1"]], formulas=[
            "porosity^(1/2)", "porosity/area_ratio"], B_minor={"rows":[0,1], "det":"-1/2"})
        self.assertTrue(verify(raw, cert)["verified"])


class CommandLine(unittest.TestCase):
    def test_save_reopen_and_reject_changed_spec(self):
        with tempfile.TemporaryDirectory() as directory:
            cert_path = Path(directory) / "cert.json"
            run = cli("derive", "examples/drag.json")
            self.assertEqual(run.returncode, 0, run.stderr)
            cert_path.write_text(run.stdout, encoding="utf-8")
            self.assertEqual(cli("verify", "examples/drag.json", str(cert_path)).returncode, 0)
            raw = example("drag")
            raw["variables"][0]["powers"]["M"] = 2
            spec = Path(directory) / "changed.json"
            spec.write_text(json.dumps(raw), encoding="utf-8")
            rejected = cli("verify", str(spec), str(cert_path))
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("D disagrees", rejected.stderr)

    def test_bad_file_and_dimensioned_product(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "duplicate.json"
            bad.write_text('{"dimensions": [], "dimensions": []}', encoding="utf-8")
            rejected = cli("derive", str(bad))
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("duplicate JSON key", rejected.stderr)
        run = cli("check", "examples/drag.json", "examples/pressure-mistake.json")
        self.assertEqual(run.returncode, 1)
        self.assertFalse(json.loads(run.stdout)["dimensionless"])
