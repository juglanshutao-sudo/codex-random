"""Deterministic positive, negative and command-line tests (standard library)."""
import itertools
import random
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rans import FrameError, LOW, MAX_RAW, decode, pack, parse, quantize, unpack

# With p=1 the output symbol is the low bit of the state. Read the diagram
# in README from left to right to derive this message from the three digits.
MESSAGE = b"AABAABABBAABABBBAAABABBA"
VECTOR = bytes.fromhex(
    "524e533101000200180000000300000000008000410100420100d27434aa720c4640ea4fa8"
)


def seal(body):
    return body + struct.pack("<I", zlib.crc32(body))


def changed(offset, value):
    frame = bytearray(VECTOR[:-4])
    frame[offset:offset + len(value)] = value
    return seal(frame)


class CodecTests(unittest.TestCase):
    def test_reference_vector_with_nonpalindromic_side_stream(self):
        self.assertEqual(pack(MESSAGE, 1), VECTOR)
        self.assertEqual(unpack(VECTOR), MESSAGE)
        self.assertEqual((ROOT / "examples" / "bits.rns").read_bytes(), VECTOR)
        rows = []
        decode(parse(VECTOR), rows.append, 0, 24)
        self.assertEqual([(r["index"], r["refill"]) for r in rows if r["refill"]],
                         [(0, "d2"), (8, "74"), (16, "34")])
        self.assertEqual(rows[-1]["next"], LOW)

    def test_exhaustive_and_quantization(self):
        for n in range(7):
            for word in itertools.product(range(3), repeat=n):
                raw = bytes(word)
                self.assertEqual(unpack(pack(raw, 2)), raw)
        self.assertEqual(quantize(b"cba", 2), {97: 2, 98: 1, 99: 1})
        self.assertEqual(quantize(b"aaaa", 15), {97: 32768})
        with self.assertRaisesRegex(ValueError, "too small"):
            pack(b"abc", 1)

    def test_files_and_distributions(self):
        rng = random.Random(20261202)
        inputs = [bytes(range(256)), bytes(rng.randrange(256) for _ in range(20003)),
                  b"x" * 50000, (ROOT / "examples" / "shift.txt").read_bytes(),
                  (ROOT / "rans.py").read_bytes()]
        for raw in inputs:
            for bits in (8, 12, 15):
                frame = pack(raw, bits)
                self.assertEqual(unpack(frame), raw)
                self.assertEqual(frame, pack(raw, bits))

    def test_two_byte_refill_one_step(self):
        # The rare symbol forces two refills in one transition at high precision.
        rng = random.Random(1201)
        data = bytes(0 if rng.randrange(1000) else 1 for _ in range(30000))
        rows = []
        self.assertEqual(decode(parse(pack(data, 15)), rows.append, 0, len(data)), data)
        both = [r for r in rows if len(r["refill"]) == 4]
        self.assertTrue(both)
        for row in both:
            self.assertEqual(row["next"], row["inverse"] * 65536 + int(row["refill"], 16))

    def test_every_truncation_and_single_bit_corruption(self):
        for n in range(len(VECTOR)):
            with self.assertRaises(FrameError):
                unpack(VECTOR[:n])
        for i in range(len(VECTOR) * 8):
            damaged = bytearray(VECTOR)
            damaged[i // 8] ^= (1 << (i % 8))
            with self.assertRaises(FrameError):
                unpack(damaged)
        with self.assertRaises(FrameError):
            unpack(VECTOR + b"!")

    def test_semantic_errors_even_with_refreshed_frame_checksum(self):
        cases = [
            (changed(0, b"RNS2"), "version"),
            (changed(4, b"\x10"), "precision"),
            (changed(5, b"\x01"), "flags"),
            (changed(6, struct.pack("<H", 3)), "cardinality"),
            (changed(8, struct.pack("<I", MAX_RAW + 1)), "limit"),
            (changed(16, struct.pack("<I", LOW - 1)), "interval"),
            (changed(20, b"B"), "ascend"),
            (changed(21, bytes(2)), "positive"),
            (changed(21, b"\x02\x00"), "total"),
            (changed(8, struct.pack("<I", 25)), "exhausted"),
            (changed(8, struct.pack("<I", 16)), "unused"),
            (changed(8, struct.pack("<I", 23)), "terminal"),
            (changed(26, bytes.fromhex("3474d2")), "terminal"),
            (changed(26, bytes.fromhex("74d234")), "content CRC32"),
        ]
        for frame, reason in cases:
            with self.subTest(reason=reason), self.assertRaisesRegex(FrameError, reason):
                unpack(frame)

    def test_cli_atomic_rejection_and_real_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            temp = Path(folder)
            original = ROOT / "examples" / "shift.txt"
            artifact, output = temp / "frame", temp / "out"
            def run(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "run.py"), *args],
                                      text=True, capture_output=True)
            self.assertEqual(run("pack", original, artifact).returncode, 0)
            self.assertEqual(run("unpack", artifact, output).returncode, 0)
            self.assertEqual(output.read_bytes(), original.read_bytes())
            self.assertEqual(artifact.read_bytes(), (ROOT / "examples" / "shift.rns").read_bytes())
            artifact.write_bytes(artifact.read_bytes()[:-1])
            failed = run("unpack", artifact, output)
            self.assertEqual(failed.returncode, 2)
            self.assertIn("lengths", failed.stderr)
            self.assertEqual(output.read_bytes(), original.read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
