import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import ledger as L
import vintage
from test_revisions import HEADER, archive_members, csv_records, write_edited


class TraceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        path = self.root / "trace.db"
        L.initialize(path, "USD", 2, "month", "quarter")
        self.db = L.connect(path)
        self.addCleanup(self.db.close)
        self.query = dict(key="door", period="2025-Q1", cutoff="2025-05")

    def add(self, date, mode, value=None, replace=None):
        row = "" if value is None else "door,2025-Q1," + value + "\n"
        L.ingest(self.db, date, mode, f"{date}.csv", HEADER + row.encode(), replace)

    def populate(self):
        self.add("2025-04", "full")
        self.add("2025-02", "patch", "set,1.00")
        self.add("2025-05", "patch")
        self.add("2025-01", "full", "set,2.00")
        self.add("2025-03", "patch", "delete,")
        self.add("2025-04", "full", "null,", 1)
        self.add("2025-05", "patch", "set,3.00", 3)
        self.add("2025-06", "full", "set,9.00")

    def test_two_axes_match_independent_snapshots_at_every_row(self):
        self.populate()
        for revision in range(9):
            summary, files = L.trace(self.db, **self.query, revision=revision)
            local = csv_records(files["imports.csv"])
            publications = csv_records(files["publications.csv"])
            self.assertEqual(len(local), revision)
            self.assertEqual(summary["revision"], revision)
            for row in local:
                self.check_snapshot(row, self.query["cutoff"], int(row["edition"]))
            for row in publications:
                self.check_snapshot(row, row["release"], revision)
        self.assertEqual([r["state"] for r in publications], ["set", "set", "delete", "null", "set"])
        self.assertEqual([r["release"] for r in local], [
            "2025-04", "2025-02", "2025-05", "2025-01",
            "2025-03", "2025-04", "2025-05", "2025-06"])
        self.assertEqual([r["effect"] for r in local], [
            "unchanged", "changed", "unchanged", "unchanged",
            "changed", "changed", "changed", "unchanged"])
        self.assertEqual(local[1]["state"], "omitted")
        self.assertEqual(local[1]["revision"], "1")
        self.assertEqual(local[-1]["eligible"], "no")
        self.assertEqual(local[5]["supersedes"], "1")
        self.assertEqual(publications[1]["numeric_revision"], "-1.00")
        self.assertEqual(publications[2]["numeric_revision"], "")

    def check_snapshot(self, row, cutoff, revision):
        date = self.query["period"]
        state = L.snapshot(self.db, cutoff, date, date, revision)
        cell = state.get(("door", date), L.MISSING)
        self.assertEqual([row[f] for f in L.CELL_FIELDS],
                         ["" if v is None else str(v) for v in L.columns(cell, 2)])

    def test_philadelphia_correction_through_cli(self):
        root = Path(__file__).resolve().parent
        output = self.root / "philly"
        subprocess.run([sys.executable, str(root / "examples/philly/correction.py"), str(output)],
                       check=True, capture_output=True)
        path = output / "checked.zip"
        cli = [sys.executable, str(root / "vintage.py")]
        subprocess.run([*cli, "trace", str(output / "philly.sqlite"), "ROUTPUT", "2024-Q1", "2024-Q4",
                        str(path), "--revision", "5"], check=True, capture_output=True)
        verified = subprocess.run([*cli, "verify", str(path)], check=True, capture_output=True, text=True)
        self.assertIn("3 publications and 5 imports", verified.stdout)
        files = archive_members(path)
        pub = csv_records(files["publications.csv"])
        local = csv_records(files["imports.csv"])
        self.assertEqual([r["value"] for r in pub], ["22768.9", "22758.8", "23053.5"])
        self.assertEqual([r["numeric_revision"] for r in pub], ["", "-10.1", "294.7"])
        self.assertEqual([r["value"] for r in local], ["22768.9", "23035.5", "23035.5", "23035.5", "23053.5"])
        self.assertEqual([r["effect"] for r in local], ["changed", "changed", "unchanged", "unchanged", "changed"])
        self.assertEqual((local[3]["eligible"], local[-1]["supersedes"], local[-1]["numeric_revision"]),
                         ("no", "2", "18.0"))
        self.assertEqual(vintage.verify(output / "trace-r4.zip")["final"]["value"], "23035.5")

    def test_restatement_cancellation_and_rehashed_intermediate_tampering(self):
        for month, value in [(1, 1), (2, 5), (3, 1), (4, 1)]:
            self.add(f"2025-0{month}", "full", f"set,{value}")
        self.add("2025-05", "patch")
        archive = self.root / "trace.zip"
        summary = vintage.export_trace(self.db, archive, self.query)
        self.assertEqual(vintage.verify(archive), summary)
        files = archive_members(archive)
        records = csv_records(files["publications.csv"])
        self.assertEqual([r["numeric_revision"] for r in records], ["", "4.00", "-4.00", "0.00", "0.00"])
        self.assertEqual([r["effect"] for r in records][-2:], ["restated", "unchanged"])
        for target in ("publications.csv", "imports.csv", "sources/00000002.csv"):
            with self.subTest(member=target):
                data = files.copy()
                manifest = json.loads(data["manifest.json"])
                data[target] = data[target].replace(b"5.00", b"6.00") if target.endswith("s.csv") else data[target].replace(b"set,5", b"set,6")
                self.assertNotEqual(data[target], files[target])
                manifest["sha256"][target] = L.digest(data[target])
                if target.startswith("sources"):
                    manifest["editions"][1]["sha"] = manifest["sha256"][target]
                edited = self.root / "edited.zip"
                write_edited(edited, data, manifest)
                with self.assertRaisesRegex(L.Invalid, "replay disagrees"):
                    vintage.verify(edited)
