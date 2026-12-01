import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from probe import run as probe

CLI = Path(__file__).with_name("salvage.py")


class SalvageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.payload = self.root / "input.bin"
        self.archive = self.root / "set"
        self.output = self.root / "out"
        self.parts = [self.archive / f"shard-{i:03}.bin" for i in range(5)]

    def cli(self, *args, rc=0):
        result = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(result.returncode, rc, result.stderr + result.stdout)
        return json.loads(result.stdout) if rc == 0 else result.stderr

    def encode(self, data):
        self.payload.write_bytes(data)
        self.cli("encode", self.payload, self.archive, "-k", 3, "-m", 2)

    def test_oracle(self):
        probe()

    def test_mixed_damage_roundtrip(self):
        data = bytes(range(255)) + b"\0\0"
        self.encode(data)
        previous = [p.read_bytes() for p in self.parts]
        self.parts[0].unlink()
        self.parts[3].write_bytes(b"?" * len(previous[3]))
        status = self.cli("inspect", self.archive)
        self.assertEqual((status["missing"], status["corrupt"]), ([0], [3]))
        self.cli("recover", self.archive, self.output)
        self.assertEqual(self.output.read_bytes(), data)
        repaired = self.root / "rebuilt"
        self.cli("repair", self.archive, repaired)
        self.assertEqual(previous, [(repaired / p.name).read_bytes() for p in self.parts])
        self.assertFalse(self.parts[0].exists())
        self.assertNotEqual(self.parts[3].read_bytes(), previous[3])

    def test_inaccessible_surplus_shard_does_not_prevent_recovery(self):
        if os.geteuid() == 0:
            self.skipTest("root can bypass mode 000")
        data = bytes(range(59))
        self.encode(data)
        self.parts[3].chmod(0)
        try:
            report = self.cli("inspect", self.archive)
            self.assertEqual(report["unreadable"], [3])
            self.cli("recover", self.archive, self.output)
            self.assertEqual(self.output.read_bytes(), data)
        finally:
            self.parts[3].chmod(0o600)

    def test_v1_archive_vector_and_byte_stable_writer(self):
        fixture = Path(__file__).parent / "examples/v1-archive-vector.json"
        vector = json.loads(fixture.read_text())
        self.encode(bytes.fromhex(vector["source_hex"]))
        self.assertEqual((self.archive / "manifest.json").read_text(), vector["manifest"])
        self.assertEqual([p.read_bytes().hex() for p in self.parts], vector["shards"])
        # An old directory with just one systematic and both parity members.
        legacy = self.root / "legacy"
        legacy.mkdir()
        (legacy / "manifest.json").write_text(vector["manifest"])
        for i in (2, 3, 4):
            (legacy / self.parts[i].name).write_bytes(bytes.fromhex(vector["shards"][i]))
        self.cli("recover", legacy, self.output)
        self.assertEqual(self.output.read_bytes(), bytes.fromhex(vector["source_hex"]))

    def test_multilane_parity_only_repair_preserves_rows(self):
        data = os.urandom(3 * 131072 + 7) + b"\0\0"
        self.payload.write_bytes(data)
        self.cli("encode", self.payload, self.archive, "-k", 3, "-m", 3)
        old = {p.name: p.read_bytes() for p in self.archive.iterdir()}
        for p in self.parts[:3]:
            p.unlink()
        self.cli("repair", self.archive, self.output)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, old)

    def test_empty(self):
        self.encode(b"")
        self.parts[1].unlink()
        self.parts[2].unlink()
        self.cli("recover", self.archive, self.output)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_insufficient_and_existing(self):
        self.encode(b"hello")
        self.cli("recover", self.archive, self.payload, rc=2)
        self.assertEqual(self.payload.read_bytes(), b"hello")
        for p in self.parts[:3]:
            p.unlink()
        self.cli("recover", self.archive, self.output, rc=2)
        self.assertFalse(self.output.exists())
        self.cli("repair", self.archive, self.output, rc=2)
        self.assertFalse(self.output.exists())

    def test_manifest(self):
        self.encode(b"abcdefg")
        path = self.archive / "manifest.json"
        original = json.loads(path.read_text())
        for key, value in [("length", 5), ("k", True), ("shard_sha256", ["../a"]), ("sha256", "0" * 64)]:
            with self.subTest(key=key):
                meta = {**original, key: value}
                path.write_text(json.dumps(meta))
                self.cli("recover", self.archive, self.output, rc=2)
                self.assertFalse(self.output.exists())
        # Internally inconsistent parity even with matching envelope and part digest.
        meta = original
        self.parts[4].write_bytes(b"BAD")
        meta["shard_sha256"][4] = hashlib.sha256(b"BAD").hexdigest()
        del meta["manifest_sha256"]
        meta["manifest_sha256"] = hashlib.sha256(json.dumps(meta, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        path.write_text(json.dumps(meta))
        self.cli("repair", self.archive, self.output, rc=2)
        self.assertFalse(self.output.exists())

    def test_destinations(self):
        self.encode(b"xyz")
        self.output.mkdir()
        self.cli("repair", self.archive, self.output, rc=2)
        self.cli("encode", self.payload, self.output, rc=2)
        self.assertEqual(list(self.output.iterdir()), [])
        self.parts[2].unlink()
        self.cli("recover", self.archive, self.parts[2], rc=2)
        self.assertFalse(self.parts[2].exists())
        link = self.root / "link"
        link.symlink_to(self.root / "absent")
        self.cli("recover", self.archive, link, rc=2)
        self.assertTrue(link.is_symlink())


if __name__ == "__main__":
    unittest.main()
