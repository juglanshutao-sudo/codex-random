import json
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
import unittest

from unit_forge import Diagnostic, run

ROOT = Path(__file__).resolve().parents[1]


class Language(unittest.TestCase):
    def check_error(self, src, code, marked, line=1):
        with self.assertRaises(Diagnostic) as case:
            run(src)
        d = case.exception
        self.assertEqual((d.code, d.line), (code, line))
        self.assertEqual(d.source[d.token.start:d.token.end], marked)
        return d

    def test_precedence(self):
        for expr, expected in {
            "-2^2": "-4", "(-2)^2": "4", "2^3^2": "512", "2^-3": "1/8",
            "2^-2^2": "1/16", "20 / 5 * 2": "8", "1 - 2 - 3": "-4",
            "1+2*3^2": "19", "(.125 + 3e-1) * 2": "17/20",
        }.items():
            with self.subTest(expr=expr):
                self.assertEqual(run("show " + expr)[0]["exact"], expected)

    def test_unit_algebra(self):
        for src, result in [
            ("1[N]*1[m] -> [J]", "1"),
            ("1[kPa] * 1[L] -> [J]", "1"),
            ("1[kg*m/s/s] -> [N]", "1"),
            ("1[1/s] -> [Hz]", "1"), ("1[h^-1] -> [Hz]", "1/3600"),
            ("1[in]^3 -> [galUS]", "1/231"),
            ("1[kW]*1[h] -> [kWh]", "1"),
            ("1[kg*m^2/(s^3*A)]*2[A] -> [W]", "2"),
            ("1[mol/cd]*2[cd] -> [mol]", "2"),
        ]:
            with self.subTest(src=src):
                self.assertEqual(run("show " + src)[0]["exact"], result)

    def test_mixed_temperatures(self):
        for src, exact, kind in [
            ("degF(32) - degC(0) -> [dK]", "0", "interval"),
            ("degF(-40) -> [degC]", "-40", "point"),
            ("degC(20) + 9[dF] -> [degC]", "25", "point"),
            ("9[dF] + degC(20) -> [degC]", "25", "point"),
            ("K(10) - 1[dF] -> [K]", "85/9", "point"),
            ("degF(-459.67) -> [K]", "0", "point"),
            ("(2[J/dC]*18[dF]) -> [J]", "20", "linear"),
            ("(1[dF]/1[s])*1[min] -> [dC]", "100/3", "interval"),
        ]:
            with self.subTest(src=src):
                row = run("show " + src)[0]
                self.assertEqual((row["exact"], row["kind"]), (exact, kind))

    def test_affine_rejections(self):
        for expr, code, token in [
            ("K(1)+degC(2)", "E_AFFINE", "+"),
            ("1[dF]-degF(32)", "E_AFFINE", "-"),
            ("2*K(1)", "E_AFFINE", "*"),
            ("K(1)/K(2)", "E_AFFINE", "/"),
            ("K(1)^0", "E_AFFINE", "^"),
            ("-degC(5)", "E_AFFINE", "-"),
            ("30[degC]", "E_AFFINE", "[degC]"),
            ("1[J/(kg*K)]", "E_AFFINE", "*"),
            ("1[dF] -> [K]", "E_AFFINE", "[K]"),
            ("degC(10) -> [dC]", "E_AFFINE", "[dC]"),
            ("degC(-273.16)", "E_ZERO_K", "degC"),
            ("K(1)-2[dK]", "E_ZERO_K", "-"),
            ("K(1[m])", "E_DIM", "K"),
        ]:
            with self.subTest(expr=expr):
                self.check_error("show " + expr, code, token)

    def test_faults_and_spans(self):
        for src, code, token in [
            ("show 1[m]+1[s]", "E_DIM", "+"), ("show 2[mm] -> [min]", "E_DIM", "[min]"),
            ("show 1[kg/(metre*s)]", "E_NAME", "metre"), ("show floww", "E_NAME", "floww"),
            ("show 1 / 0", "E_DIV_ZERO", "/"), ("show 0 ^ -1", "E_DIV_ZERO", "^"),
            ("show 1[m^33]", "E_EXP", "33"), ("show 1^1.5", "E_EXP", "^"),
            ("show 1^1[s]", "E_EXP", "^"), ("show 1e999", "E_LIMIT", "1e999"),
            ("show (1e300)^32", "E_LIMIT", "^"), ("show ((1[m]^32)^32)", "E_LIMIT", "^"),
            ("show (3", "E_SYNTAX", ""), ("show 3 4", "E_SYNTAX", "4"),
            ("show 3 @ 4", "E_TOKEN", "@"), ("let show = 7", "E_BIND", "show"),
        ]:
            with self.subTest(src=src):
                self.check_error(src, code, token)
        err = self.check_error("# first\n\tshow 2 + 3[m]", "E_DIM", "+", 2)
        self.assertEqual((err.record()["column"], err.record()["end_column"]), (9, 10))
        self.assertEqual(err.render("file").splitlines()[-1].index("^"), 13)
        self.assertEqual(self.check_error("show (1 # no closer", "E_SYNTAX", "").token.start, 8)
        self.check_error("let a = 4\nlet a = 7", "E_BIND", "a", 2)

    def test_exact_affine_grid_against_independent_formulas(self):
        rng = random.Random(13009)
        for _ in range(120):
            c = rng.randint(-150, 200)
            f = rng.randint(-40, 300)
            d = rng.randint(-150, 150)
            cases = [
                (f"degC({c}) -> [degF]", Fraction(c * 9, 5) + 32),
                (f"degF({f}) - degC({c}) -> [dF]", Fraction(f-32) - Fraction(c*9, 5)),
                (f"degC({c}) + {d}[dF] -> [K]", Fraction(c) + Fraction(27315,100) + Fraction(d*5,9)),
            ]
            for expr, want in cases:
                got = Fraction(run("show " + expr)[0]["exact"])
                self.assertEqual(got, want, expr)

    def test_cli_file_stdin_match_and_json(self):
        example = ROOT / "examples/tankless.uf"
        cmd = [sys.executable, "-B", str(ROOT / "unit_forge.py"), "--json"]
        byfile = subprocess.check_output(cmd + [str(example)])
        bypipe = subprocess.check_output(cmd, input=example.read_bytes())
        self.assertEqual(byfile, bypipe)
        data = json.loads(byfile)
        self.assertEqual([row["unit"] for row in data], ["dF", "dK", "L/min", "kW", "kWh"])
        self.assertEqual(data[0]["exact"], "40")
        self.assertEqual(data[0]["value"], "40")

    def test_cli_failure_is_atomic_and_structured(self):
        path = ROOT / "examples/bad-load.uf"
        cmd = [sys.executable, "-B", str(ROOT / "unit_forge.py"), "--json", str(path)]
        proc = subprocess.run(cmd, capture_output=True)
        self.assertEqual((proc.returncode, proc.stdout), (1, b""))
        err = json.loads(proc.stderr)["error"]
        self.assertEqual((err["code"], err["line"], err["column"], err["end_column"]),
                         ("E_AFFINE", 4, 19, 20))


if __name__ == "__main__":
    unittest.main()
