"""Exercise the opt-in export through the public CLI and inspect the actual RIFF bytes."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
BANK = ROOT / "examples" / "estuary-bank"


def chunks(file):
    raw = file.read_bytes()
    signature, length, form = struct.unpack_from("<4sI4s", raw)
    assert (signature, length, form) == (b"RIFF", len(raw) - 8, b"WAVE")
    offset = 12
    result = {}
    while offset < len(raw):
        tag, size = struct.unpack_from("<4sI", raw, offset)
        assert tag not in result
        offset += 8
        result[tag] = raw[offset:offset + size]
        offset += size + size % 2
    assert offset == len(raw)
    return result


class SurgeExport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "Estuary.wav"

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "table_reed.py"), *map(str, args)],
            capture_output=True, text=True,
        )

    def assert_exact_export(self, bank, count, size):
        process = self.cli("export-surge", bank, self.output)
        self.assertEqual(process.returncode, 0, process.stderr)
        original = chunks(bank / "packed.wav")
        exported = chunks(self.output)
        if count > 1:
            self.assertEqual(exported[b"cue "], original[b"cue "])
        else:
            self.assertIn(b"cue ", original)
            self.assertNotIn(b"cue ", exported)
        self.assertEqual(struct.unpack("<II", exported[b"srge"]), (1, size))
        self.assertEqual(struct.unpack("<I", exported[b"fact"]), (count * size,))
        self.assertEqual(struct.unpack_from("<HHIIHH", exported[b"fmt "]), (3, 1, 48000, 192000, 4, 32))
        source = original[b"data"]
        expected = [int.from_bytes(source[i:i + 3], "little", signed=True) / (1 << 23)
                    for i in range(0, len(source), 3)]
        self.assertEqual(len(expected), count * size)
        self.assertEqual(struct.unpack(f"<{count * size}f", exported[b"data"]), tuple(expected))
        for frame in range(count):
            begin = 3 * frame * size
            self.assertEqual(source[begin:begin + 3 * size], chunks(bank / "frames" / f"{frame:03}.wav")[b"data"])

    def test_estuary_exact_and_bank_immutable(self):
        bank = self.root / "bank"
        shutil.copytree(BANK, bank)
        before = {p.relative_to(bank): p.read_bytes() for p in bank.rglob("*") if p.is_file()}
        self.assert_exact_export(bank, 17, 1024)
        self.assertEqual(before, {p.relative_to(bank): p.read_bytes() for p in bank.rglob("*") if p.is_file()})
        self.assertNotEqual(self.cli("export-surge", bank, bank / "packed.wav").returncode, 0)
        original_output = self.output.read_bytes()
        self.assertNotEqual(self.cli("export-surge", bank, self.output).returncode, 0)
        self.assertEqual(self.output.read_bytes(), original_output)
        self.assertEqual((bank / "packed.wav").read_bytes(), before[Path("packed.wav")])

    def test_geometry_from_non_estuary_bank(self):
        recipe = json.loads((BANK / "recipe.json").read_text())
        recipe["size"] = 256
        src = self.root / "recipe.json"
        src.write_text(json.dumps(recipe))
        bank = self.root / "bank"
        build = self.cli("build", src, bank, "--frames", 5)
        self.assertEqual(build.returncode, 0, build.stderr)
        self.assert_exact_export(bank, 5, 256)

    def test_invalid_source_leaves_no_output(self):
        bank = self.root / "bad"
        shutil.copytree(BANK, bank)
        (bank / "frames" / "001.wav").write_bytes((bank / "frames" / "002.wav").read_bytes())
        process = self.cli("export-surge", bank, self.output)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("frame 1 differs", process.stderr)
        self.assertFalse(self.output.exists())

    def test_single_cycle_uses_explicit_length_without_ambiguous_cue(self):
        recipe = {"format": "table-reed/1", "name": "Solo", "size": 64,
                  "keys": [{"at": 0, "name": "Sine", "partials": [[1, 1, 0]]}]}
        source = self.root / "solo.json"
        source.write_text(json.dumps(recipe))
        bank = self.root / "solo"
        build = self.cli("build", source, bank)
        self.assertEqual(build.returncode, 0, build.stderr)
        self.assert_exact_export(bank, 1, 64)
