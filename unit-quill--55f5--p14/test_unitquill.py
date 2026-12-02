import json
import subprocess
import sys
import unittest
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from language import ModelError
from unitquill import infer

ROOT = Path(__file__).parent


def example(name):
    return infer((ROOT / "examples" / (name + ".uq")).read_text())


def check_witness(test, report):
    left, right = defaultdict(Fraction), defaultdict(Fraction)
    for term in report["conflict"]["terms"]:
        row = report["constraints"][term["id"]-1]
        weight = Fraction(term["weight"])
        for vector, target in [(row["lhs"], left), (row["rhs"], right)]:
            for key, value in vector.items():
                target[key] += weight * Fraction(value)
    test.assertFalse(any(left.values()))
    test.assertEqual({k: str(v) for k, v in right.items() if v}, report["conflict"]["residual"])
    test.assertTrue(any(right.values()))


class InferenceTests(unittest.TestCase):
    def test_derivative_and_integral_constraints(self):
        solved = example("suspension")["solution"]
        self.assertEqual(solved["drag"]["si"], {"kg": "1", "s": "-1"})
        self.assertEqual(solved["spring"]["si"], {"kg": "1", "s": "-2"})
        self.assertEqual(solved["impulse"]["si"], {"kg": "1", "m":"1", "s": "-1"})
        bad = infer("var t: s\nvar x: m\nvar q: m\nq = deriv(x,t)")
        check_witness(self, bad)
        with self.assertRaises(ModelError):
            infer("var x\nx = integral(x)")

    def test_existing_calculus_names_can_be_used_alongside_function_calls(self):
        model = """var integral: m
var deriv: s
var rate
var distance
rate = deriv(integral, deriv)
distance = integral(rate, deriv)
"""
        result = infer(model)
        self.assertEqual(result["status"], "unique")
        self.assertEqual(result["solution"]["rate"]["si"], {"m": "1", "s": "-1"})
        self.assertEqual(result["solution"]["distance"]["si"], {"m": "1"})

    def test_tabbed_caret(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "unitquill.py"), "-"],
                                input="var x: m\n\tx = y\n", text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        source, mark = result.stderr.splitlines()[-2:]
        self.assertEqual(source.index("y"), mark.index("^"))

    def test_pendulum_inverse(self):
        self.assertEqual(example("pendulum")["solution"]["gravity"]["si"], {"m": "1", "s": "-2"})

    def test_rc_infers_four_dimensions(self):
        result = example("rc")
        self.assertEqual(result["status"], "unique")
        self.assertEqual(result["solution"]["tau"]["si"], {"s": "1"})
        self.assertEqual(result["solution"]["capacitance"]["si"], {"kg": "-1", "m": "-2", "s": "4", "A": "2"})

    def test_ideal_gas(self):
        self.assertEqual(example("ideal-gas")["solution"]["gas_constant"]["si"],
                         {"kg": "1", "m": "2", "s": "-2", "mol": "-1", "K": "-1"})

    def test_diffusion_parametric_then_anchor(self):
        result = example("diffusion")
        self.assertEqual(result["free_dimensions"], ["elapsed"])
        self.assertEqual(result["solution"]["diffusion"]["parameters"], {"elapsed": "-1"})
        self.assertEqual(result["solution"]["diffusion"]["si"], {"m": "2"})
        source = (ROOT / "examples/diffusion.uq").read_text().replace("var elapsed", "var elapsed: s")
        self.assertEqual(infer(source)["solution"]["diffusion"]["si"], {"m": "2", "s": "-1"})

    def test_conflict_ignores_irrelevant_anchor(self):
        result = example("conflict")
        check_witness(self, result)
        lines = [result["constraints"][t["id"]-1]["line"] for t in result["conflict"]["terms"]]
        self.assertEqual(lines, [3, 5, 6])

    def test_exact_fractional_powers(self):
        result = infer("var x: m^(1/3)\nvar y\ny**(-2/3) = x")
        self.assertEqual(result["solution"]["y"]["si"], {"m": "-1/2"})

    def test_forward_declaration_and_addition_location(self):
        result = infer("z=x + y\nvar x: m\nvar y: s\nvar z")
        reason = result["constraints"][0]
        self.assertEqual((reason["line"], reason["column"], reason["reason"]), (1, 5, "operands of +"))
        check_witness(self, result)

    def test_constant_zero_is_scalar(self):
        result = infer("var x: A\nx=0")
        check_witness(self, result)

    def test_multiple_free_vectors_with_name_collisions(self):
        result = infer("var m: m\nvar K\nvar x\nvar y\nx = K*m/y")
        self.assertEqual(result["free_dimensions"], ["x", "y"])
        self.assertEqual(result["solution"]["K"], {"si": {"m": "-1"}, "parameters": {"x": "1", "y": "1"},
                                                    "display": "m^(-1) D[x] D[y]"})

    def test_dimensionless_functions(self):
        for function in ["exp", "log", "sin", "cos"]:
            with self.subTest(function=function):
                result = infer(f"var a: s\nvar b\nb={function}(a)")
                check_witness(self, result)

    def test_unconstrained_declared_symbol(self):
        result = infer("var x: ?\nvar measured: cd")
        self.assertEqual(result["free_dimensions"], ["x"])
        self.assertEqual(result["solution"]["measured"]["si"], {"cd": "1"})

    def test_syntax(self):
        for source, col in [
            ("var x: kq", 8), ("var x: ", 7), ("var x\nvar x", 5),
            ("var sin", 5), ("var x\nx = x^(1/0)", 10),
            ("var x\nx = x^(.5)", 8), ("var x\nx = typo", 5),
            ("var x\nx+ = 2", 4), ("var x\nx = 2x", 6),
            ("var x\nx = x = x", 7), ("var x\nx = &", 5),
            ("var x\nx = mystery(x)", 5), ("var x\nx = sqrt(x", 11),
        ]:
            with self.subTest(source=source):
                with self.assertRaises(ModelError) as error:
                    infer(source)
                self.assertEqual(error.exception.col, col)

    def test_normal_cli(self):
        proc = subprocess.run([sys.executable, "-B", str(ROOT/"unitquill.py"), "--json", "-"],
                              text=True, capture_output=True, input="var t: s\nvar f\nf=1/t")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["solution"]["f"]["si"], {"s": "-1"})

    def test_error_codes_and_json(self):
        for source, status, code in [("x = 2", "error", 2), ("var x: m\nx = 1", "inconsistent", 1),
                                     ("# nothing", "error", 2)]:
            with self.subTest(source=source):
                proc = subprocess.run([sys.executable, "-B", str(ROOT/"unitquill.py"), "--json", "-"],
                                      text=True, capture_output=True, input=source)
                self.assertEqual(proc.returncode, code)
                self.assertEqual(json.loads(proc.stdout)["status"], status)


if __name__ == "__main__":
    unittest.main()
