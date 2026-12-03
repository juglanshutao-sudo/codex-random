"""Black-box regression checks. No network or third-party test runner."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZONE = ["--zone", "America/New_York"]
FALL = "data/fall-window.geojson"
ICE = "data/ice.geojson"
AFTER = "data/SYNTHETIC-after.geojson"
RANGE = ["--start", "2024-11-03T04:00:00Z", "--end", "2024-11-03T09:00:01Z"]


def run(*args, fail=False):
    result = subprocess.run([sys.executable, "gage.py", *args, *ZONE], cwd=ROOT,
                            text=True, capture_output=True)
    if fail:
        assert result.returncode == 2 and not result.stdout, result
        return result.stderr
    assert result.returncode == 0, result.stderr
    return list(csv.DictReader(io.StringIO(result.stdout)))


class Tests(unittest.TestCase):
    def test_folds_offsets_and_source(self):
        rows = run("ledger", FALL)
        self.assertEqual(len(rows), 21)
        self.assertEqual(len({r["utc"] for r in rows}), 21)
        repeated = [(r["local"][11:16], r["fold"]) for r in rows if r["local"][11:13] == "01"]
        self.assertEqual(repeated, [(f"01:{m:02d}", f) for f in ("0","1") for m in (0,15,30,45)])
        self.assertEqual((rows[4]["local"][-6:],rows[8]["local"][-6:]), ("-04:00","-05:00"))
        self.assertEqual(rows[-1]["sha256"], hashlib.sha256((ROOT / FALL).read_bytes()).hexdigest())
        self.assertEqual((rows[0]["value"],rows[-1]["value"],rows[-1]["source_row"]), ("2.83", "2.82", "21"))

    def test_qualifier_filters_and_csv_equivalence(self):
        for path in [ICE, "data/ice.csv"]:
            both = run("ledger", path, "--approval", "Approved", "--qualifier", "ICE", "--qualifier", "ESTIMATED")
            self.assertEqual([(r["value"],r["unit_of_measure"],r["qualifier"]) for r in both],
                             [("34.9","ft^3/s",'["ESTIMATED","ICE"]')])
            self.assertEqual(run("ledger", path, "--qualifier", "REVISED"), [])
        self.assertEqual(run("diff", FALL, "data/fall-window.csv"), [])
        self.assertEqual(run("diff", ICE, "data/ice.csv"), [])

    def test_diff_manifest(self):
        rows = run("diff", FALL, AFTER)
        expected = {"05:00":"value", "05:15":"precision_text", "05:30":"approval|qualifier",
                    "06:00":"refreshed", "06:30":"unit|method", "07:00":"removed",
                    "07:05":"added", "07:15":"removed"}
        self.assertEqual({r["utc"][11:16]:r["changes"] for r in rows},expected)
        self.assertEqual((rows[0]["before_value"],rows[0]["after_value"]),("2.83","2.84"))
        self.assertEqual((rows[0]["before_source_row"],rows[0]["after_source_row"]),("5","16"))
        self.assertEqual(next(r for r in run("diff", FALL, AFTER, "--show-unchanged") if r["utc"][11:16] == "06:15")["changes"],"unchanged")

    def test_full_days_and_partial_window(self):
        for name,start,end,slots,hours in [
            ("fall-day","2024-11-03T04:00:00Z","2024-11-04T05:00:00Z",100,25),
            ("spring-day","2024-03-10T05:00:00Z","2024-03-11T04:00:00Z",92,23)]:
            row, = run("coverage", f"data/{name}.geojson", "--minutes","15","--start",start,"--end",end)
            self.assertEqual(tuple(float(row[k]) for k in ("day_hours","window_slots","present","missing")), (hours,slots,slots,0))
        row, = run("coverage", FALL, "--minutes","15",*RANGE)
        self.assertEqual(tuple(row[k] for k in ("outside_window","present","missing")), ("79","21","0"))

    def test_off_grid_and_contiguous_gap(self):
        cmd = ["coverage", AFTER, "--minutes", "15", *RANGE]
        day, = run(*cmd)
        self.assertEqual((day["present"],day["missing"],day["off_grid"]), ("19","2","1"))
        gap, = run(*cmd,"--report","gaps")
        self.assertEqual((gap["first_missing_utc"][11:16],gap["last_missing_utc"][11:16],gap["slots"]),("07:00","07:15","2"))
        extra, = run(*cmd,"--report","off-grid")
        self.assertEqual((extra["utc"][11:16],extra["source_row"]),("07:05","1"))

    def test_malformed_duplicate_naive_and_truncated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.geojson"
            doc = json.loads((ROOT / ICE).read_text())
            row = doc["features"][0]
            for text in ["2024-11-03T01:00:00","2024-11-03T01:00:00.1234567Z","2024-11-03T01:00:00-00:00"]:
                row["properties"]["time"] = text
                path.write_text(json.dumps(doc))
                self.assertIn("offset-bearing",run("ledger",str(path),fail=True))
            row["properties"]["time"] = "2024-11-03T01:00:00-04:00"
            doc.update(features=[row,row],numberReturned=2)
            path.write_text(json.dumps(doc))
            self.assertIn("earlier row 1",run("diff",str(path),ICE,fail=True))
            doc["links"].append({"rel":"next","href":"example"})
            path.write_text(json.dumps(doc))
            self.assertIn("paginated",run("coverage",str(path),"--minutes","15",*RANGE,fail=True))
            self.assertIn("start < end",run("diff",ICE,ICE,"--end","2024-01-01T00:00:00Z",fail=True))

    def test_same_tick_different_series_and_null_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "two.geojson"
            doc = json.loads((ROOT / ICE).read_text())
            row = json.loads(json.dumps(doc["features"][0]))
            row["properties"].update(time_series_id="other",value=None)
            doc["features"].append(row)
            doc["numberReturned"] = 2
            path.write_text(json.dumps(doc))
            rows = run("coverage",str(path),"--minutes","15","--start","2024-01-20T12:15:00Z","--end","2024-01-20T12:30:00Z")
            self.assertEqual([(r["present"],r["missing"],r["null_values"]) for r in rows], [("1","0","0"),("1","0","1")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
