"""End-to-end tests for exported files and refusal paths, with no network calls."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAMP = "2026-09-01T01:00:00Z"


def table(path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "in"
        shutil.copytree(ROOT / "examples", self.data)
        self.config = self.data / "site.json"
        self.dest = self.root / "out"
        self.settings = json.loads(self.config.read_text())

    def invoke(self, ok=True, verify=False):
        proc = subprocess.run([sys.executable, "-B", str(ROOT / "wellhead.py"), str(self.config),
                               "--verify" if verify else "--out", str(self.dest)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc

    def save_settings(self):
        self.config.write_text(json.dumps(self.settings), encoding="utf-8")

    def series(self, filename, records):
        header = ["logged", "absolute_kpa"] if filename == "well.csv" else ["clock", "station_hpa"]
        with (self.data / filename).open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(header)
            writer.writerows(records)

    def test_known_head_and_provenance(self):
        before = {p: p.read_bytes() for p in self.data.iterdir() if p.is_file()}
        self.invoke()
        rows = table(self.dest / "heads.csv")
        self.assertEqual([int(r["water_record"]) for r in rows], list(range(1, 14)))
        self.assertEqual([r["status"] for r in rows],
                         ["exact", "interpolated", "exact", "air_invalid_pressure", "exact",
                          "air_conflict", "gap_too_wide", "exact", "outside_coverage",
                          "water_invalid_time", "water_invalid_pressure", "water_conflict", "water_conflict"])
        for row in rows[:3]:
            self.assertAlmostEqual(float(row["head_m"]), 1.25, places=10)
        mid = rows[1]
        self.assertEqual((mid["left_records"], mid["right_records"], float(mid["right_weight"])), ("2", "1|3", 0.5))
        self.assertEqual(float(mid["air_pa"]), 99600)
        self.assertEqual(rows[6]["span_s"], "3600.0")
        self.assertEqual(rows[7]["flags"], "negative_head")
        self.assertLess(float(rows[7]["head_m"]), 0)
        self.assertTrue(all(not r["head_m"] for r in rows if r["status"] not in ("exact", "interpolated")))
        ledger = table(self.dest / "barometer.csv")
        self.assertEqual(len(ledger), 10)
        self.assertEqual(ledger[-1]["status"], "invalid_time")
        self.assertEqual(ledger[2]["pressure_raw"], "994.00")
        self.assertEqual(ledger[5]["group_records"], "6|7")
        summary = json.loads((self.dest / "summary.json").read_text())
        self.assertEqual(summary["computed_rows"], 5)
        self.assertEqual(summary["air_status"]["invalid_time"], 1)
        for role, name in (("config","site.json"), ("water","well.csv"), ("air","station.csv")):
            path = self.data / name
            self.assertEqual(path.read_bytes(), before[path])
            self.assertEqual(summary["input_sha256"][role], hashlib.sha256(before[path]).hexdigest())

    def test_usu_published_worked_pair(self):
        self.config = self.data / "usu" / "site.json"
        self.invoke()
        row, = table(self.dest / "heads.csv")
        self.assertEqual(row["status"], "exact")
        self.assertEqual(float(row["water_pa"]), 101325)
        self.assertAlmostEqual(float(row["air_pa"]), 1000 * 9.12515 / 0.102)
        # USU reports two decimal places and uses a rounded kPa-to-m conversion.
        self.assertEqual(round(float(row["head_m"]), 2), 1.21)
        self.assertLess(abs(float(row["head_m"]) - 1.21), 0.0005)

    def test_unit_timezone_density_and_microseconds(self):
        self.settings["water"]["unit"] = "Pa"
        self.settings["air"]["unit"] = "bar"
        self.settings["density_kg_m3"] = 1025
        self.settings["max_gap_s"] = 0.000004
        self.save_settings()
        self.series("well.csv", [("2026-09-01T01:00:00.000001Z", 120117.6325)])
        self.series("station.csv", [("2026-08-31T18:00:00.000004-07:00", 1.00044),
                                    ("2026-08-31T18:00:00-07:00", 1.00004)])
        self.invoke()
        row, = table(self.dest / "heads.csv")
        self.assertEqual(row["status"], "interpolated")
        self.assertEqual(float(row["right_weight"]), 0.25)
        self.assertAlmostEqual(float(row["head_m"]), 2, places=10)

    def test_cross_unit_zero_does_not_raise_negative_head(self):
        self.series("station.csv", [(STAMP, "1024.130"), ("2026-09-01T01:05:00Z", "1024.130")])
        self.series("well.csv", [(STAMP, "102.413"), ("2026-09-01T01:01:00Z", "102.413"),
                                 ("2026-09-01T01:02:00Z", "102.412")])
        self.invoke()
        rows = table(self.dest / "heads.csv")
        self.assertEqual([(r["status"], r["differential_pa"], r["flags"]) for r in rows],
                         [("exact", "0", ""), ("interpolated", "0", ""),
                          ("interpolated", "-1", "negative_head")])
        self.assertEqual(rows[0]["head_m"], rows[1]["head_m"])
        self.assertEqual(float(rows[0]["head_m"]), 0)

    def test_coverage_and_contaminated_timestamps(self):
        self.series("station.csv", [(STAMP, 1000), ("2026-09-01T01:01:00Z", 1000),
                                    ("2026-09-01T01:01:00Z", "NaN"), ("2026-09-01T01:02:00Z", 1002)])
        self.series("well.csv", [("2026-09-01T00:59:59Z", 102),
                                 ("2026-09-01T01:00:30Z", 102), ("2026-09-01T01:01:30Z", 102)])
        self.invoke()
        rows = table(self.dest / "heads.csv")
        self.assertEqual([r["status"] for r in rows], ["outside_coverage", "air_invalid_pressure", "air_invalid_pressure"])
        self.assertEqual((rows[0]["left_records"], rows[0]["right_records"]), ("", "1"))

    def test_exact_only_and_duplicate_water(self):
        self.settings["max_gap_s"] = 0
        self.save_settings()
        self.series("well.csv", [(STAMP, 105), ("2026-08-31T18:00:00-07:00", 105.0), ("2026-09-01T01:04:00Z", 105)])
        self.invoke()
        rows = table(self.dest / "heads.csv")
        self.assertEqual([r["status"] for r in rows], ["exact", "exact", "gap_too_wide"])
        self.assertEqual(rows[0]["flags"], "water_duplicate")
        self.assertEqual(rows[1]["water_group_records"], "1|2")

    def test_unplaceable_and_unusable_rows(self):
        self.series("station.csv", [])
        self.series("well.csv", [(STAMP, 100), ("2026-09-01T01:00:00", 100),
                                 ("2026-09-01T01:00:00-00:00", 100), ("2026-09-01T01:00:00.0000001Z",100),
                                 ("2026-09-01T02:00:00Z", "inf"), ("2026-09-01T03:00:00Z", -1)])
        self.invoke()
        self.assertEqual([r["status"] for r in table(self.dest / "heads.csv")], [
            "no_air_times", "water_invalid_time", "water_invalid_time", "water_invalid_time",
            "water_invalid_pressure", "water_invalid_pressure"])

    def test_bad_reference_units_or_site_stop_before_export(self):
        for role, key, bad in (("air","reference","sea_level"), ("water","reference","vented"),
                               ("air","unit","mH2O"), ("air","site","Other well")):
            with self.subTest(role=role, key=key):
                old = self.settings[role][key]
                self.settings[role][key] = bad
                self.save_settings()
                self.invoke(ok=False)
                self.assertFalse(self.dest.exists())
                self.settings[role][key] = old

    def test_invalid_settings_and_aliased_input(self):
        for key, value in (("density_kg_m3", 0), ("max_gap_s", -1),
                           ("max_gap_s", True), ("density_kg_m3", 1e308)):
            with self.subTest(key=key, value=value):
                old = self.settings[key]
                self.settings[key] = value
                self.save_settings()
                self.invoke(ok=False)
                self.assertFalse(self.dest.exists())
                self.settings[key] = old
        self.settings["air"]["file"] = "./well.csv"
        self.save_settings()
        self.assertIn("independent", self.invoke(ok=False).stderr)

    def test_malformed_csv_and_repair(self):
        original = (self.data / "well.csv").read_bytes()
        for content in (b"logged,logged\n", b"logged,missing\n", b'logged,absolute_kpa\n"open',
                        b"logged,absolute_kpa\ntime,2,extra\n"):
            (self.data / "well.csv").write_bytes(content)
            self.invoke(ok=False)
            self.assertFalse(self.dest.exists())
        (self.data / "well.csv").write_bytes(original)
        self.invoke()

    def test_coverage_identifies_unsupported_open_intervals(self):
        self.invoke()
        ledger = table(self.dest / "coverage.csv")
        self.assertEqual([r["support"] for r in ledger],
                         ["outside_coverage", "interpolatable", "air_invalid_pressure", "air_invalid_pressure",
                          "air_conflict", "air_conflict", "gap_too_wide", "outside_coverage"])
        self.assertEqual([int(r["water_rows_inside"]) for r in ledger], [0, 1, 1, 0, 0, 0, 2, 1])
        gap = ledger[-2]
        self.assertEqual((gap["left_records"], gap["right_records"], gap["span_s"]), ("8", "9", "3600.0"))
        self.assertEqual(gap["first_water_utc"], "2026-09-01T02:01:00Z")
        self.assertEqual(gap["last_water_utc"], "2026-09-01T02:15:00Z")

    def test_coverage_without_placeable_air(self):
        self.series("station.csv", [("bad", 999)])
        self.invoke()
        row, = table(self.dest / "coverage.csv")
        self.assertEqual((row["interval"], row["support"], row["water_rows_inside"]), ("all", "no_air_times", "12"))

    def test_replay_verifies_content_and_preserves_evidence(self):
        self.invoke()
        original = {p: p.read_bytes() for p in self.dest.iterdir()}
        self.assertIn("4 reproduced files", self.invoke(verify=True).stdout)
        heads = self.dest / "heads.csv"
        edited = original[heads].replace(b"1.25", b"8.88")
        self.assertNotEqual(edited, original[heads])
        heads.write_bytes(edited)
        self.assertIn("heads.csv", self.invoke(verify=True, ok=False).stderr)
        self.assertEqual(heads.read_bytes(), edited)
        heads.write_bytes(original[heads])
        water = self.data / "well.csv"
        raw = water.read_bytes()
        water.write_bytes(raw.replace(b"submerged", b"annotation changed"))
        self.assertIn("input hash differs from summary.json: water", self.invoke(verify=True, ok=False).stderr)
        water.write_bytes(raw)
        self.invoke(verify=True)
        self.assertEqual({p: p.read_bytes() for p in self.dest.iterdir()}, original)

    def test_rerun_preserves_old_bundle(self):
        self.invoke()
        old = {p.name: p.read_bytes() for p in self.dest.iterdir()}
        self.invoke(ok=False)
        self.assertEqual({p.name: p.read_bytes() for p in self.dest.iterdir()}, old)


if __name__ == "__main__":
    unittest.main()
