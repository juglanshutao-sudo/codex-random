import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
IMAGE = gzip.decompress((ROOT / "demo/field-disc.iso.gz").read_bytes())
PVD, BLOCK = 16 * 2048, 2048


def integer(data, offset, width, order):
    return int.from_bytes(data[offset:offset+width], order)


def table(data, label):
    offset, order = (140, "little") if label == "L" else (148, "big")
    return integer(data, PVD + offset, 4, order) * BLOCK


def row_addresses(data, label):
    start = table(data, label)
    end = start + integer(data, PVD + 132, 4, "little")
    rows = []
    while start < end:
        rows.append(start)
        size = data[start]
        start += 8 + size + size % 2
    return rows


class CLITest(unittest.TestCase):
    def run_image(self, data, *args, expected=0):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "field.iso"
            file.write_bytes(data)
            proc = subprocess.run([sys.executable, "-B", str(ROOT / "disc_pathbook.py"),
                                   str(file), "--json", *args], capture_output=True, text=True)
            self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
            self.assertEqual(file.read_bytes(), data)
            return json.loads(proc.stdout)

    def test_independent_archive(self):
        report = self.run_image(IMAGE)
        self.assertEqual(report["status"], "consistent")
        self.assertEqual({r["path"] for r in report["directories"]},
                         {"/", "/MAPS", "/MAPS/NORTH", "/NOTES"})
        self.assertEqual(report["file_records"], 2)
        self.assertEqual(set(report["path_tables"]), {"L", "M"})

    def test_mirror_extent_pinpoints_source(self):
        data = bytearray(IMAGE)
        row = row_addresses(data, "M")[1]
        data[row+5] ^= 1
        report = self.run_image(data, expected=1)
        issues = report["diagnostics"]
        self.assertTrue(any(d["code"] == "table.extent" and d["offset"] == row+2 and
                            d["path"] == "/MAPS" and d["source"] == "M" for d in issues))

    def test_optional_copy(self):
        data = bytearray(IMAGE)
        ptr = len(data) // BLOCK
        data.extend(data[table(data,"L"):table(data,"L")+BLOCK])
        blocks = len(data) // BLOCK
        data[PVD+80:PVD+88] = blocks.to_bytes(4,"little") + blocks.to_bytes(4,"big")
        data[PVD+144:PVD+148] = ptr.to_bytes(4,"little")
        self.assertIn("L2", self.run_image(data)["path_tables"])
        data[ptr*BLOCK+8] = 65
        report = self.run_image(data, expected=1)
        self.assertTrue(any(d["source"] == "L2" for d in report["diagnostics"]))

    def test_wrong_parent_in_both_tables(self):
        data = bytearray(IMAGE)
        for label, order in (("L", "little"), ("M","big")):
            row = row_addresses(data,label)[-1]
            data[row+6:row+8] = (3).to_bytes(2,order)
        report = self.run_image(data, expected=1)
        self.assertIn("table.path", {d["code"] for d in report["diagnostics"]})

    def test_endian_disagreement_in_tree(self):
        data = bytearray(IMAGE)
        extent = integer(data,PVD+158,4,"little")
        offset = extent*BLOCK+6
        data[offset+3] ^= 1
        report = self.run_image(data, expected=1)
        self.assertTrue(any(d["offset"] == offset and d["code"] == "field.endian"
                            for d in report["diagnostics"]))

    def test_overrun_and_unknown_format(self):
        self.assertIn("volume.truncated", {d["code"] for d in
                      self.run_image(IMAGE[:PVD+2*BLOCK], expected=1)["diagnostics"]})
        self.assertEqual(self.run_image(b"hello",expected=2)["status"], "unreadable")

    def test_unsupported_block_size(self):
        data = bytearray(IMAGE)
        data[PVD+128:PVD+132] = (1024).to_bytes(2,"little") + (1024).to_bytes(2,"big")
        self.assertEqual(self.run_image(data,expected=2)["status"], "unsupported")


if __name__ == "__main__":
    unittest.main()
