import csv
import json
import tempfile
import unittest
from pathlib import Path

from folio import run

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def read(self, name="relay", lo="-5", hi="5", basis="auto", dat=None, out="result"):
        dest = self.root / out
        run(EXAMPLES/f"{name}.cfg", dat or EXAMPLES/f"{name}.dat", lo, hi, basis, dest)
        with (dest/"waveform.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        return rows, json.loads((dest/"window.json").read_text())

    def altered(self, before, after, name="relay"):
        path = self.root / "edited.dat"
        original = (EXAMPLES/f"{name}.dat").read_text()
        self.assertIn(before, original)
        path.write_text(original.replace(before, after))
        return path

    def test_row_oracle(self):
        rows, meta = self.read()
        self.assertEqual(meta["trigger_offset_ms"], "2.25")
        # Numeric oracle from hand-reducing all six samples; crossed midnight.
        self.assertEqual([r["recorded_ms"] for r in rows], ["-2.25","-1.25","-0.248","0.252","0.75","1.25"])
        self.assertEqual([r["nominal_ms"] for r in rows], ["-2.25","-1.25","-0.25","0.25","0.75","1.25"])
        self.assertEqual([(r["A1"],r["A2"],r["D1"],r["D2"]) for r in rows],
            [("0","1","0","1"),("1","1.02","0","1"),("4","1","0","1"),("6","0.9","1","1"),
             ("2","0.6","1","0"),("-1","0.3","0","0")])
        self.assertEqual(meta["analog"][1]["unit"], "kV")
        self.assertIsNone(meta["predecessor"])
        self.assertEqual([e["sample"] for e in meta["edges"]],[4,5,6])

    def test_window_basis_and_edge_before_window(self):
        recorded, _ = self.read(lo=".25",hi=".25",basis="recorded")
        nominal, meta = self.read(lo=".25",hi=".25",basis="nominal",out="other")
        self.assertEqual(recorded, [])
        self.assertEqual([r["sample"] for r in nominal], ["4"])
        self.assertEqual(meta["predecessor"]["states"], {"D1":0, "D2":1})
        self.assertEqual((meta["edges"][0]["before"],meta["edges"][0]["after"]), (0,1))

    def test_irregular_and_missing_analog(self):
        rows, meta = self.read("irregular", "-.05", ".2")
        self.assertEqual([(r["sample"], r["time_ms_exact"], r["A1"]) for r in rows],
                         [("3","-1/20","1.2"), ("4","1/5","")])
        self.assertEqual(meta["edges"][0]["from_sample"],2)
        self.assertIn("no sampling rate",meta["unavailable_reason"]["nominal"])
        with self.assertRaisesRegex(ValueError, "unavailable nominal"):
            self.read("irregular",basis="nominal",out="bad")

    def test_corrupt_recorded_and_recovery(self):
        dat = self.altered("3,1001,", "3,499,")
        with self.assertRaisesRegex(ValueError, "non-increasing"):
            self.read(basis="recorded",dat=dat)
        self.assertFalse((self.root/"result").exists())
        rows, meta = self.read(dat=dat)
        self.assertEqual(meta["chosen_basis"],"nominal")
        self.assertTrue(all(not r["recorded_ms"] for r in rows))

    def test_missing_timestamp(self):
        dat = self.altered("3,1001,", "3,,")
        _, meta = self.read(dat=dat)
        self.assertIn("missing DAT timestamp at sample 3",meta["unavailable_reason"]["recorded"])
        dat = self.altered("3,1900,", "3,,","irregular")
        with self.assertRaisesRegex(ValueError,"axes:"):
            self.read("irregular",dat=dat,out="bad")

    def test_malformed_width_and_length(self):
        dat = self.altered("6,1750,4,-10,0,0", "6,1750,4,-10,0")
        with self.assertRaisesRegex(ValueError,"expected 6 fields"):
            self.read(dat=dat)
        dat = self.altered("6,1750,4,-10,0,0", "")
        with self.assertRaisesRegex(ValueError,"DAT contains 5"):
            self.read(dat=dat)

    def test_preserved_export(self):
        self.read()
        old = (self.root/"result"/"window.json").read_bytes()
        with self.assertRaisesRegex(ValueError,"output exists"):
            self.read(lo="0",hi="0")
        self.assertEqual((self.root/"result"/"window.json").read_bytes(), old)

    def test_upstream_pair(self):
        name = "comtrade-jl/1999-ascii-pq"
        rows, meta = self.read(name, "0", "0")
        self.assertEqual(meta["chosen_basis"], "nominal")
        self.assertIn("negative",meta["unavailable_reason"]["recorded"])
        self.assertEqual((len(rows),rows[0]["sample"]), (1,"1"))
        self.assertAlmostEqual(float(rows[0]["A1"]),101.0614,places=2)
