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


    def test_same_wrong_order_in_both_tables(self):
        # Reproduce the independent review: subtree links and extents still match.
        data = bytearray(IMAGE)
        for label, order in (("L", "little"), ("M", "big")):
            _, maps, notes, north = row_addresses(data, label)
            data[maps:north] = data[notes:north] + data[maps:notes]
            data[north+6:north+8] = (3).to_bytes(2, order)
        report = self.run_image(data, expected=1)
        faults = [d for d in report["diagnostics"] if d["code"] == "table.order"]
        self.assertEqual({d["source"] for d in faults}, {"L", "M"})
        for d in faults:
            self.assertEqual(d["path"], "/MAPS")
            self.assertEqual(d["related"]["path"], "/NOTES")
            self.assertEqual(d["related"]["field"], "identifier")
            self.assertEqual(data[d["offset"]:d["offset"]+4], b"MAPS")
            offset = d["related"]["offset"]
            self.assertEqual(data[offset:offset+5], b"NOTES")

    def test_level_takes_priority_over_name(self):
        data = bytearray(IMAGE)
        for label in ("L", "M"):
            _, maps, notes, north = row_addresses(data, label)
            end = north + 14
            data[notes:end] = data[north:end] + data[notes:north]
        report = self.run_image(data, expected=1)
        order = [d for d in report["diagnostics"] if d["code"] == "table.order"]
        self.assertEqual({d["related"]["field"] for d in order}, {"parent number"})
        self.assertTrue(all("level" in d["detail"] for d in order))

    def test_field_witness_connects_directory_offset(self):
        data = bytearray(IMAGE)
        row = row_addresses(data, "M")[1]
        data[row+5] ^= 1
        issues = self.run_image(data, expected=1)["diagnostics"]
        extent = next(d for d in issues if d["code"] == "table.extent")
        ref = extent["related"]
        self.assertEqual((ref["source"], ref["path"], ref["field"]), ("directory", "/MAPS", "extent LBA"))
        self.assertEqual(integer(data,ref["offset"],4,"little"), 24)
        self.assertEqual(integer(data,extent["offset"],4,"big"), 25)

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


    def test_independent_multisector_directory_and_tables(self):
        wide = gzip.decompress((ROOT / "demo/wide-disc.iso.gz").read_bytes())
        report = self.run_image(wide)
        nodes = {d["path"]: d for d in report["directories"]}
        self.assertEqual((len(nodes), report["file_records"]), (193, 2))
        self.assertEqual(report["path_tables"], {"L": 193, "M": 193})
        self.assertEqual(nodes["/"]["size"], 4 * BLOCK)
        self.assertEqual(nodes["/F189"]["record_offset"]//BLOCK - nodes["/"]["extent_lba"], 3)
        for label in ("L", "M"):
            rows = row_addresses(wide, label)
            self.assertTrue(any(p//BLOCK != (p+8+wide[p]-1)//BLOCK for p in rows))
        # Alter one late directory field while leaving both two-sector tables intact.
        data = bytearray(wide)
        at = nodes["/F189"]["record_offset"] + 6
        data[at+3] ^= 1
        issues = self.run_image(data, expected=1)["diagnostics"]
        d = next(d for d in issues if d["code"] == "field.endian")
        self.assertEqual((d["offset"], d["related"]["offset"]), (at, at-4))
        self.assertEqual(d["path"], "/F189")

    def test_order_by_parent_with_equal_child_identifiers(self):
        data = bytearray(gzip.decompress((ROOT / "demo/wide-disc.iso.gz").read_bytes()))
        for label in ("L", "M"):
            a, b = row_addresses(data, label)[-2:]
            size = b - a
            self.assertEqual(data[a+8:a+12], data[b+8:b+12])
            data[a:b+size] = data[b:b+size] + data[a:b]
        report = self.run_image(data, expected=1)
        order = [d for d in report["diagnostics"] if d["code"] == "table.order"]
        self.assertEqual(len(order), 2)
        self.assertTrue(all("by parent number" in d["detail"] for d in order))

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
