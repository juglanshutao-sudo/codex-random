import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from make_variable import sample_file


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.src = self.folder / "survey.sgy"
        self.book = self.folder / "archive.sqlite"

    def cli(self, *args, ok=True):
        proc = subprocess.run([sys.executable, ROOT / "tracebook.py", *map(str, args)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        if not ok:
            self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout if ok else proc.stderr

    def build(self, binary):
        self.src.write_bytes(binary)
        return json.loads(self.cli("build", self.src, self.book))

    def test_real_source_and_window(self):
        field = ROOT / "examples/sos4-prefix.sgy"
        self.assertEqual(hashlib.sha256(field.read_bytes()).hexdigest(),
                         "0d1769223fed5807cd29f027e9f35e1feabb726085959558c0b448b8af3819d7")
        self.assertIn("--allow-rev0", self.cli("build", field, self.book, ok=False))
        info = json.loads(self.cli("build", field, self.book, "--allow-rev0"))
        self.assertEqual((info["revision"], info["trace_count"], info["file_bytes"]), ("0", 3, 58332))
        rows = list(csv.DictReader(io.StringIO(self.cli("list", self.book))))
        self.assertEqual([r["header_byte"] for r in rows], ["3600", "21844", "40088"])
        self.assertEqual((rows[0]["sx_raw"], rows[0]["unit"], rows[0]["inline"]), ("7027488", "unspecified", ""))
        w = json.loads(self.cli("locate", self.book, 2, 100, 1))
        self.assertEqual(field.read_bytes()[w["start_byte"]:w["end_byte"]].hex(), "405b702a")

    def test_variable_windows_and_coordinates(self):
        info = self.build(sample_file())
        self.assertEqual(json.loads(self.cli("info", self.book)), info)
        rows = list(csv.DictReader(io.StringIO(self.cli("list", self.book))))
        self.assertEqual([r["end_byte"] for r in rows], ["7046", "7288", "7536"])
        self.assertEqual([r["sx"] for r in rows], ["-123.45", "-123460", "-12347"])
        self.assertEqual(rows[0]["cdpx"], "-122.5")
        w = json.loads(self.cli("locate", self.book, 3, 4, 1))
        self.assertEqual((w["start_byte"], w["end_byte"]), (7534, 7536))
        self.assertEqual(self.src.read_bytes()[7534:7536], b"\x00\x17")
        for trace, start, count in [(0, 1, 1), (4, 1, 1), (2, 2, 1), (3, 4, 2), (1, 1, 0), (1, 0, 1)]:
            self.cli("locate", self.book, trace, start, count, ok=False)

    def test_signed_coordinates_and_units(self):
        data = bytearray(sample_file())
        struct.pack_into(">H", data, 3200 + 54, 2)
        struct.pack_into(">h", data, 6800 + 70, 7)
        struct.pack_into(">H", data, 7046 + 88, 4)
        self.build(data)
        rows = list(csv.DictReader(io.StringIO(self.cli("list", self.book))))
        self.assertEqual((rows[0]["sx"], rows[0]["unit"], rows[1]["unit"]), ("", "ft", "packed-DMS"))

    def test_indeterminate_endtext_in_both_encodings(self):
        for codec in ["ascii", "cp500"]:
            with self.subTest(codec=codec):
                blocks = [s.ljust(3200).encode(codec) for s in ["# mentions ((SEG: EndText))", "((SEG: EndText))\r\n"]]
                self.assertEqual(self.build(sample_file(ext=-1, blocks=blocks))["first_trace"], 10000)
                self.book.unlink()

    def test_spaced_endtext_and_column_one(self):
        for codec in ("ascii", "cp500"):
            marker = "(( S E G : End Text ))".ljust(78) + "\r\n"
            rest = (" " * 78 + "\r\n") * 39
            self.build(sample_file(ext=-1, blocks=[(marker+rest).encode(codec)]))
            self.book.unlink()
            self.src.write_bytes(sample_file(ext=-1, blocks=[(" "+marker[:-1]+rest).encode(codec)]))
            self.cli("build", self.src, self.book, ok=False)

    def test_audit_detects_same_length_geometry_change(self):
        data = bytearray(sample_file())
        self.build(data)
        self.assertEqual(json.loads(self.cli("audit", self.book, self.src))["checked_traces"], 3)
        data[6800 + 75] ^= 1
        self.src.write_bytes(data)
        self.assertIn("trace 1, sx_raw", self.cli("audit", self.book, self.src, ok=False))

    def test_formats_and_valid_fixed_length(self):
        for fmt, width in [(1, 4), (2, 4), (3, 2), (4, 4), (5, 4), (8, 1)]:
            with self.subTest(fmt=fmt):
                info = self.build(sample_file(lengths=(3, 3), fmt=fmt, fixed=1, ext=0))
                self.assertEqual((info["width"], info["file_bytes"]), (width, 4080 + width * 6))
                self.book.unlink()

    def test_failed_build_leaves_no_partial_catalog(self):
        data = sample_file(ext=0)
        for damaged in [data[:500], data[:3600], data[:-1], data + b"junk", sample_file(fixed=1),
                        sample_file(lengths=(0,)), sample_file(ext=-1, blocks=[b"A"*3200]),
                        sample_file(ext=100), sample_file(ext=-2), sample_file(fixed=2)]:
            self.src.write_bytes(damaged)
            self.cli("build", self.src, self.book, ok=False)
            self.assertFalse(self.book.exists())
        bad_fmt = bytearray(data)
        struct.pack_into(">H", bad_fmt, 3224, 99)
        self.src.write_bytes(bad_fmt)
        self.assertIn("format 99", self.cli("build", self.src, self.book, ok=False))
        self.build(data)

    def test_preserve_existing_files_and_missing_books(self):
        self.src.write_bytes(sample_file())
        self.book.write_bytes(b"KEEP")
        self.cli("build", self.src, self.book, ok=False)
        self.assertEqual(self.book.read_bytes(), b"KEEP")
        self.cli("build", self.src, self.src, ok=False)
        self.book.unlink()
        self.cli("info", self.book, ok=False)
        self.assertFalse(self.book.exists())


if __name__ == "__main__":
    unittest.main()
