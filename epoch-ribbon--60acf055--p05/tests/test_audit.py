from datetime import datetime, timedelta
import csv
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from epoch_ribbon import audit
from rinex import FileData, Frame, InputError, TICKS, iso, iso_parse, parse, read_records

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/training.rnx"
CEDA = next((ROOT / "examples").glob("*.gz"))
START = "2026-12-01T00:00:00"
END = "2026-12-01T00:00:10"
PLAN = ["--start", START, "--end", END, "--tolerance", "0.002"]
HEADER = DEMO.read_bytes().split(b"END OF HEADER")[0] + b"END OF HEADER\n"


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "epoch_ribbon.py"), *map(str, args)],
                          text=True, capture_output=True, cwd=ROOT)


class FrameTest(unittest.TestCase):
    def test_special_flags_and_packed_count(self):
        payload = ("G01  20000000.000\n" * 100).encode()
        e = b"> 2026 12 01 00 00  0.0000000"
        blank = b">" + b" " * 28
        stream = (HEADER + blank + b"  2  0\n" + blank + b"  3  1\n" + b"TRAINING".ljust(60) + b"MARKER NAME\n"
                  + e + b"  5  0\n" + e + b"  0100\n" + payload + e + b"  6  1\nG11\n")
        self.assertEqual([(f.flag, f.count) for f in read_records(BytesIO(stream)).frames],
                         [(2, 0), (3, 1), (5, 0), (0, 100), (6, 1)])

    def test_site_occupations_cannot_be_silently_merged(self):
        epoch = b"> 2026 12 01 00 00  1.0000000  0  1\nG01  21000000.000\n"
        for flag in ("3", "4"):
            event = (">" + " " * 30 + flag + "  1\n").encode()
            with self.assertRaisesRegex(InputError, "TRAINING.*SECOND-STATION.*split"):
                read_records(BytesIO(HEADER + epoch + event + b"SECOND-STATION".ljust(60) + b"MARKER NAME\n"))
        event = b">" + b" " * 30 + b"3  1\n"
        result = read_records(BytesIO(HEADER + epoch + event + b"TRAINING".ljust(60) + b"MARKER NAME\n"))
        self.assertIn("TRAINING", result.notices[0])
        with self.assertRaisesRegex(InputError, "MARKER NAME"):
            read_records(BytesIO(HEADER + epoch + event + b"note".ljust(60) + b"COMMENT\n"))

    def test_failures(self):
        baseline = DEMO.read_bytes()
        cases = [baseline.replace(b"END OF HEADER", b"END OF SAMPLE"),
                 baseline.replace(b"3.05", b"2.11", 1),
                 baseline.replace(b"OBSERVATION DATA", b"NAVIGATION DATA ", 1),
                 baseline.rsplit(b"G01", 1)[0], baseline.replace(b"G01", b"AAA"),
                 baseline.replace(b"  1  1\nG01", b"  7  1\nG01"),
                 baseline.replace(b"4.4500000", b"9.XXX0000"),
                 baseline.replace(b"4  1\nAntenna", b"4  8\nAntenna")]
        for body in cases:
            with self.subTest(tail=body[-40:]), self.assertRaises(InputError):
                read_records(BytesIO(body))

    def test_real_fixture_and_independent_whole_day_oracle(self):
        info = parse(CEDA)
        with gzip.open(CEDA, "rt") as f:
            epochs = [datetime.strptime(" ".join(line.split()[1:7]).split(".")[0], "%Y %m %d %H %M %S")
                      for line in f if line.startswith(">")]
        midnight = datetime(2018, 7, 29)
        expected = [midnight + timedelta(seconds=n*15) for n in range(5760)]
        in_file = set(epochs)
        missing = [t.isoformat() for t in expected if t not in in_file]
        s, runs, _ = audit(info, start=expected[0].isoformat(), end=expected[-1].isoformat())
        expanded = []
        for status, _, a, b, count, _ in runs:
            if status == "missing":
                t = datetime.fromisoformat(a)
                expanded += [(t + timedelta(seconds=15*i)).isoformat() for i in range(count)]
                self.assertEqual(expanded[-1], b)
        self.assertEqual(expanded, missing)
        self.assertEqual((info.marker, info.version, info.scale), ("ceda", "3.03", "GPS"))
        self.assertEqual((s["covered_slots"], s["missing_slots"], s["missing_runs"]), (4675, 1085, 815))
        self.assertEqual(s["first_observation"], "2018-07-29T00:00:15")
        self.assertEqual(s["last_observation"], "2018-07-29T23:59:45")
        self.assertEqual(s["notices"], [])
        self.assertEqual(hashlib.sha256(CEDA.read_bytes()).hexdigest(),
                         "781d445832492015533e3b7aaac435568d80da26f38b3528fb1a07f2a451556b")


class ScheduleTest(unittest.TestCase):
    def test_planned_hand_count(self):
        s, runs, issues = audit(parse(DEMO), tolerance="0.002", start=START, end=END)
        self.assertEqual((s["covered_slots"], s["expected_slots"]), (4, 11))
        self.assertEqual([(r[1],r[4]) for r in runs if r[0]=="missing"],
                         [("leading",1),("interior",3),("interior",1),("trailing",2)])
        self.assertEqual(s["counts"], dict(event=2,power_failure=1,empty_epoch=1,out_of_order=1,
                                          repeat_time=1,duplicate_slot=3,off_grid=1,outside_window=1))
        dup = [a for a in issues if a[0] == "duplicate_slot"]
        self.assertEqual([a[-2:] for a in dup], [("0.002",17),("0.001",28),("-0.0005",32)])

    def test_observed_has_no_implied_edges(self):
        s, _, _ = audit(parse(DEMO), tolerance="0.002")
        self.assertEqual((s["mode"],s["window_start"],s["window_end"]), ("observed_span",
                         "2026-12-01T00:00:01","2026-12-01T00:00:12"))

    def test_absent_observations_and_non_aligned_window(self):
        empty = read_records(BytesIO(HEADER))
        with self.assertRaises(InputError):
            audit(empty)
        s, runs, _ = audit(empty, interval="3", start=START, end=END)
        self.assertEqual(s["expected_slots"], 4)
        self.assertEqual(runs[0][1:5], ("whole", START, "2026-12-01T00:00:09", 4))

    def test_tolerance_edges_and_100ns(self):
        base = iso_parse(START,"GPS")
        info = FileData("3.05","G",scale="GPS",interval=10)
        info.frames = [Frame(i,base+x,0,1) for i,x in enumerate([-1,1,2,5,10,19,21],1)]
        s, _, a = audit(info, tolerance="0.0000001", start=START, end=START+".0000020")
        self.assertEqual((s["expected_slots"],s["covered_slots"],s["counts"]["duplicate_slot"],
                          s["counts"]["off_grid"]),(3,3,2,2))
        self.assertEqual([i[-2] for i in a if i[0]=="off_grid"], ["0.0000002","0.0000005"])
        info.frames = [Frame(1,base,0,1),Frame(2,base+19,0,1)]
        s, _, _ = audit(info,tolerance="0.0000001")
        self.assertEqual((s["covered_slots"],s["expected_slots"]), (2,3))

    def test_body_cadence_remains_independent_from_grid_and_header(self):
        base = iso_parse(START, "GPS")
        info = FileData("3.05", "G", scale="GPS", interval=TICKS)
        # Raw file order includes a duplicate and an inversion; times cover 0..12.
        raw = [0, 2, 2, 6, 4, 8, 10, 12]
        info.frames = [Frame(i, base + t*TICKS, 0, 1) for i,t in enumerate(raw, 1)]
        s, _, _ = audit(info, start=START, end=END)
        c = s["file_cadence"]
        self.assertEqual((c["distinct_times"], c["pair_count"], c["unique_mode_seconds"]), (7,6,"2"))
        self.assertEqual(c["most_common"][0], {"seconds":"2", "pairs":6, "example_lines":[1,2]})
        self.assertEqual(c["exact_selected_interval_pairs"], 0)
        self.assertTrue(any("observed spacing" in n for n in s["notices"]))
        self.assertEqual((s["covered_slots"],s["expected_slots"]), (6,11))
        info.frames = [Frame(i,base+t*TICKS,0,1) for i,t in enumerate([0,1,3],1)]
        c = audit(info)[0]["file_cadence"]
        self.assertIsNone(c["unique_mode_seconds"])
        self.assertEqual(c["tied_modes"], 2)

    def test_sparse_billion_slot_window(self):
        empty = read_records(BytesIO(HEADER))
        s, runs, _ = audit(empty,interval="0.0000001",start=START,end="2026-12-01T00:02:00")
        self.assertEqual((s["missing_slots"],len(runs)), (1200000001,1))

    def test_arguments_and_leap_second(self):
        for kw in [dict(interval="0"),dict(tolerance="0.5"),dict(start=START),dict(interval="nan"),
                   dict(interval="99e100"),dict(tolerance="0.00000001"),dict(start=END,end=START)]:
            with self.subTest(kw=kw), self.assertRaises(InputError):
                audit(parse(DEMO), **kw)
        names=["2016-12-31T23:59:59","2016-12-31T23:59:60","2017-01-01T00:00:00"]
        times=[iso_parse(n,"GLO") for n in names]
        self.assertEqual(times, [times[0],times[0]+TICKS,times[0]+2*TICKS])
        self.assertEqual([iso(t,"GLO") for t in times],names)
        for n,scale in [(names[1],"GPS"),("2017-01-01T23:59:60","GLO")]:
            with self.assertRaises(InputError):
                iso_parse(n,scale)


class WorkflowTest(unittest.TestCase):
    def test_export_reopen_preserve_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/"reports"
            before=DEMO.read_bytes()
            result=cli(DEMO,*PLAN,"--out",report)
            self.assertEqual(result.returncode,0,result.stderr)
            with (report/"gaps.csv").open() as f:
                self.assertEqual(sum(int(r["slot_count"]) for r in csv.DictReader(f)),7)
            original=(report/"summary.json").read_bytes()
            self.assertEqual(json.loads(original)["sha256_uncompressed"],hashlib.sha256(before).hexdigest())
            for dest in [report,DEMO]:
                result=cli(DEMO,*PLAN,"--out",dest)
                self.assertEqual(result.returncode,2)
                self.assertIn("already exists", result.stderr)
            self.assertEqual(DEMO.read_bytes(),before)
            self.assertEqual((report/"summary.json").read_bytes(),original)

    def test_truncated_gzip_has_no_partial_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken=Path(tmp)/"broken.gz"
            broken.write_bytes(CEDA.read_bytes()[:-8])
            result=cli(broken,"--out",Path(tmp)/"out")
            self.assertEqual(result.returncode,2)
            self.assertNotIn("Traceback",result.stderr)
            self.assertFalse((Path(tmp)/"out").exists())


if __name__ == "__main__":
    unittest.main()
