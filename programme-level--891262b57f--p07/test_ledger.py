import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"


def call(manifest, profiles, output):
    return subprocess.run([sys.executable, "-B", str(ROOT / "ledger.py"), str(manifest), str(profiles), str(output)],
                          capture_output=True, text=True)


class LedgerTest(unittest.TestCase):
    def test_public_handoff(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "qc"
            run = call(EX / "delivery.csv", EX / "profiles.json", out)
            self.assertEqual(run.returncode, 1, run.stderr)
            report = json.loads((out / "ledger.json").read_text())
            rows = report["rows"]
            self.assertEqual([r["issues"] for r in rows], [
                [], ["LUFS_LOW"], ["MISSING_STREAM"], ["DIGITAL_SILENCE"], ["BELOW_GATE_OR_SHORT"],
                ["TRUE_PEAK_HIGH"], []])
            self.assertAlmostEqual(rows[6]["integrated_lufs"] - rows[0]["integrated_lufs"], 3.01, delta=0.15)
            self.assertEqual(rows[0]["stream_index"], 0)
            self.assertEqual(rows[1]["stream_index"], 1)
            self.assertGreater(rows[5]["true_peak_dbtp"], -1)
            self.assertIsNone(rows[4]["integrated_lufs"])
            self.assertLess(rows[4]["true_peak_dbtp"], -70)
            with (out / "exceptions.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 5)
            prior = (out / "ledger.json").read_bytes()
            self.assertEqual(call(EX / "delivery.csv", EX / "profiles.json", out).returncode, 2)
            self.assertEqual((out / "ledger.json").read_bytes(), prior)

    def test_manifest_failures_stay_local(self):
        with tempfile.TemporaryDirectory() as t:
            work = Path(t)
            with (EX / "delivery.csv").open() as f:
                first = next(csv.DictReader(f))
            cases = [dict(first, file="missing.wav"), dict(first, file="bad.wav"),
                     dict(first, file=str(EX / first["file"]), language="fra"),
                     dict(first, date="2026-11-31"), dict(first, profile="absent"),
                     dict(first, file=str(EX / first["file"]))]
            (work / "bad.wav").write_bytes(b"not a media file")
            with (work / "manifest.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, first)
                writer.writeheader()
                writer.writerows(cases)
            run = call(work / "manifest.csv", EX / "profiles.json", work / "qc")
            self.assertEqual(run.returncode, 1, run.stderr)
            rows = json.loads((work / "qc/ledger.json").read_text())["rows"]
            self.assertEqual([r["issues"] for r in rows], [
                ["MISSING_FILE"], ["PROBE_ERROR"], ["LANGUAGE_MISMATCH"], ["INVALID_ROW"], ["INVALID_ROW"], []])

    def test_invalid_profile_is_fatal(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "bad.json"
            path.write_text('{"bad":{"target_lufs":NaN,"max_dbtp":0,"tolerance_lu":1,"dual_mono":false}}')
            out = Path(t) / "report"
            self.assertEqual(call(EX / "delivery.csv", path, out).returncode, 2)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
