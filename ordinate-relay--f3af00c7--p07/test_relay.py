import csv
import json
from pathlib import Path
from fractions import Fraction as F
import subprocess
import sys
import tempfile
import unittest

from ordinate_relay import Invalid, decode

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT/"examples/difdup.jdx").read_text()
RAW = [-4,-2,0,2,4,2,0,-2,-2,-2,8,18]


def table(body, count, *, first=0, last=None):
    header = SAMPLE.split("##XFACTOR=")[0] + "##XFACTOR=1\n##YFACTOR=1\n"
    return (header + f"##FIRSTX={first}\n##LASTX={count-1 if last is None else last}\n"
            f"##NPOINTS={count}\n##XYDATA=(X++(Y..Y))\n{body}\n##END=\n")


class RelayTests(unittest.TestCase):
    def invalid(self,text,code,line=None):
        with self.assertRaises(Invalid) as ctx:
            decode(text)
        self.assertEqual(ctx.exception.code,code)
        if line:
            self.assertEqual(ctx.exception.line,line)

    def test_equivalent_encodings(self):
        for mode in ("affn","pac","sqz","difdup"):
            with self.subTest(mode=mode):
                s = decode((ROOT/f"examples/{mode}.jdx").read_text())
                self.assertEqual([v for v,_ in s.samples], RAW)
                self.assertEqual([s.first + i*s.step for i in range(12)],list(range(4000,3977,-2)))
                self.assertEqual(s.yfactor,F(1,40))
                self.assertEqual(s.report["y_checks"],3 if mode == "difdup" else 0)
        report = decode(SAMPLE).report
        self.assertEqual([r["added"] for r in report["records"]], [5,5,2,0])
        self.assertEqual([r["raw_y_check"] for r in report["records"]], [None,"4","-2","18"])

    def test_corruption(self):
        self.invalid(SAMPLE.replace("1996D","1996E"),"Y_CHECK",17)
        self.invalid(SAMPLE.replace("1996D","1995D"),"X_CHECK",17)
        self.invalid(SAMPLE.replace("1989A8\n",""),"FINAL_CHECK",18)
        self.invalid(SAMPLE.replace("##NPOINTS=12","##NPOINTS=13").replace("DELTAX=-2","DELTAX=-2.00"),"DELTAX",13)
        self.invalid(table("0 A B",3),"COUNT_SHORT")
        self.invalid(table("0 A B C",2),"COUNT_OVER")
        self.invalid(SAMPLE.replace("##END=",""),"END")
        self.invalid(SAMPLE+SAMPLE,"MULTIBLOCK")
        self.invalid(table("0 A4.2",2),"DELIMITER")

    def test_mixed_last_mode(self):
        s = decode(table("0AKB\n3CJ\n4D",5))
        self.assertEqual([v for v,_ in s.samples],[1,3,2,3,4])
        self.assertEqual(s.report["y_checks"],1)

    def test_checkpoint_followed_by_dup(self):
        s = decode(table("0BJ\n1CU",4))
        self.assertEqual([v for v,_ in s.samples],[2,3,3,3])

    def test_missing_reset(self):
        s = decode(table("0A?C\n3?EJ\n5F",6))
        self.assertEqual([v for v,_ in s.samples],[1,None,3,None,5,6])
        self.assertEqual(s.report["missing"],2)
        self.invalid(table("0A?J",3),"MISSING_BASE")
        self.invalid(table("0?",1),"FIRST_Y")

    def test_long_dup(self):
        s = decode(table("0@jS2\n12a2",13))
        self.assertEqual([v for v,_ in s.samples],[-i for i in range(13)])
        self.invalid(table("0@jS99999999",5),"COUNT_OVER")

    def test_exponents_and_rounding(self):
        s = decode(table("0.0 +2.5E-01 -1E+00\n0.67E1\n1.00@","4",last=1))
        self.assertEqual([v for v,_ in s.samples],[F(1,4),-1,51,0])
        self.invalid(table("0.0 A\n0.5 B\n1 C",3).replace("0.5 B","1 B"),"X_CHECK")

    def test_explicit_calibration_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"source.jdx"
            out = Path(tmp)/"delivery"
            cmd = [sys.executable, str(ROOT/"ordinate_relay.py"), str(src), "--out", str(out)]
            for removed in (["##XFACTOR=2"], ["##YFACTOR=0.025"],
                            ["##XFACTOR=2", "##YFACTOR=0.025"]):
                with self.subTest(removed=removed):
                    text = SAMPLE.replace("##FIRSTY=-0.1\n", "")
                    for record in removed:
                        text = text.replace(record + "\n", "")
                    src.write_text(text)
                    failure = subprocess.run(cmd, capture_output=True, text=True)
                    self.assertEqual(failure.returncode, 2)
                    self.assertEqual(json.loads(failure.stderr)["code"], "MISSING_FACTOR")
                    self.assertFalse(out.exists())
            src.write_text(SAMPLE)
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads((out/"checks.json").read_text())
            self.assertEqual(report["factor_sources"], {
                "XFACTOR": {"text": "2", "line": 8},
                "YFACTOR": {"text": "0.025", "line": 9},
            })

    def test_cli_publish_and_recover(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"delivered"
            cmd = [sys.executable,str(ROOT/"ordinate_relay.py")]
            def run(name):
                return subprocess.run(cmd+[str(ROOT/"examples"/name),"--out",str(out)],capture_output=True,text=True)
            fail = run("bad-relay.jdx")
            self.assertEqual(fail.returncode,2)
            self.assertEqual(json.loads(fail.stderr)["line"],17)
            self.assertFalse(out.exists())
            result = run("difdup.jdx")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((out/"checks.json").read_text()),json.loads(result.stdout))
            with (out/"spectrum.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([F(r["y [ABSORBANCE]"]) for r in rows],[F(y,40) for y in RAW])
            self.assertEqual([int(r["source_line"]) for r in rows],[16]*5+[17]*5+[18]*2)
            self.assertEqual(run("affn.jdx").returncode,1)
            self.assertEqual(json.loads((out/"checks.json").read_text())["y_checks"],3)


if __name__ == "__main__":
    unittest.main()
