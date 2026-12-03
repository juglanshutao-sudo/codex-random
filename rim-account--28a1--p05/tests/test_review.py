"""独立评审提供的反例。"""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rim_account as ledger


class ReviewCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.target = self.folder / "out"
        self.source = self.folder / "source.csv"
        self.row = dict(batch_id="R", context="F07", fabric="F", form="Plate",
                        sherds="1", weight_g="1", rim_status="measured", rim_pct="2%", source="原表")

    def write(self, **updates):
        row = dict(self.row, **updates)
        with self.source.open("w", newline="", encoding="utf-8") as stream:
            w = csv.DictWriter(stream, fieldnames=row)
            w.writeheader()
            w.writerow(row)

    def test_scanned_columns(self):
        source = Path(__file__).resolve().parents[1] / "examples/west_mersea.csv"
        plate = ledger.read_rows(source.read_bytes())[3]
        self.assertEqual(plate["rim_pct"], "2%")
        self.assertIn("直径栏为 ?", plate["source"])
        self.assertNotIn("2?", plate["source"])

    def test_directory_appears_during_export(self):
        self.write()
        original = ledger.write_csv
        inode = []

        def competing_mkdir(*args):
            if not inode:
                self.target.mkdir()
                inode.append(self.target.stat().st_ino)
            original(*args)

        with patch.object(ledger, "write_csv", side_effect=competing_mkdir):
            with self.assertRaises((ValueError, FileExistsError)):
                ledger.report(self.source, self.target, ("context",))
        self.assertEqual(self.target.stat().st_ino, inode[0])
        self.assertEqual(list(self.target.iterdir()), [])

    def test_multiline_identifier(self):
        self.write(context="F07\nWest")
        with self.assertRaisesRegex(ValueError, "第 3 行.*context"):
            ledger.report(self.source, self.target, ("context",))
        self.assertFalse(self.target.exists())

    def test_source_with_standalone_cr_roundtrips(self):
        self.write(source="甲\r乙")
        ledger.report(self.source, self.target, ("context",))
        with (self.target / "records.csv").open(newline="", encoding="utf-8") as f:
            records = list(csv.DictReader(f))
        self.assertEqual([r["source"] for r in records], ["甲\r乙"])
