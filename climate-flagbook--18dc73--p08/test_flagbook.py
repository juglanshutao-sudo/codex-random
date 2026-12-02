"""Black-box tests. Run with python3 -B -m unittest -v."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples/state-college.dly"


def record(month="200002", element="PRCP", edits=None, days=29):
    slots = ["    0  0"] * days + ["-9999   "] * (31 - days)
    for day, value in (edits or {}).items():
        slots[day - 1] = value
    return "USC00368449" + month + element + "".join(slots)


class FlagbookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.output = self.work / "export"

    def invoke(self, source, *options):
        return subprocess.run(
            [sys.executable, str(ROOT / "flagbook.py"), str(source), "--out", str(self.output), *options],
            capture_output=True, text=True, check=False,
        )

    def source(self, *rows):
        path = self.work / "input.dly"
        path.write_text("\n".join(rows) + "\n", encoding="ascii")
        return path

    def read(self, name):
        with (self.output / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_real_station(self):
        source = json.loads((ROOT / "examples/source.json").read_text())
        self.assertEqual(hashlib.sha256(SAMPLE.read_bytes()).hexdigest(), source["sample_sha256"])
        run = self.invoke(SAMPLE)
        self.assertEqual(run.returncode, 0, run.stderr)
        daily = self.read("daily")
        self.assertEqual(len(daily), 148)
        monthly = {(r["month"], r["element"], r["policy"]): r for r in self.read("monthly")}
        self.assertEqual(len(monthly), 10)
        wet = monthly["1984-02", "PRCP", "screened"]
        self.assertEqual(wet["presumed_zero_days_used"],"8")
        self.assertEqual((wet["days_used"], wet["trace_days_used"], wet["complete_month_value"]), ("29","6","127.1"))
        incomplete = monthly["1887-03", "PRCP", "screened"]
        self.assertEqual((incomplete["observed_stat"], incomplete["complete_month_value"]), ("27.5",""))
        self.assertEqual((incomplete["days_used"], incomplete["calendar_days"]), ("30", "31"))
        temp = monthly["1887-11", "TMAX", "screened"]
        self.assertAlmostEqual(float(temp["observed_stat"]), 221.1/29, places=3)
        self.assertEqual(temp["status"], "partial")
        self.assertEqual(monthly["1887-11", "TMAX", "all"]["complete_month_value"], "8.0733")
        flagged = next(r for r in self.read("excluded") if r["date"] == "1887-11-29")
        self.assertEqual((flagged["reason"],flagged["qflag"],flagged["sflag"],flagged["value"],flagged["source_line"]),
                         ("quality","Z","Z","21.1","2"))
        leap_min = next(r for r in daily if r["date"]=="1984-02-29" and r["element"]=="TMIN")
        self.assertEqual(leap_min["unit"], "degC")

    def test_trace_flag_and_sentinel_are_distinct(self):
        src = self.source(record(edits={1:"    0T a", 2:"-9999   ", 3:" 1000 O0"}))
        run = self.invoke(src, "--element", "PRCP")
        self.assertEqual(run.returncode, 0, run.stderr)
        daily = self.read("daily")
        self.assertEqual((daily[0]["state"], daily[0]["sflag"], daily[3]["state"]), ("trace","a","recorded"))
        self.assertEqual((daily[1]["state"], daily[1]["value"], daily[1]["raw_value"]), ("missing","","-9999"))
        monthly = {r["policy"]: r for r in self.read("monthly")}
        self.assertEqual((monthly["all"]["observed_stat"],monthly["screened"]["observed_stat"]), ("100.0","0.0"))
        self.assertEqual((monthly["screened"]["days_used"],monthly["screened"]["coverage_pct"]), ("27","93.10"))
        self.assertEqual({r["complete_month_value"] for r in monthly.values()}, {""})
        self.assertEqual([(r["date"],r["reason"]) for r in self.read("excluded")],
                         [("2000-02-02","missing"),("2000-02-03","quality")])

    def test_presumed_zero_vs_precipitation_signals(self):
        src = self.source(record(edits={1:"    0P 0", 2:"    0H 0", 3:"    0I 0", 4:"    0PO0",
                                        5:"-9999H 0", 6:"    0T 0"}))
        run = self.invoke(src)
        self.assertEqual(run.returncode, 0, run.stderr)
        states = [r["state"] for r in self.read("daily")[:7]]
        self.assertEqual(states, ["presumed_zero","zero_with_precip_signal","no_precip_report",
                                  "presumed_zero","missing","trace","recorded"])
        self.assertEqual([r["presumed_zero_days_used"] for r in self.read("monthly")], ["2","1"])

    def test_all_missing_and_filter(self):
        empty = record("190002","TMIN",days=0)
        src = self.source(empty,record("190002","PRCP",days=28))
        run = self.invoke(src,"--element","TMIN")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(len(self.read("daily")),28)
        self.assertEqual(len(self.read("excluded")),28)
        for row in self.read("monthly"):
            self.assertEqual((row["days_used"],row["status"],row["observed_stat"],row["complete_month_value"]),
                             ("0","empty","",""))

    def test_invalid_inputs_preserve_destination(self):
        good = record()
        for case, rows in {
            "short": [good,good[:-1]],
            "duplicate": [good,good],
            "padding": [record(edits={30:"   42  0"})],
            "calendar": [record("200013")],
            "header": [record("000001",days=31)],
            "bad_value": [record(edits={2:"   _1  0"})],
            "station": [good,"XXX00000000"+record("200003",days=31)[11:]],
            "unselected": [record(element="SNOW")],
        }.items():
            with self.subTest(case=case):
                run = self.invoke(self.source(*rows))
                self.assertNotEqual(run.returncode,0)
                self.assertFalse(self.output.exists())
                self.assertNotIn("Traceback", run.stderr)
        run = self.invoke(self.source(good))
        self.assertEqual(run.returncode, 0, run.stderr)
        first = (self.output / "monthly.csv").read_bytes()
        retry = self.invoke(SAMPLE)
        self.assertNotEqual(retry.returncode,0)
        self.assertEqual((self.output / "monthly.csv").read_bytes(),first)


if __name__ == "__main__":
    unittest.main()
