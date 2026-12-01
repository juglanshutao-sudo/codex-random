import io
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tariff_fold import calculate, load_tariff

HERE = Path(__file__).resolve().parent
EX = HERE / "examples"
HEADER = "interval_start,interval_end,consumption\n"


def tariff():
    return load_tariff(json.loads((EX / "tariff.json").read_text()))


def run(rows):
    return calculate(tariff(), io.StringIO(HEADER + rows))


class TariffTests(unittest.TestCase):
    def test_uk_fold_prices_two_occurrences(self):
        r = calculate(tariff(), (EX / "fold.csv").read_text().splitlines())
        self.assertEqual(r["totals"]["modeled_charge"], "7/10")
        rows = r["segments"]
        self.assertEqual(sum(Fraction(s["kwh"]) for s in rows), 2)
        self.assertEqual([s["start_fold"] for s in rows if s["band"] == "clock-window"], [0, 1])
        self.assertEqual([s["elapsed_seconds"] for s in rows], [900, 1800, 900, 900, 1800, 900])

    def test_spring_sample_uses_90_physical_minutes(self):
        r = calculate(tariff(), (EX / "march.csv").read_text().splitlines())
        self.assertEqual(r["totals"]["elapsed_seconds"], 5400)
        self.assertEqual(r["totals"]["input_kwh"], "41/200")
        self.assertEqual(r["totals"]["modeled_charge"], "41/1000")

    def test_midnight_and_non_whole_minute_readings(self):
        r = run("2023-10-27T15:59:59+01:00,2023-10-27T16:00:02+01:00,1\n")
        self.assertEqual([s["kwh"] for s in r["segments"]], ["1/3", "2/3"])
        self.assertEqual(r["totals"]["modeled_charge"], "3/10")

    def test_subminute_end_of_chicago_1883_fold(self):
        model = json.loads((EX / "tariff.json").read_text())
        model["zone"] = "America/Chicago"
        rows = HEADER + "1883-11-18T18:09:00Z,1883-11-18T18:10:00Z,1\n"
        parts = calculate(load_tariff(model), io.StringIO(rows))["segments"]
        self.assertEqual([(s["start_fold"], s["elapsed_seconds"], s["kwh"]) for s in parts],
                         [(1, 24, "2/5"), (0, 36, "3/5")])

    def test_rejects_duplicate_or_naive(self):
        row = "2023-01-01T00:00Z,2023-01-01T01:00Z,0.2\n"
        with self.assertRaisesRegex(ValueError, "overlap"):
            run(row + row)
        with self.assertRaisesRegex(ValueError, "offset"):
            run(row.replace("00:00Z", "00:00"))

    def test_cli_destination_survives_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder, "bad.csv")
            bad.write_text(HEADER + "2023-01-01T00:00Z,2023-01-01T01:00Z,-3\n")
            out = Path(folder, "bill.json")
            out.write_text("existing")
            p = subprocess.run([sys.executable, HERE / "tariff_fold.py", EX / "tariff.json", bad,
                                "--output", out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn("negative", p.stderr)
            self.assertEqual(out.read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
