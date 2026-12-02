import hashlib
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import delta_vellum as v


def header(old, new):
    return (b"VLM1" + len(old).to_bytes(4, "big") + len(new).to_bytes(4, "big")
            + hashlib.sha256(old).digest() + hashlib.sha256(new).digest())


class CodecTests(unittest.TestCase):
    def test_wire_vector(self):
        old = bytes(range(128))
        target = b"XYZ" + old[32:96]
        program = bytes.fromhex("41 00000003 58595a 43 00000020 00000040")
        gold = header(old, target) + program
        self.assertEqual(v.make(old, target), gold)
        self.assertEqual(v.process(gold, old)[0], target)

    def test_short_and_empty_recipes(self):
        for old, new in [(b"", b""), (b"a", b""), (b"", b"b"), (b"k", b"k")]:
            recipe = header(old, new) + (b"A\0\0\0\1" + new if new else b"")
            self.assertEqual(v.make(old, new), recipe)
            self.assertEqual(v.process(recipe, old)[0], new)

    def test_rolling(self):
        data = random.Random(42).randbytes(501)
        key = v.checksum(data[:32])
        for i in range(1, len(data) - 31):
            key = v.roll(*key, data[i - 1], data[i + 31])
            block = data[i:i + 32]
            self.assertEqual(key, (sum(block) % 65536,
                                   sum(sum(block[:k]) for k in range(1, 33)) % 65536))

    def test_seeded_edits_both_directions(self):
        rng = random.Random(89206)
        for _ in range(350):
            old = rng.randbytes(rng.randrange(700))
            a, b = sorted(rng.choices(range(len(old) + 1), k=2))
            new = old[b:] + rng.randbytes(rng.randrange(45)) + old[a:b] + old[:a]
            for base, final in [(old, new), (new, old)]:
                blob = v.make(base, final)
                self.assertEqual(v.process(blob, base)[0], final)

    def test_checksum_collision_never_substitutes(self):
        x = bytes([20] * 32)
        y = bytes([21, 18, 21] + [20] * 29)
        self.assertEqual(v.checksum(x), v.checksum(y))
        self.assertEqual(v.process(v.make(x, y), x)[1]["copied_bytes"], 0)

    def test_repetitive_and_index_budget(self):
        base = b"X" * (3 * 1024 * 1024)
        self.assertEqual(max(map(len, v.anchors(base).values())), 4)
        new = b"-" + base + b"+"
        blob = v.make(base, new)
        self.assertLess(len(blob), 128)
        self.assertEqual(v.process(blob, base)[0], new)

    def test_truncation_and_corruption(self):
        old = bytes(range(64))
        target = b"!" + old
        blob = v.make(old, target)
        for end in range(len(blob)):
            with self.assertRaises(v.PatchError):
                v.process(blob[:end], old)
        for offset in (0, 11, 12, 44, 81):
            changed = bytearray(blob)
            changed[offset] ^= 1
            with self.assertRaises(v.PatchError):
                v.process(bytes(changed), old)
        with self.assertRaisesRegex(v.PatchError, "source"):
            v.process(blob, old[::-1])

    def test_invalid_instructions(self):
        head = header(b"old", b"X")
        bad = [b"?", b"A\0\0\0\0", b"A\0\0\0\2AB", b"A\0\0\0\1X!",
               b"C" + struct.pack(">II", 3, 1), b"C" + struct.pack(">II", 0, 0)]
        for body in bad:
            with self.subTest(body=body), self.assertRaises(v.PatchError):
                v.process(head + body, b"old")

    def test_declared_size_limit(self):
        blob = bytearray(v.make(b"", b""))
        blob[8:12] = b"\xff" * 4
        with self.assertRaises(v.PatchError):
            v.process(blob)

    def test_cli_reopen_preserve_and_alias(self):
        script = str(Path(v.__file__).resolve())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "old").write_bytes(bytes(range(256)))
            (root / "new").write_bytes(b"X" + bytes(range(256)))
            def cli(*args, success=True):
                p = subprocess.run([sys.executable, "-B", script, *args], cwd=root,
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, 0 if success else 2, p.stderr)
                return p
            cli("make", "old", "new", "p")
            cli("inspect", "p")
            cli("apply", "old", "p", "out")
            self.assertEqual((root / "out").read_bytes(), (root / "new").read_bytes())
            os.link(root / "old", root / "alias")
            cli("apply", "old", "p", "alias", success=False)
            original = (root / "out").read_bytes()
            (root / "p").write_bytes((root / "p").read_bytes()[:-1])
            cli("apply", "old", "p", "out", success=False)
            self.assertEqual((root / "out").read_bytes(), original)
            self.assertFalse(list(root.glob(".vellum-*")))

    def test_failed_replace_cleans_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "dest"
            dest.write_bytes(b"original")
            with patch.object(v.os, "replace", side_effect=OSError("I/O error")):
                with self.assertRaises(OSError):
                    v.publish(dest, b"updated", [])
            self.assertEqual(dest.read_bytes(), b"original")
            self.assertEqual(list(dest.parent.iterdir()), [dest])


if __name__ == "__main__":
    unittest.main()
