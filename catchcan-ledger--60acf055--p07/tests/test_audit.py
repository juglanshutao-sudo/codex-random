import csv
import hashlib
import io
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catchcan import audit, load

HEADER = b"zone,can_id,volume_ml,area_cm2,run_min\n"


def fixture(path, target):
    return audit(load((ROOT / "examples" / path).read_bytes()), F(target))


class AuditTests(unittest.TestCase):
    def test_published_individual_volumes_and_two_ratios(self):
        rows, cans = fixture("h510.csv", 6)
        overall, quarter, half = rows
        self.assertEqual(sum(int(c["volume_ml"]) for c in cans), 1030)
        self.assertEqual(quarter["uniformity_pct"], F(139 * 4 * 100, 1030))
        self.assertEqual(half["uniformity_pct"], F(358 * 2 * 100, 1030))
        area_cm2 = F("15.9") * F("2.54") ** 2
        self.assertEqual(overall["rate_mm_h"], F(1030, 24) * 10 / area_cm2 * 6)
        self.assertEqual({c["can_id"] for c in cans if c["quarter_weight"] == "1"},
                         {"C01", "C17", "C18", "C19", "C04", "C09"})

    def test_circular_660_aggregate_case(self):
        rows, _ = fixture("cr660-reconstruction.csv", "6.35")
        for row, inch_per_hr, expected_min in zip(
                rows, ["0.86", "0.50", "0.62"], [F(750, 43), 30, F(750, 31)]):
            self.assertEqual(row["rate_mm_h"], F(inch_per_hr) * F("25.4"))
            self.assertEqual(row["target_min"], expected_min)
        self.assertEqual(rows[1]["uniformity_pct"], F(25, 43) * 100)
        self.assertEqual(rows[2]["uniformity_pct"], F(31, 43) * 100)

    def test_fractional_boundary_area_zero_and_exclusions(self):
        rows, cans = fixture("nursery.csv", 6)
        self.assertEqual([c["quarter_weight"] for c in cans[:5]], ["1", "1/8", "1/8", "0", "0"])
        self.assertEqual(cans[1]["depth_mm"], cans[2]["depth_mm"])
        self.assertEqual((rows[1]["rate_mm_h"], rows[1]["target_min"]), (F(6, 5), 300))
        self.assertEqual(rows[0]["excluded_cans"], 3)
        self.assertTrue(all(c["quarter_weight"] == "" and c["excluded_because"] for c in cans[5:8]))
        self.assertEqual(rows[3]["target_min"], 24)

    def test_all_dry_no_valid_and_zero_target(self):
        zones = load(HEADER + b"a,1,0,100,30\na,2,0,100,30\nb,1,,100,30\n")
        rows, ledger = audit(zones, 6)
        self.assertTrue(all(r["uniformity_pct"] is None and r["target_min"] is None for r in rows))
        self.assertEqual(rows[1]["rate_mm_h"], 0)
        self.assertIsNone(rows[4]["rate_mm_h"])
        self.assertEqual(ledger[0]["quarter_weight"], "1/4")
        self.assertEqual(audit(zones, 0)[0][0]["target_min"], 0)
        self.assertIsNone(audit(zones, 0)[0][-1]["target_min"])

    def test_equal_depth_and_zero_quarter_with_positive_mean(self):
        zones = load(HEADER + b"x,1,1,10,2\nx,2,3,30,2\ny,1,0,10,2\ny,2,2,10,2\n")
        rows, _ = audit(zones, 1)
        self.assertEqual(rows[1]["uniformity_pct"], 100)
        self.assertEqual(rows[4]["uniformity_pct"], 0)
        self.assertIsNone(rows[4]["target_min"])
        self.assertEqual(rows[3]["target_min"], 2)

    def test_structural_errors(self):
        for suffix, message in [
            (b"a,1,2,3,1\na,1,2,3,1\n", "duplicate"),
            (b"a,1,2,3,1\na,2,2,3,2\n", "conflicting"),
            (b"a,1,2,3,0\n", "positive"), (b",1,2,3,4\n", "required"),
            (b"a,1,2,3,4,extra\n", "cells"), (b"", "no can records"),
        ]:
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, message):
                load(HEADER + suffix)

    def test_direct_inches_millimetres_and_volume_agree_at_cutoff(self):
        rows, cans = fixture("ruler.csv", "6.35")
        self.assertEqual([can["depth_mm"] for can in cans[1:4]], [F("6.35")] * 3)
        self.assertEqual([can["method"] for can in cans[1:4]], ["direct", "direct", "volume"])
        self.assertEqual([can["quarter_weight"] for can in cans[1:4]], ["1/6"] * 3)
        self.assertEqual([can["half_weight"] for can in cans[1:4]], ["2/3"] * 3)
        self.assertEqual(rows[1]["target_min"], 45)
        self.assertIn("two measurements", cans[6]["excluded_because"])
        self.assertIn("depth_unit", cans[7]["excluded_because"])
        self.assertEqual(rows[0]["excluded_cans"], 2)

    def test_depth_only_sheet_and_invalid_units(self):
        header = b"zone,can_id,run_min,depth_value,depth_unit\n"
        raw = header + b"a,1,30,.43,in\na,2,30,0,mm\na,3,30,-1,mm\na,4,30,10,cm\na,5,30,,mm\n"
        summary, ledger = audit(load(raw), None)
        self.assertEqual(ledger[0]["depth_mm"], F("10.922"))
        self.assertEqual(ledger[0]["depth_value"], ".43")
        self.assertEqual(ledger[1]["depth_mm"], 0)
        self.assertTrue(all(can["excluded_because"] and can["depth_mm"] is None for can in ledger[2:]))
        self.assertEqual(summary[0]["valid_cans"], 2)
        with self.assertRaisesRegex(ValueError, "incomplete measurement headers"):
            load(b"zone,can_id,run_min,depth_value\n")

    def test_exact_target_archive_replay(self):
        source = ROOT / "examples/cr660-reconstruction.csv"
        for requested in ("6.3499996", ".0000001", ".1234567890123456789012345678901"):
            with self.subTest(requested=requested), tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                def run(sheet, target, dest):
                    return subprocess.run([sys.executable, "-B", str(ROOT / "catchcan.py"),
                                           str(sheet), "--target-mm", target, "--save", str(dest)],
                                          capture_output=True, text=True, check=True)
                first = run(source, requested, tmp / "first.zip")
                with zipfile.ZipFile(tmp / "first.zip") as archived:
                    summary = list(csv.DictReader(io.StringIO(archived.read("summary.csv").decode())))
                    stored = summary[0]["target_mm"]
                    self.assertEqual(stored, requested)
                    self.assertIn(f"target {requested} mm", first.stdout)
                    (tmp / "input.csv").write_bytes(archived.read("source.csv"))
                run(tmp / "input.csv", stored, tmp / "second.zip")
                self.assertEqual((tmp / "first.zip").read_bytes(), (tmp / "second.zip").read_bytes())

    def test_cli_reopen_saved_input_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "site.csv"
            archive = Path(tmp) / "audit.zip"
            raw = b"\xef\xbb\xbf" + HEADER + b'"south, beds",001,3,10,20\r\n'
            source.write_bytes(raw)
            cmd = [sys.executable, "-B", str(ROOT / "catchcan.py"), str(source),
                   "--target-mm", "2", "--members", "--save", str(archive)]
            done = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("south, beds / 001: 3 mm", done.stdout)
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(z.read("source.csv"), raw)
                for line in z.read("SHA256SUMS").decode().splitlines():
                    checksum, name = line.split("  ")
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), checksum)
                members = list(csv.DictReader(io.StringIO(z.read("ledger.csv").decode())))
                self.assertEqual(members[0]["can_id"], "001")
                stats = list(csv.DictReader(io.StringIO(z.read("summary.csv").decode())))
                self.assertEqual(stats[1]["uniformity_pct"], "100")
            before = archive.read_bytes()
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertEqual(archive.read_bytes(), before)
            self.assertEqual(subprocess.run(cmd[:-1] + [str(source)], capture_output=True).returncode, 2)
            self.assertEqual(source.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
