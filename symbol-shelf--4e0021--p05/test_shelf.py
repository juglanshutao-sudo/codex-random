"""Acceptance tests using real, locally compiled ELF files and one synthetic header."""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

from example.demo import build, CLI
from elfinfo import inspect


class ShelfTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="shelf-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def cli(self, *args, code=0):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", DEBUGINFOD_URLS="")
        p = subprocess.run([sys.executable, str(CLI), *args], cwd=self.root, env=env,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, (p.stderr, p.stdout))
        return json.loads(p.stdout) if p.stdout else p.stderr

    def pack(self, candidates, out="shelf", code=0, releases=("a/meter",)):
        return self.cli("pack", "--binary", *releases, "--candidate", *candidates,
                        "--out", out, code=code)

    def test_batch_parse_errors_identify_each_input(self):
        build(self.root, "a")
        (self.root / "broken.debug").write_bytes(b"bad")
        result = self.pack(["broken.debug", "missing.debug", "a/meter.debug"], code=2)
        self.assertEqual({r["path"] for r in result["input_errors"]}, {"broken.debug", "missing.debug"})
        self.assertTrue(all(r["role"] == "candidate" for r in result["input_errors"]))
        self.assertFalse((self.root / "shelf").exists())

    def test_verify_relocated_bundle_including_unreferenced_artifacts(self):
        build(self.root, "a")
        row = self.pack(["a/meter.debug"])["entries"][0]
        root = self.root / "shelf"
        self.assertEqual(self.cli("verify", "--shelf", str(root))["checked_members"], 1)
        (root / "extra.debug").write_bytes(b"extra")
        member = root / row["member"]
        member.write_bytes(member.read_bytes() + b"altered")
        result = self.cli("verify", "--shelf", str(root), code=1)
        self.assertEqual({e["issue"] for e in result["issues"]}, {"checksum_mismatch","unlisted_file"})

    def test_verify_requires_release_fingerprint(self):
        build(self.root, "a")
        manifest = self.pack(["a/meter.debug"])
        del manifest["entries"][0]["binary_sha256"]
        (self.root / "shelf/manifest.json").write_text(json.dumps(manifest))
        self.assertIn("invalid release fingerprint", self.cli("verify", "--shelf", "shelf", code=2))

    def test_correct_and_changed_crc_with_same_build_id(self):
        addr = build(self.root, "a")
        good = self.root / "a/meter.debug"
        altered = self.root / "altered"
        altered.write_bytes(good.read_bytes() + b"changed")
        self.assertEqual(inspect(good).build_id, inspect(altered).build_id)
        report = self.pack(["altered"], code=2)
        self.assertEqual(report["entries"][0]["candidates"][0]["reason"], "debuglink CRC differs")
        self.assertFalse((self.root / "shelf").exists())
        self.pack(["altered", "a/meter.debug"])
        good.unlink()
        shutil.move(self.root / "shelf", self.root / "relocated")
        r = self.cli("resolve", "--shelf", "relocated", "--binary", "a/meter", addr, "0", code=1)
        self.assertEqual((r[0]["function"], r[0]["source"]), ("scale_ticks", "/src/meter.c:4"))
        self.assertFalse(r[1]["resolved"])

    def test_id_only_duplicates_and_ambiguity(self):
        build(self.root, "a", with_link=False)
        good = self.root / "a/meter.debug"
        alias = self.root / "alias"
        shutil.copyfile(good, alias)
        self.assertEqual(self.pack(["a/meter.debug", "alias"])["entries"][0]["status"], "matched")
        alias.write_bytes(alias.read_bytes() + b"different")
        result = self.pack(["alias", "a/meter.debug"], out="bad", code=2)
        self.assertEqual(result["entries"][0]["status"], "ambiguous")
        self.assertFalse((self.root / "bad").exists())

    def test_crc_only_requires_name_and_resolves(self):
        addr = build(self.root, "a", use_id=False)
        good = self.root / "a/meter.debug"
        good.rename(self.root / "renamed")
        row = self.pack(["renamed"], code=2)["entries"][0]
        self.assertEqual(row["candidates"][0]["reason"], "debuglink basename differs")
        (self.root / "renamed").rename(good)
        row = self.pack(["a/meter.debug"])["entries"][0]
        self.assertTrue(row["member"].startswith("by-sha256/"))
        self.assertEqual(self.cli("resolve", "--shelf", "shelf", "--binary", "a/meter", addr)[0]["source"], "/src/meter.c:4")

    def test_wrong_release_fingerprint_and_member_tamper(self):
        addr = build(self.root, "a")
        build(self.root, "b", factor=8)
        result = self.pack(["a/meter.debug"], releases=["a/meter", "b/meter"], code=2)
        self.assertEqual([row["status"] for row in result["entries"]], ["matched", "unmatched"])
        self.assertFalse((self.root / "shelf").exists())
        row = self.pack(["a/meter.debug"])["entries"][0]
        self.assertIn("fingerprint absent", self.cli("resolve", "--shelf", "shelf", "--binary", "b/meter", addr, code=2))
        member = self.root / "shelf" / row["member"]
        member.write_bytes(member.read_bytes() + b"changed")
        self.assertIn("integrity", self.cli("resolve", "--shelf", "shelf", "--binary", "a/meter", addr, code=2))

    def test_missing_id_stripped_candidate_and_malformed(self):
        build(self.root, "a", use_id=False, with_link=False)
        self.assertEqual(self.pack(["a/meter.debug"], code=2)["entries"][0]["status"], "no_identifiers")
        build(self.root, "b")
        row = self.pack(["b/meter"], releases=["b/meter"], code=2)["entries"][0]
        self.assertEqual(row["candidates"][0]["reason"], "no DWARF line section")
        (self.root / "broken").write_bytes(b"ELF?")
        self.assertIn("truncated", self.pack(["broken"], code=2)["input_errors"][0]["reason"])
        self.assertFalse((self.root / "shelf").exists())

    def test_existing_destination_is_preserved(self):
        (self.root / "shelf").mkdir()
        self.assertIn("already exists", self.pack(["not-even-read"], code=2))

    def test_big_endian_elf32_debuglink_crc(self):
        # Independent fixed-width layout; checks target byte order and padding.
        names = b"\0.shstrtab\0.gnu_debuglink\0"
        payload = b"x.dbg\0\0\0" + struct.pack(">I", 0xfedcba98)
        table = 96
        header = b"\x7fELF\x01\x02\x01" + bytes(9) + struct.pack(
            ">HHIIIIIHHHHHH", 2, 20, 1, 0, 0, table, 0, 52, 0, 0, 40, 3, 1)
        body = (header + names + payload).ljust(table, b"\0")
        sec1 = struct.pack(">10I", 1, 3, 0, 0, len(header), len(names), 0, 0, 1, 0)
        sec2 = struct.pack(">10I", 11, 1, 0, 0, len(header) + len(names), len(payload), 0, 0, 4, 0)
        path = self.root / "minimal-be32"
        path.write_bytes(body + bytes(40) + sec1 + sec2)
        artifact = inspect(path)
        self.assertEqual((artifact.debuglink, artifact.expected_crc), ("x.dbg", 0xfedcba98))
        self.assertEqual(artifact.crc, zlib.crc32(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
