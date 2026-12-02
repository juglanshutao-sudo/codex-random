import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

import forkmap as fm

HERE = Path(__file__).resolve().parents[1]

def side(entries, payload=b"", version=0x20000):
    return (struct.pack(">II16sH", 0x51607, version, bytes(16), len(entries))
            + b"".join(struct.pack(">III", *entry) for entry in entries) + payload)


class StructuralTests(unittest.TestCase):
    def test_out_of_order_adjacent_ranges(self):
        data = side([(2, 52, 3), (9, 50, 2)], b"abXYZ")
        r = fm.parse_header(data)
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["entries"][0]["sha256"], hashlib.sha256(b"XYZ").hexdigest())

    def test_single_stream_hashes_an_interior_fork_across_blocks(self):
        payload = b"x" * (fm.MIB * 2) + b"end"
        data = side([(2, 52, len(payload)-4), (4, 50, 2)], payload)
        class Bounded(io.BytesIO):
            def read(self, count=-1):
                assert 0 <= count <= fm.MIB
                return super().read(count)
        result = fm.inspect_stream(Bounded(data), len(data))
        self.assertEqual(result["sidecar_sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(result["entries"][0]["sha256"], hashlib.sha256(data[52:-2]).hexdigest())

    def test_damaged_directory(self):
        data = side([(2, 38, 0)])[:31]
        r = fm.parse_header(data)
        self.assertIn("truncated-descriptors", r["issues"])
        self.assertEqual(r["entries"], [])

    def test_nested_overlap_and_duplicate(self):
        data = side([(2, 74, 5), (9, 75, 2), (9, 76, 1), (12, 79, 1)], b"123456")
        r = fm.parse_header(data)
        self.assertEqual([e["index"] for e in r["entries"] if "overlap" in e["issues"]], [1, 2, 3])
        self.assertNotIn("sha256", r["entries"][0])
        self.assertIn("duplicate-id", r["entries"][1]["issues"])

    def test_bounds_id_and_version(self):
        for entry, reason in [((2, 38, 1), "outside-file"), ((2, 24, 1), "inside-table"),
                              ((1, 38, 0), "data-in-sidecar"), ((0, 38, 0), "invalid-id")]:
            with self.subTest(reason=reason):
                self.assertIn(reason, fm.parse_header(side([entry]))["entries"][0]["issues"])
        self.assertIn("unsupported-version", fm.parse_header(side([], version=3))["issues"])

    def test_empty_resource_at_eof(self):
        r = fm.parse_header(side([(2, 38, 0)]))
        self.assertEqual(r["entries"][0]["sha256"], hashlib.sha256(b"").hexdigest())


class IntakeTests(unittest.TestCase):
    def test_reference_file_and_directory(self):
        r = fm.scan(HERE / "examples/file-and-directory.zip", hash_data=True)
        self.assertEqual(r["summary"]["paired"], 2)
        self.assertEqual(r["summary"]["attention"], 0)
        self.assertEqual({s["target_kind"] for s in r["sidecars"]}, {"directory", "file"})
        fork = r["sidecars"][1]["entries"][1]
        self.assertEqual(fork["length"], 14)
        self.assertEqual(fork["sha256"], "87f07e25b72461d28ccaf2e3e6b7519e60cc881880f8ca079747ac77fac881d4")

    def test_mac_metadata_layout(self):
        r = fm.scan(HERE / "examples/macosx-file3.zip", hash_data=True)
        pair, = r["sidecars"]
        self.assertEqual(pair["target"], "file3")
        self.assertEqual(pair["data_sha256"], hashlib.sha256(b"abcdefg\n").hexdigest())
        self.assertEqual(pair["entries"][0]["length"], 237)

    def test_directory_orphan_and_ambiguous(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            (p / "note").write_text("x")
            (p / "._note").write_bytes(side([]))
            (p / "__MACOSX").mkdir()
            (p / "__MACOSX/._note").write_bytes(side([]))
            (p / "._absent").write_bytes(side([]))
            r = fm.scan(p)
            self.assertEqual(sorted(s["pairing"] for s in r["sidecars"]), ["ambiguous", "ambiguous", "orphan"])

    def test_name_variants_are_hints_and_symlinks_are_unavailable(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            (p / "RÉSUMÉ").write_bytes(b"a")
            (p / "._re\u0301sume\u0301").write_bytes(side([]))
            (p / "alias").symlink_to(p / "RÉSUMÉ")
            (p / "._alias").write_bytes(side([]))
            rows = fm.scan(p)["sidecars"]
            self.assertEqual(rows[0]["pairing"], "unavailable")
            self.assertEqual(rows[1]["pairing"], "orphan")
            self.assertEqual(rows[1]["name_alternatives"], ["RÉSUMÉ"])

    def test_corrupt_compressed_member_is_local(self):
        for damaged, issue in [("._a", "sidecar-read-failed"), ("a", "data-read-failed")]:
            with self.subTest(damaged=damaged), tempfile.TemporaryDirectory() as root:
                path = Path(root, "source.zip")
                with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    for key in ["a", "b"]:
                        archive.writestr(key, b"transcript")
                        archive.writestr("._" + key, side([(2, 38, 3)], b"map"))
                with zipfile.ZipFile(path) as archive:
                    header = archive.getinfo(damaged).header_offset
                blob = bytearray(path.read_bytes())
                name_len, extra_len = struct.unpack_from("<HH", blob, header + 26)
                blob[header + 30 + name_len + extra_len] = 7  # damaged DEFLATE block
                path.write_bytes(blob)
                command = [sys.executable, str(HERE / "forkmap.py"), "scan", str(path),
                           "--hash-data", "--json", "--strict"]
                process = subprocess.run(command, capture_output=True)
                self.assertEqual(process.returncode, 1, process.stderr)
                self.assertEqual(process.stderr, b"")
                first, second = json.loads(process.stdout)["sidecars"]
                self.assertIn(issue, first["issues"])
                self.assertEqual(second["issues"], [])

    def test_cli_json_and_exit(self):
        cmd = [sys.executable, str(HERE / "forkmap.py"), "scan", str(HERE/"examples/file-and-directory.zip"), "--json"]
        p = subprocess.run(cmd, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["schema"], "fork-map/1")
