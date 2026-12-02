import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from witness import execute, compare, defaults, ProgramError

BASE = Path(__file__).resolve().parent
BOTH = ["Inexact", "Rounded"]


class Semantics(unittest.TestCase):
    def test_sticky_and_clear(self):
        r = execute("a = div 1 3\nb = div 2 3\nclear Rounded\nc = mul 1.20 2")
        self.assertEqual([s["raised"] for s in r["steps"]], [BOTH, BOTH, [], []])
        self.assertEqual([s["sticky"] for s in r["steps"]], [BOTH, BOTH, ["Inexact"], ["Inexact"]])
        self.assertEqual(r["registers"]["c"]["value"]["text"], "2.40")

    def test_trap_transaction(self):
        r = execute((BASE / "examples/trap.dw").read_text())
        s = r["steps"][-1]
        self.assertEqual((r["status"], s["trap"], s["raised"]), ("trapped", "Inexact", BOTH))
        self.assertEqual(r["registers"]["balance"]["value"]["text"], "-0.00")
        self.assertNotIn("after", r["registers"])
        self.assertIsNone(s["result"])

    def test_context_change_preserves_operands(self):
        r = execute("raw = load 912.3000\ncontext prec=3\na = plus $raw\ncontext prec=7\nb = plus $raw")
        a,b = r["steps"][2],r["steps"][4]
        self.assertEqual(a["result"]["text"], "912")
        self.assertEqual(b["result"]["text"], "912.3000")
        self.assertEqual(a["operands"][0]["line"], 1)

    def test_negative_zero_and_exact_rounded(self):
        r = execute("a = quantize -0.002 0.01\nb = quantize 1.2300 0.01")
        self.assertEqual(r["steps"][0]["result"], {"text":"-0.00","sign":1,"digits":"0","exponent":-2,"quantum":"1E-2"})
        self.assertEqual(r["steps"][1]["raised"], ["Rounded"])

    def test_subnormal_and_quantize_no_underflow(self):
        r = execute("context prec=3 Emin=-2 Emax=2\na = quantize 0.00999 0.001\nb = div 0.001 3")
        self.assertEqual(r["steps"][1]["raised"], BOTH)
        self.assertEqual(r["steps"][2]["raised"], ["Inexact","Rounded","Subnormal","Underflow"])

    def test_invalid_and_infinity(self):
        r = execute("a = div 1 0\nb = add Infinity -Infinity\nc = plus sNaN42")
        self.assertEqual([s["result"]["text"] for s in r["steps"]], ["Infinity","NaN","NaN42"])
        self.assertTrue(all(s["result"]["quantum"] is None for s in r["steps"]))

    def test_rounding_comparison(self):
        src = (BASE / "examples/settlement.dw").read_text()
        c = compare(src, {"prec":9,"rounding":"half_even"}, {"prec":9,"rounding":"half_up"})
        self.assertEqual(c["first_difference"], 5)
        self.assertEqual([d["line"] for d in c["differences"]], [5,6])
        self.assertEqual(c["differences"][1]["left"]["result"]["text"], "22.66")

    def test_fma_single_round(self):
        r = execute("context prec=3\np = mul 1.23 1.23\na = sub $p 1.51\nb = fma 1.23 1.23 -1.51")
        self.assertEqual(r["steps"][-1]["result"]["text"], "0.0029")
        self.assertEqual(r["steps"][-2]["result"]["text"], "0.00")

    def test_bad_programs(self):
        for source in ["a = div 4", "x = plus $ghost", "r = load 1.2.3", "clear Other",
                       "trap Inexact", "context prec=0", "context Emin=2","u = plus xxx"]:
            with self.subTest(source=source), self.assertRaises(ProgramError):
                execute(source)
        for cfg in [{"prec":True},{"rounding":"ceilish"},{"traps":"Inexact"},{"Emax":-1}]:
            with self.subTest(cfg=cfg), self.assertRaises(ProgramError):
                execute("", cfg)

    def test_replay_and_damaged_receipt(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(BASE / "witness.py"),*map(str,args)],capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as d:
            name = Path(d) / "trace.json"
            self.assertEqual(cli("run", BASE/"examples/trap.dw", "--save", name).returncode, 1)
            self.assertEqual(cli("replay", name).returncode, 0)
            rec=json.loads(name.read_text())
            rec["report"]["steps"][-1]["raised"]=[]
            name.write_text(json.dumps(rec))
            self.assertEqual(cli("replay", name).returncode, 2)

    def test_reference_vectors(self):
        cases=json.loads((BASE/"examples/spec-vectors.json").read_text())
        for ident, lhs, rhs, out, raised in cases:
            with self.subTest(ident=ident):
                s=execute(f"x = quantize {lhs} {rhs}",{"prec":9,"rounding":"half_up","Emin":-999,"Emax":999})["steps"][0]
                self.assertEqual((s["result"]["text"],s["raised"]), (out,raised))
