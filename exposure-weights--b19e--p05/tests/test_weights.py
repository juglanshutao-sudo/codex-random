import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal as D
from astropy.io import fits
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from exposure_weights import inspect
from intervals import Coverage

BINS = BASE / "examples/rxte-bins.fits"
GTI = BASE / "examples/xte_test.evt.gz"


def table(path, columns, name, extra=None):
    hdu = fits.BinTableHDU.from_columns([fits.Column(name=n, format=f, unit=u, array=a)
                                         for n, f, u, a in columns], name=name)
    hdu.header.update(MJDREF=59000, TIMEUNIT="s", TIMESYS="TT", TREFPOS="GEOCENTER")
    hdu.header.update(extra or {})
    hdu.writeto(path)
    return path


class Weights(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.here = Path(self.tmp.name)

    def test_source_and_replay(self):
        r = inspect(BINS, GTI, "RATE", 2)
        self.assertEqual([x["good_s"] for x in r["rows"]], ["264", "300", "300", "300", "62"])
        self.assertEqual([x["counts"] for x in r["rows"]], [223,245,226,262,43])
        self.assertEqual(sum(D(x["good_s"]) for x in r["rows"]), D(1226))
        saved = json.loads((BASE/"examples/rxte-report.json").read_text())
        self.assertEqual(r["rows"], saved["rows"])

    def test_disk_count_units(self):
        g = table(self.here/"g", [("START","D","s",[0]), ("STOP","D","s",[2])], "GTI")
        for i, unit in enumerate((None, "count", "ct", "counts", "count/s", "mJy")):
            b = table(self.here/f"b{i}", [("START","D","s",[0]), ("STOP","D","s",[2]),
                      ("COUNTS","J",unit,[6])], "RATE")
            with self.subTest(unit=unit):
                if unit in ("count/s", "mJy"):
                    with self.assertRaisesRegex(ValueError, "COUNTS.*unit"):
                        inspect(b, g)
                else:
                    self.assertEqual(inspect(b,g)["rows"][0]["rate_count_s"], "3")

    def test_ambiguous_names(self):
        with self.assertRaisesRegex(ValueError, "2 matches"):
            inspect(BINS, GTI)

    def test_bad_scale(self):
        for key, value, message in [("TIMESYS", "TDB", "TIMESYS mismatch"),
                                    ("TIMESYS", "UTC", "leap-second"),
                                    ("CLOCKAPP", False, "CLOCKAPP mismatch"),
                                    ("TIMEREF", "GEOCENTRIC", "position mismatch")]:
            with self.subTest(key=key, value=value):
                p = self.here / (key+str(value)+".fits")
                with fits.open(BINS) as f:
                    f[1].header[key] = value
                    f.writeto(p)
                with self.assertRaisesRegex(ValueError, message):
                    inspect(p, GTI, 1, 2)

    def test_bounds_rates_and_null(self):
        b = table(self.here/"bins", [("TIME","J","ms",[0,2000,6000,9000]),
                  ("TIMEDEL","D","s",[2,4,3,2]),("COUNTS","D",None,[4,4,1,float('nan')])],
                  "RATE", {"TIMEPIXR":0})
        g = table(self.here/"gti", [("START","D","s",[3,1,1,14]),("STOP","D","s",[5,3,2,14])], "GTI")
        r = inspect(b, g)
        self.assertEqual([row["good_s"] for row in r["rows"]], ["1","3","0","0"])
        self.assertEqual(r["gti"]["union_intervals"],1)
        self.assertEqual(r["rows"][0]["rate_count_s"],"4")
        self.assertEqual(r["rows"][2]["flag"],"counts_without_exposure")
        self.assertIsNone(r["rows"][2]["rate_count_s"])
        self.assertIsNone(r["rows"][3]["counts"])

    def test_implicit_bins_empty_gti(self):
        b = table(self.here/"bins",[("COUNTS","J",None,[0,0,0])],"RATE",{"TIMEZERO":2,"TIMEDEL":4})
        g = table(self.here/"empty",[("START","J",None,[]),("STOP","J",None,[])],"GTI")
        r = inspect(b,g)
        self.assertEqual([r["start_s"] for r in r["rows"]],["0","4","8"])
        self.assertTrue(all(row["good_s"]=="0" and row["rate_count_s"] is None for row in r["rows"]))

    def test_gap_witness_partitions_every_bin(self):
        import random
        rng = random.Random(331)
        for _ in range(200):
            raw = [tuple(sorted(rng.sample(range(-20,21), 2))) for _ in range(rng.randrange(8))]
            cover = Coverage(raw)
            lo, hi = sorted(rng.sample(range(-24,26), 2))
            gaps = list(cover.gaps(lo, hi))
            missing = {x for x in range(lo,hi) if not any(a <= x < b for a,b in raw)}
            self.assertEqual(missing, {x for a,b in gaps for x in range(a,b)})
            self.assertEqual(sum(b-a for a,b in gaps) + cover.seconds(lo,hi), hi-lo)
        real = inspect(BINS, GTI, 1, 2, include_gaps=True)
        self.assertEqual([len(row["gaps_s"]) for row in real["rows"]], [1,0,0,0,1])

    def test_invalid_geometry(self):
        with self.assertRaisesRegex(ValueError,"ends before"):
            Coverage([(D(1),D(0))])
        with self.assertRaisesRegex(ValueError,"positive duration"):
            Coverage([]).seconds(D(1),D(1))

    def test_preserves_existing_report(self):
        output = self.here/"report.json"
        cmd = [sys.executable,str(BASE/"exposure_weights.py"),str(BINS),str(GTI),"--gti-hdu","2","--json","--output",str(output)]
        first = subprocess.run(cmd,capture_output=True)
        self.assertEqual(first.returncode,0, first.stderr)
        before = output.read_bytes()
        self.assertEqual(len(json.loads(before)["rows"]),5)
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        self.assertEqual(before,output.read_bytes())
        self.assertEqual(list(self.here.iterdir()),[output])


if __name__ == "__main__":
    unittest.main()
