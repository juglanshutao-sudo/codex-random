import csv
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import core_catalog
import ledger
from test_ledger import form, make_bext, PCM8


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.core = self.base / "core.csv"

    def test_unmodified_upstream_export(self):
        sender = ROOT / "examples/pier/deposit"
        rows = ledger.catalog(ROOT / "examples/pier.csv")
        records, scope = core_catalog.load(ROOT / "examples/pier-core.csv", {r[ledger.IDENTITY] for r in rows})
        self.assertIn("IENG", scope["unchecked_columns"])
        report = ledger.compare(rows, *ledger.scan(sender), core=records)
        self.assertEqual(report["finding_counts"], {"verified": 5})
        report = ledger.compare(rows, *ledger.scan(ROOT / "examples/pier/delivery"), core=records)
        self.assertEqual(report["finding_counts"]["core_disagrees"], 1)
        item = next(asset for asset in report["assets"] if "core_disagrees" in asset["findings"])
        self.assertEqual(set(item["core"]["differences"]), {"Description"})

    def test_checked_missing_vs_unchecked_trailing(self):
        self.core.write_text("FileName,OriginatorReference,Description,IENG\nZ:\\unmounted.wav,ABC,Catalog title\n", encoding="utf-8-sig")
        records, _ = core_catalog.load(self.core, {"ABC"})
        self.assertEqual(records["ABC"][1]["Description"], "Catalog title")
        self.core.write_text("FileName,OriginatorReference,Description\nZ,ABC\n")
        with self.assertRaisesRegex(ValueError, "malformed"):
            core_catalog.load(self.core, {"ABC"})

    def test_core_coverage_and_collision(self):
        header = "FileName,OriginatorReference,Description\n"
        for rows, error in [("p,A,test\n", "coverage"), ("p,A,one\nq,A,two\n", "duplicate"),
                            ("p,,test\n", "blank")]:
            self.core.write_text(header + rows)
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, error):
                core_catalog.load(self.core, {"A", "B"})

    def test_ebu_fields_presentation(self):
        bext = bytearray(make_bext(history=b"A=PCM\r\n"))
        bext[348:380] = bytes(range(32))
        f = self.base / "loud.wav"
        f.write_bytes(form((b"bext", bytes(bext)), (b"fmt ", PCM8), (b"data", b"a")))
        row = ledger.inspect(f)
        values = {"LoudnessValue": "-23.00", "MaxShortTermLoudness": "",
                  "CodingHistory": "A=PCM\n", "UMID": core_catalog.normalize("UMID", bytes(range(32)).hex().upper())}
        self.assertEqual(core_catalog.differences(("external/path", values), row)["differences"], {})
        for field,value in (("BextVersion","3"), ("TimeReference","-1"), ("UMID","a"), ("LoudnessValue","NaN")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                core_catalog.normalize(field, value)

    def test_rf64_size_table_then_embedded_data(self):
        # A small test uses sentinels for both the data and an unknown odd-sized chunk.
        chunks = form((b"JUNK", b"abc"), (b"fmt ", PCM8), (b"bext", make_bext()), (b"data", b"A"))[12:]
        chunks = chunks.replace(b"JUNK\x03\0\0\0", b"JUNK" + bytes([255])*4)
        chunks = chunks.replace(b"data\x01\0\0\0", b"data" + bytes([255])*4)
        table = struct.pack("<4sQ", b"JUNK", 3)
        ds_size = 28 + len(table)
        total = 12 + 8 + ds_size + len(chunks)
        ds = struct.pack("<4sIQQQI", b"ds64", ds_size, total - 8, 1, 1, 1)
        f = self.base / "large-layout.wav"
        data = b"RF64" + bytes([255])*4 + b"WAVE" + ds + table + chunks
        f.write_bytes(data)
        self.assertEqual(ledger.inspect(f)["pcm_bytes"], "1")
        f.write_bytes(data.replace(b"JUNK", b"bad!", 1))
        with self.assertRaisesRegex(ledger.Problem, "no ds64"):
            ledger.inspect(f)
        f.write_bytes(data.replace(b"ds64", b"JUNK", 1))
        with self.assertRaisesRegex(ledger.Problem, "leading ds64"):
            ledger.inspect(f)


if __name__ == "__main__":
    unittest.main()
