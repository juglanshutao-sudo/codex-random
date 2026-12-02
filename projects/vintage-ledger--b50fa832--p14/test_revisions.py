"""Regression cases from the independent acceptance run and archive inspection."""
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import ledger as L
import vintage

HEADER = b"key,period,op,value\n"
PERIOD = "2025-Q1"


def archive_members(path):
    with ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def write_edited(path, files, manifest):
    with ZipFile(path, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, vintage.json_bytes(manifest) if name == "manifest.json" else content)


def csv_records(data):
    return list(csv.DictReader(io.StringIO(data.decode(), newline="")))


class RevisionTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        path = self.root / "ledger.db"
        L.initialize(path, "pounds", 2, "day", "quarter")
        self.db = L.connect(path)
        self.addCleanup(self.db.close)

    def add(self, vintage_label, mode, name, rows, previous=None):
        return L.ingest(self.db, vintage_label, mode, name, HEADER + rows.encode(), previous)

    def test_reverse_import_failed_correction_and_source_replay(self):
        feb, mar, apr = "2025-02-01", "2025-03-01", "2025-04-01"
        self.add(apr, "full", "void.csv", "")
        self.add(mar, "patch", "x.csv", "t,2025-Q1,delete,\nm,2025-Q1,set,8.13\n")
        self.add(feb, "full", "old.csv", "m,2025-Q1,set,-2.25\nk,2025-Q1,null,\n")
        self.assertEqual(L.snapshot(self.db, feb, PERIOD, PERIOD, 2), {})
        with self.assertRaisesRegex(L.Invalid, "CSV line 3"):
            self.add(mar, "patch", "bad.csv", "m,2025-Q1,set,1.00\nk,2025-Q1,set,1.234\n", 2)
        self.assertEqual(self.db.execute("select count(*) from edition").fetchone()[0], 3)
        row = "m,2025-Q1,set,0.00\n"
        self.assertEqual(self.add(mar, "patch", "y.csv", row, 2), (4, "imported"))
        self.assertEqual(self.add(mar, "patch", "y.csv", row, 2), (4, "unchanged"))
        with self.assertRaisesRegex(L.Invalid, "current revision 4"):
            self.add(mar, "patch", "stale.csv", row.replace("0.00", "8.00"), 2)
        april = L.snapshot(self.db, apr, PERIOD, PERIOD, 3)
        self.assertEqual((april["t", PERIOD].state, april["t", PERIOD].rev), ("delete", 2))
        for k in ("m", "k"):
            self.assertEqual((april[k, PERIOD].state, april[k, PERIOD].rev), ("omitted", 1))
        for revision, difference in ((3, "-8.13"), (4, "0.00")):
            query = dict(old=mar, new=apr, start=PERIOD, end=PERIOD, revision=revision)
            path = self.root / f"r{revision}.zip"
            vintage.export(self.db, path, query)
            self.assertEqual(vintage.verify(path)["difference"], difference)
            files = archive_members(path)
            k = next(row for row in csv_records(files["contributions.csv"]) if row["key"] == "k")
            self.assertEqual((k["before_state"], k["after_state"], k["contribution"]), ("null", "omitted", "0.00"))
        manifest = json.loads(files["manifest.json"])
        source = manifest["editions"][3]["member"]
        files[source] = files[source].replace(b"0.00", b"0.01")
        manifest["editions"][3]["sha"] = manifest["sha256"][source] = L.digest(files[source])
        edited = self.root / "edited.zip"
        write_edited(edited, files, manifest)
        with self.assertRaisesRegex(L.Invalid, "replay disagrees: before.csv"):
            vintage.verify(edited)

    def test_multiline_csv_error_identifies_first_physical_line_of_bad_record(self):
        rows = 'm,2025-Q1,set,2\nk,2025-Q1,set,"1\n'
        with self.assertRaisesRegex(L.Invalid, "CSV line 3"):
            self.add("2025-02-01", "full", "broken.csv", rows)
        self.assertEqual(self.db.execute("select count(*) from edition").fetchone()[0], 0)

    def test_verifier_rejects_noninteger_edition_identifiers(self):
        label = "2025-02-01"
        self.add(label, "full", "first.csv", "m,2025-Q1,set,1.00\n")
        self.add(label, "full", "second.csv", "m,2025-Q1,set,2.00\n", 1)
        original = self.root / "report.zip"
        vintage.export(self.db, original, dict(old=label, new=label, start=PERIOD, end=PERIOD))
        files = archive_members(original)
        for index, field, bad in [(0, "seq", True), (1, "previous", 1.0)]:
            with self.subTest(field=field):
                manifest = json.loads(files["manifest.json"])
                manifest["editions"][index][field] = bad
                edited = self.root / "invalid-chain.zip"
                write_edited(edited, files, manifest)
                with self.assertRaisesRegex(L.Invalid, "invalid edition metadata"):
                    vintage.verify(edited)
