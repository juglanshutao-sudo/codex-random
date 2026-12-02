import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(contact, scans, fmt):
    return subprocess.run([sys.executable, str(ROOT/"plate_key.py"), str(contact), str(scans),
                           "--format", fmt], capture_output=True)


class HandoffTests(unittest.TestCase):
    def test_export_selects_only_resolved_nonempty_files(self):
        files = ROOT/"demo/scans"
        result = cli(ROOT/"demo/contact.csv", files, "handoff")
        self.assertEqual(result.returncode, 0)
        rows = list(csv.DictReader(io.StringIO(result.stdout.decode(), newline="")))
        self.assertEqual([(r["frame"], r["version"]) for r in rows], [("8", "1"), ("8A", "2")])
        for row in rows:
            self.assertEqual(int(row["bytes"]), (files/row["selected_scan"]).stat().st_size)

    @unittest.skipUnless(os.name == "posix", "POSIX bytes filename")
    def test_legacy_name_is_reported_before_output_in_all_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.fsencode(tmp) + b"/bad\xff.tif", "wb") as f:
                f.write(b"x")
            for fmt in ("json", "csv", "handoff"):
                result = cli(ROOT/"demo/contact.csv", tmp, fmt)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"626164ff2e746966", result.stderr)
