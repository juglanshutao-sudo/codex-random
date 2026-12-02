"""Offline acceptance tests. Run with python -B verify.py."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import desk

HERE = Path(__file__).resolve().parent
REAL = HERE / "samples/yr4.obs80"


def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def rec(date="2024 12 31.999999", ra="23 59 59.900", dec="-00 00 00.00", stn="W68", mode="C"):
    row = bytearray(REAL.read_bytes().splitlines()[4])
    for start, width, text in [(14,1,mode),(15,17,date),(32,12,ra),(44,12,dec),(77,3,stn)]:
        row[start:start+width] = text.ljust(width).encode("ascii")
    return bytes(row)


class TestDesk(unittest.TestCase):
    def test_real_discovery_and_offsets(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"batch"
            desk.report(REAL,out,8)
            obs, tracks = rows(out/"observations.csv"), rows(out/"tracks.csv")
            self.assertEqual(len(obs),17)
            self.assertEqual([int(t["records"]) for t in tracks],[4,2,4,3,4])
            actual = REAL.read_bytes().splitlines()[4].decode()
            discovered = obs[4]
            self.assertEqual(discovered["raw"],actual)
            self.assertEqual(discovered["discovery"],"*")
            self.assertEqual(discovered["utc"],"2024-12-27T05:42:49.507200Z")
            self.assertAlmostEqual(float(discovered["ra_deg"]),134.1707, places=9)
            self.assertAlmostEqual(float(discovered["dec_deg"]), -(16/60+11.93/3600),places=9)
            self.assertEqual(rows(out/"rejected.csv"),[])
            self.assertEqual(json.loads((out/"manifest.json").read_text())["sha256"],"ede2f8edc15ab6a9da4a71a10ac224936dca1a9dd2e355300c76335cbf11639f")

    def test_midnight_wrap_duplicate_conflict_and_gap(self):
        a=rec()
        b=rec(date="2025 01 01.000001",ra="00 00 00.100")
        c=rec(date="2025 01 02.000001")
        with TemporaryDirectory() as tmp:
            src,out=Path(tmp)/"test.obs",Path(tmp)/"out"
            src.write_bytes(b"\r\n".join([b"COD W68",b,a,a,c,b"short"])+b"\r\n")
            result=subprocess.run([sys.executable,"-B",HERE/"desk.py",src,out],capture_output=True)
            self.assertEqual(result.returncode,1)
            tr=rows(out/"tracks.csv")
            self.assertEqual(len(tr),2)
            self.assertEqual(tr[0]["quality"],"duplicate_position")
            self.assertEqual(tr[0]["span_seconds"],"0.172800")
            self.assertAlmostEqual(float(tr[0]["path_arcsec"]),3.0)
            self.assertEqual(tr[1]["quality"],"single_epoch")
            self.assertEqual(rows(out/"rejected.csv")[0]["line"],"6")
            obs=rows(out/"observations.csv")
            self.assertEqual(obs[0]["line"],"2")
            self.assertEqual(obs[0]["dec_deg"],"-0.0000000000")
            changed=rec(ra="12 00 00.000")
            src.write_bytes(b"\n".join([a,changed,b]))
            desk.report(src,Path(tmp)/"conflict",8)
            first=rows(Path(tmp)/"conflict"/"tracks.csv")[0]
            self.assertEqual((first["quality"],first["mean_rate_arcsec_hour"]),("conflicting_epoch",""))
            again=subprocess.run([sys.executable,"-B",HERE/"desk.py",src,out],capture_output=True)
            self.assertEqual(again.returncode,2)
            self.assertEqual(rows(out/"rejected.csv")[0]["line"],"6")

    def test_poles_ignore_longitude_only_for_position_equality(self):
        for sign in ("+", "-"):
            with self.subTest(sign=sign), TemporaryDirectory() as tmp:
                a=rec(dec=sign+"90 00 00.00",ra="00 00 00.000")
                b=rec(dec=sign+"90 00 00.00",ra="12 00 00.000")
                c=rec(date="2025 01 01.000001",dec=sign+"89 59 59.00")
                src,out=Path(tmp)/"pole",Path(tmp)/"out"
                src.write_bytes(b"\n".join((a,b,c)))
                desk.report(src,out,8)
                track=rows(out/"tracks.csv")[0]
                self.assertEqual((track["duplicate_positions"],track["conflict_epochs"]),("1","0"))
                self.assertEqual(float(track["path_arcsec"]),1)
                self.assertNotEqual(*(r["ra_deg"] for r in rows(out/"observations.csv")[:2]))

    def test_partial_track_retains_unambiguous_intervals(self):
        with TemporaryDirectory() as tmp:
            src,out=Path(tmp)/"conflicts.obs",Path(tmp)/"out"
            src.write_bytes(b"\n".join((
                rec(date="2024 01 01.10000",ra="00 00 00.000"),
                rec(date="2024 01 01.11000",ra="00 00 01.000"),
                rec(date="2024 01 01.12000",ra="00 00 02.000"),
                rec(date="2024 01 01.12000",ra="00 00 03.000"))))
            desk.report(src,out,8)
            intervals=rows(out/"intervals.csv")
            self.assertEqual([r["quality"] for r in intervals],["ok","conflicting_endpoint"])
            self.assertEqual(intervals[0]["separation_arcsec"],"15.000000")
            self.assertEqual(intervals[1]["end_lines"],"3 4")
            self.assertEqual(intervals[1]["rate_arcsec_hour"],"")
            self.assertEqual(rows(out/"tracks.csv")[0]["path_arcsec"],"")

    def test_strict_negative_controls(self):
        bad = [b"bad",rec(mode="S"),rec(mode="s"),rec(ra="24 00 00.000"),
               rec(dec="+90 00 00.01"),rec(dec="-00 60 00.0"),rec(stn="1 2"),
               rec(date="2023 02 29.010000"),rec()[:40]+b"\t"+rec()[41:]]
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                desk.parse(raw,1)
        self.assertEqual(desk.parse(rec(dec="+90 00 00.00"),1).dec,90)

if __name__ == "__main__":
    unittest.main(verbosity=2)
