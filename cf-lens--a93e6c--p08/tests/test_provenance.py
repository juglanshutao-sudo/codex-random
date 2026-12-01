import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from verify import cli, DATA, ROOT, read, small_grid


def write_csv(path, rows):
    with (path / "samples.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


class Provenance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.source = self.base / "station.nc"
        small_grid(self.source)
        self.report = self.base / "report"
        msg = cli("audit", self.source, "temperature", "--point", "1,1", "--out", self.report).stdout
        self.receipt = msg.split("report_id=")[-1].strip()

    def test_source_replay_and_detached_receipt(self):
        copy = self.base / "renamed.nc"
        shutil.copyfile(self.source, copy)
        proof = json.loads(cli("verify", copy, self.report, "--chunk-size", 1, "--expected-id", self.receipt).stdout)
        self.assertTrue(proof["receipt_matched"])
        self.assertEqual(proof["scanned_values"], 8)
        self.assertEqual(proof["native_sample_reads"], len(read(self.report)[1]))
        self.assertEqual(proof["sampling"], "replayed")

    def test_tamper_diagnostics_and_no_repair(self):
        summary, rows = read(self.report)
        for field, altered in (("stored", "-13"), ("packed", "1"), ("index", "[0,1]"),
                               ("units", "K"), ("coordinates", "{}"), ("status", "valid"),
                               ("selection", "requested"), ("physical", "123")):
            with self.subTest(field=field):
                changed = [dict(row) for row in rows]
                changed[0][field] = altered
                write_csv(self.report, changed)
                snapshot = (self.report / "samples.csv").read_bytes()
                proc = cli("verify", self.source, self.report, check=False)
                self.assertEqual(proc.returncode, 2)
                self.assertIn(f"field {field} differs", proc.stderr)
                self.assertEqual((self.report / "samples.csv").read_bytes(), snapshot)
        write_csv(self.report, rows)
        summary["counts"]["valid"] += 1
        (self.report / "summary.json").write_text(json.dumps(summary))
        proc = cli("verify", self.source, self.report, check=False)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("counts", proc.stderr)

    def test_deleted_and_coherently_reselected_rows(self):
        summary, rows = read(self.report)
        write_csv(self.report, rows[1:])
        self.assertIn("row count", cli("verify", self.source, self.report, check=False).stderr)
        other = self.base / "other"
        cli("audit", self.source, "temperature", "--point", "0,0", "--per-status", 0, "--out", other)
        self.assertEqual(cli("verify", self.source, other).returncode, 0)
        self.assertIn("receipt differs", cli("verify", self.source, other, "--expected-id", self.receipt, check=False).stderr)

    def test_native_reader_independently_rejects_wrong_code_or_rank(self):
        sys.path.insert(0, str(ROOT))
        try:
            from provenance import check_native_codes
        finally:
            sys.path.remove(str(ROOT))
        row = {"index": "[1,1]", "stored": "20"}
        self.assertTrue(check_native_codes(self.source, "temperature", [row]))
        with self.assertRaisesRegex(ValueError, "stored code differs"):
            check_native_codes(self.source, "temperature", [dict(row, stored="21")])
        with self.assertRaisesRegex(ValueError, "does not match variable dimensions"):
            check_native_codes(self.source, "temperature", [dict(row, index="[1]")])

    def test_changed_source_and_invalid_schema(self):
        copy = self.base / "changed.nc"
        copy.write_bytes(self.source.read_bytes() + b"altered")
        proc = cli("verify", copy, self.report, check=False)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("source SHA-256", proc.stderr)
        summary, _ = read(self.report)
        summary["sampling"]["requested"] = ["arbitrary"]
        (self.report / "summary.json").write_text(json.dumps(summary))
        self.assertIn("nonnegative integers", cli("verify", self.source, self.report, check=False).stderr)

    def test_legacy_report(self):
        proof = json.loads(cli("verify", DATA / "example_2.nc", ROOT / "evidence/v1-temperature").stdout)
        self.assertEqual(proof["sampling"], "legacy rows only")
        self.assertEqual(proof["native_sample_reads"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
