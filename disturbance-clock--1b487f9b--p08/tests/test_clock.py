import io
import unittest
from fractions import Fraction
from pathlib import Path

from clock import FormatError, audit, read_cfg, read_dat, render

ROOT = Path(__file__).resolve().parents[1]
CFG = (ROOT / "examples/switch.cfg").read_text()
DAT = (ROOT / "examples/switch.dat").read_text()


def check(cfg=CFG, dat=DAT, tol=None):
    c = read_cfg(io.StringIO(cfg))
    return audit(c, read_dat(io.StringIO(dat), c.channels), tol)


class ClockTests(unittest.TestCase):
    def test_switch(self):
        r = check()
        self.assertEqual([int(row["inferred_us"]) for row in r["rows"]], [0,1000,2000,3000,5000,7000,9000])
        self.assertEqual((r["first_excess"]["sample"], r["first_excess"]["residual_us"]), (5, "6"))
        self.assertEqual(r["first_excess"]["recorded_trigger_us"], "1006")
        self.assertEqual(r["flags"], {"residual_exceeds": 1})

    def test_dos_end_marker_forms(self):
        baseline=check()
        for data in [DAT.rstrip()+'\x1a', DAT+'\x1a\r\n', DAT+'\x1a\n\r\n']:
            self.assertEqual(check(dat=data),baseline)
        for data in [DAT+'\x1a\n8,0,0,0',DAT+'\x1aX', DAT+'\x1a\x1a']:
            with self.assertRaisesRegex(FormatError,'SUB'):
                check(dat=data)

    def test_all_boundary_witnesses_or_missing(self):
        dat = "1,0,0,1\n4,1500,0,1\n4,,0,1\n7,4500,0,1"
        boundary = check(dat=dat)['boundaries'][0]
        self.assertEqual([w['line'] for w in boundary['last_observations']],[2,3])
        self.assertEqual(boundary['last_observations'][0]['residual_us'],'0')
        self.assertEqual(boundary['last_observations'][1]['stamp_state'],'blank')
        self.assertEqual(boundary['next_observations'],[])

    def test_blanks_and_all_zeros(self):
        for dat, state in [("1,,1,1\n2,,1,1", "blank"), ("1,0,1,1\n2,0,1,1", "ambiguous_zero_column")]:
            with self.subTest(state=state):
                r = check(dat=dat)
                self.assertEqual(r["comparable"], 0)
                self.assertEqual(r["rows"][0]["stamp_state"], state)
                self.assertIsNone(r["rows"][1]["recorded_trigger_us"])
        self.assertEqual(check()["rows"][0]["recorded_us"], "0")

    def test_disorder(self):
        r = check(dat=(ROOT / "examples/disorder.dat").read_text())
        self.assertEqual(r["missing_ranges"], [[3, 3], [6, 7]])
        self.assertIn("sample_reversal", r["rows"][3]["flags"])
        self.assertEqual(r["rows"][3]["inferred_us"], "3000")
        self.assertIn("duplicate_sample", r["rows"][4]["flags"])
        self.assertIn("timestamp_reversal", r["rows"][4]["flags"])
        self.assertIsNone(r["rows"][-1]["inferred_us"])

    def test_undeclared_rate(self):
        r = check((ROOT / "examples/free.cfg").read_text(), (ROOT / "examples/free.dat").read_text())
        self.assertIsNone(r["rows"][0]["inferred_us"])
        self.assertIsNone(r["rows"][1]["recorded_us"])
        self.assertEqual(r["rows"][-1]["recorded_us"], "127/2")

    def test_half_tick(self):
        r = check(CFG.replace("1000,4", "8000,4"), "1,0,0,1\n2,63,0,1")
        self.assertEqual(r["rows"][1]["residual_us"], "1")
        self.assertIsNone(r["first_excess"])
        self.assertEqual(check(CFG.replace("1000,4","8000,4"), "2,63,0,1", Fraction(0))["first_excess"]["sample"], 2)

    def test_single_sample_first_segment(self):
        r = check(CFG.replace("1000,4", "1000,1"))
        self.assertEqual(r["rows"][1]["inferred_us"], "2000")

    def test_invalid(self):
        for cfg, dat in [(CFG.replace("500,7", "500,4"), DAT), (CFG.replace("ASCII", "BINARY"), DAT),
                         (CFG, "1,1,4"), (CFG, "0,1,0,1"), (CFG, "")]:
            with self.subTest(dat=dat, cfg=cfg), self.assertRaises(FormatError):
                check(cfg, dat)
        with self.assertRaises(FormatError):
            check(tol=Fraction(-1))

    def test_csv_keeps_row(self):
        buf = io.StringIO()
        render(check(), "csv", buf)
        self.assertIn("5,5,2,2503,recorded,5000,5006,6,1000,1006,residual_exceeds", buf.getvalue())
