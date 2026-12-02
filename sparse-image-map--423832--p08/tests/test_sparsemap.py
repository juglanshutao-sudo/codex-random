import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

import sparsemap as sm

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "release.simg"
CHECKED = ROOT / "examples" / "checked.simg"


def cli(action, path, *args):
    return subprocess.run([sys.executable, str(ROOT / "sparsemap.py"), action, str(path),
                           *map(str, args)], capture_output=True, timeout=8)


def records(result):
    return [json.loads(line) for line in result.stdout.splitlines()]


def parse(data):
    return list(sm.Image(io.BytesIO(data)).records())


class SparseTests(unittest.TestCase):
    def test_real_libsparse_file(self):
        rows = parse(DEMO.read_bytes())
        self.assertEqual([(r.kind, r.start, r.blocks) for r in rows],
                         [("RAW", 0, 1), ("FILL", 1, 2), ("DONT_CARE", 3, 3), ("RAW", 6, 1)])
        self.assertEqual(records(cli("locate", DEMO, 2, "--count", 5, "--json"))[-1]
                         ["match_file_offset"], 4176)

    def test_bounded_read(self):
        pattern = bytes.fromhex("78563412")
        self.assertEqual(cli("read", DEMO, 4097, 9).stdout, (pattern * 3)[1:10])
        r = cli("read", DEMO, 12286, 5)
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"file 0x1038", r.stderr)
        self.assertEqual(cli("read", DEMO, 12286, 5, "--holes", "zero").stdout,
                         pattern[2:] + bytes(3))
        self.assertEqual(cli("read", DEMO, 28672, 0).returncode, 0)
        self.assertEqual(cli("read", DEMO, 28672, 1).returncode, 2)
        self.assertEqual(cli("read", DEMO, 0, 5, "--max-bytes", 4).returncode, 2)

    def test_full_checks(self):
        rows = records(cli("verify", CHECKED, "--require-full", "--json"))
        self.assertEqual([r["end_block"] for r in rows[:-1]], [3, 7, 7])
        self.assertEqual([r["status"] for r in rows[:-1]], ["match"] * 3)
        self.assertEqual(rows[-1]["checksum_coverage"], "full")
        self.assertEqual(rows[-1]["zero_view_crc32"], "f910ff8b")

    def test_missing_and_corrupt_checks(self):
        self.assertEqual(cli("verify", DEMO, "--require-full").returncode, 1)
        data = bytearray(CHECKED.read_bytes())
        data[41] ^= 1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.simg"
            path.write_bytes(data)
            result = cli("verify", path, "--json")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(records(result)[-1]["mismatches"], 3)

    def test_header_extensions_and_minor(self):
        h = sm.HEADER.pack(0xed26ff3a, 1, 17, 35, 16, 4, 1, 1, 0)
        c = sm.CHUNK.pack(0xcac1, 0, 1, 20)
        [row] = parse(h + b"abcdefg" + c + b"1234DATA")
        self.assertEqual((row.header, row.payload), (35, 51))

    def test_malformed_fields(self):
        data = DEMO.read_bytes()
        for offset, pack, value in [
            (0, "I", 7), (4, "H", 2), (8, "H", 16), (10, "H", 2),
            (12, "I", 3), (16, "I", 8), (28, "H", 0xffff), (36, "I", 0),
        ]:
            with self.subTest(offset=offset):
                bad = bytearray(data)
                struct.pack_into("<" + pack, bad, offset, value)
                with self.assertRaisesRegex(sm.AuditError, f"file 0x{offset:x}:"):
                    parse(bad)
        with self.assertRaisesRegex(sm.AuditError, "trailing"):
            parse(data + b"x")
        with self.assertRaisesRegex(sm.AuditError, "EOF"):
            parse(data[:-1])

    def test_corrupt_trailer_never_releases_a_partial_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trailing.simg"
            path.write_bytes(CHECKED.read_bytes() + b"X")
            for command, args in [("map", []), ("locate", [0]), ("verify", [])]:
                with self.subTest(command=command):
                    result = cli(command, path, *args, "--json")
                    self.assertEqual((result.returncode, result.stdout), (2, b""))
                    self.assertIn(b"trailing bytes", result.stderr)

    def test_validation_before_binary_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.simg"
            path.write_bytes(DEMO.read_bytes()[:-1])
            result = cli("read", path, 0, 6)
        self.assertEqual((result.returncode, result.stdout), (2, b""))


if __name__ == "__main__":
    unittest.main()
