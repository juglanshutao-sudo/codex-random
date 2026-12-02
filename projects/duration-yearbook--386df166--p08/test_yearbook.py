"""Black-box integration checks and a hand-calculated interpolation fixture."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

from yearbook import duration

ROOT = Path(__file__).resolve().parent


def daily(year, fn):
    start = date(year-1, 10, 1)
    return [["A", "ft^3/s", (start + timedelta(days=i)).isoformat(), fn(i)]
            for i in range((date(year, 10, 1) - start).days)]


class Yearbook(unittest.TestCase):
    def invoke(self, rows, *flags):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "daily.csv"
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["station", "unit", "date", "flow"])
                writer.writerows(rows)
            return subprocess.run([sys.executable, str(ROOT / "yearbook.py"), str(path), *flags],
                                  capture_output=True, text=True)

    def test_hand_curve(self):
        q = [D("12"), D("8"), D("0")]
        self.assertEqual([duration(q, p) for p in map(D, ["0", "25", "37.5", "50", "75", "100"])],
                         [12, 12, 10, 8, 0, 0])

    def test_three_staircases(self):
        rows = daily(2017, lambda i: 0 if i < 182 else 100)
        rows += daily(2018, lambda i: 1 if i < 182 else 110)
        rows += daily(2019, lambda i: 5)
        result = self.invoke(reversed(rows), "--percent", "50")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        curve = report["curves"][0]
        self.assertEqual((D(curve["period"]), D(curve["typical"])), (5, 100))
        self.assertEqual(report["ledger"][0]["zero_days"], 182)

    def test_calendar_missing(self):
        rows = daily(2023, lambda i: 0) + daily(2024, lambda i: "NA" if i == 0 else 9)
        rows = [r for r in rows if r[2] != "2024-02-29"]
        result = self.invoke(rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["eligible_years"], [2023])
        self.assertEqual(data["ledger"][1]["valid_days"], 364)
        self.assertEqual(data["ledger"][1]["expected_days"], 366)
        reasons = [(g["from"], g["reason"]) for g in data["ledger"][1]["gaps"]]
        self.assertEqual(reasons, [("2023-10-01","NA"), ("2024-02-29","absent")])
        self.assertTrue(all(D(c["period"]) == 0 for c in data["curves"]))

    def test_whole_missing_year_and_no_eligible(self):
        rows = [["A", "m3/s", "2020-09-30", 0], ["A", "m3/s", "2021-10-01", 7]]
        result = self.invoke(rows)
        self.assertEqual(result.returncode, 3)
        data = json.loads(result.stdout)
        self.assertEqual(data["ledger"][1]["gaps"],
                         [{"from":"2020-10-01", "through":"2021-09-30","days":365,"reason":"absent"}])
        self.assertEqual(data["curves"], [])

    def test_duplicate_mixed_and_invalid(self):
        a = ["A", "m3/s", "2023-09-30", 0]
        for row, msg in [(a, "duplicate date"), (["A","cfs","2023-10-01",3],"mixed unit"),
                         (["B","m3/s","2023-10-01",3],"mixed station"),
                         (["A","m3/s","2023-10-01","NaN"],"finite")]:
            result = self.invoke([a,row])
            self.assertEqual(result.returncode, 2)
            self.assertIn(msg, result.stderr)

    def test_decimal_input_domain(self):
        for raw in ["1__0", "1e9999999", "0e-9999999", "1" * 25, "９"]:
            with self.subTest(raw=raw):
                result = self.invoke([["A", "ft^3/s", "2024-02-29", raw]])
                self.assertEqual(result.returncode, 2)
                self.assertIn("CSV line 2", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        result = self.invoke(daily(2024, lambda i: "1.2e1"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(D(json.loads(result.stdout)["curves"][0]["period"]), 12)

    def test_signed_and_threshold_ties(self):
        rows = daily(2023, lambda i: -1 if i < 183 else 0)
        rows += daily(2024, lambda i: 0 if i < 183 else 1)
        rejected = self.invoke(rows)
        self.assertEqual(rejected.returncode, 2)
        result = self.invoke(rows, "--signed", "--threshold=-2,0,1,2", "--percent", "0,100")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["flow_domain"], "signed")
        self.assertEqual([y["negative_days"] for y in data["ledger"]], [183, 0])
        self.assertEqual([D(c["period"]) for c in data["curves"]], [1, -1])
        low, zero, one, high = data["threshold_exceedance"]
        self.assertEqual([row["period"]["at_least_days"] for row in (low,zero,one,high)], [731,548,183,0])
        self.assertEqual(zero["period"]["equal_days"], 365)
        self.assertEqual(zero["period"]["percent"], "74.965800")
        self.assertEqual(zero["typical_percent"], "74.931507")
        self.assertEqual(zero["annual"]["2023"]["valid_days"], 365)
        self.assertEqual(zero["annual"]["2024"]["valid_days"], 366)

    def test_real_station(self):
        result = subprocess.run([sys.executable,str(ROOT / "yearbook.py"),str(ROOT / "examples/usgs-01491000.csv"),
                                 "--percent","0,10,50,90,100","--threshold","0,50,100"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["eligible_years"], [2021,2022,2023,2024])
        self.assertEqual(data["pooled_days"], 1461)
        self.assertEqual((D(data["curves"][2]["period"]),D(data["curves"][2]["typical"])),(D("90.6"),D("74.70")))
        self.assertEqual(data, json.loads((ROOT / "examples/yearbook.json").read_text()))


if __name__ == "__main__":
    unittest.main()
