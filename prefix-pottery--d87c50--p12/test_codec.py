import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from zlib import crc32

from codec import HEADER, canonical, pack, unpack


def frame(rows, cap, raw_size, bits, payload, checksum=0):
    return (HEADER.pack(b"PPF1", cap, len(rows), raw_size, bits, checksum)
            + bytes(value for pair in rows for value in pair) + payload)


class CodecTests(unittest.TestCase):
    def test_published_canonical_vector(self):
        widths = dict(enumerate([3, 3, 3, 3, 3, 2, 4, 4]))
        codes = canonical(widths, 4)
        self.assertEqual([f"{codes[s]:0{widths[s]}b}" for s in widths],
                         "010 011 100 101 110 00 1110 1111".split())
        # Symbols 5, 7, 0 have bits 00 1111 010, then seven zero pad bits.
        packet = frame(widths.items(), 4, 3, 9, bytes.fromhex("3d00"), crc32(bytes([5, 7, 0])))
        self.assertEqual(unpack(packet)[0], bytes([5, 7, 0]))

    def test_exact_roundtrip(self):
        rng = random.Random(460)
        for data, cap in [(b"", 1), (b"X"*11, 1), (b"ABABBAA", 1),
                          (bytes(range(256))*4, 8), (rng.randbytes(8001), 16)]:
            packet, info = pack(data, cap)
            recovered, decoded = unpack(packet)
            self.assertEqual(data, recovered)
            self.assertEqual(info, decoded)
            self.assertEqual(info["payload_bits"], sum(row["cost_bits"] for row in info["symbols"]))
            self.assertEqual(info["frame_bytes"], len(packet))
        with self.assertRaisesRegex(ValueError, "absent"):
            pack(b"BA", 4, {65: 5})
        for data in (b"", b"ABAC"):
            packet, _ = pack(data, 3, dict(enumerate([0]*65 + [2, 3, 5, 7])))
            self.assertEqual(unpack(packet)[0], data)

    def test_invalid_frames(self):
        good, _ = pack(b"ABBAA", 2)
        fixtures = {
            "short header": good[:12],
            "magic": b"PPF2" + good[4:],
            "cap": good[:4] + b"\0" + good[5:],
            "too many": good[:5]+bytes.fromhex("0101")+good[7:],
            "truncated table": good[:HEADER.size + 1],
            "truncated payload": good[:-1],
            "trailing bytes": good + b"\0",
            "out of order": frame([(3, 1), (2, 1)], 2, 2, 2, b"\0"),
            "duplicate": frame([(2, 1), (2, 1)], 2, 2, 2, b"\0"),
            "zero width": frame([(3, 0)], 2, 1, 1, b"\0"),
            "over cap": frame([(3, 3)], 2, 1, 1, b"\0"),
            "oversubscribed": frame([(0, 1), (1, 1), (2, 1)], 2, 2, 2, b"\0"),
            "incomplete": frame([(0, 2), (1, 2)], 2, 2, 4, b"\0"),
            "empty book": frame([], 2, 1, 1, b"\0"),
            "singleton width": frame([(3, 2)], 2, 2, 4, b"\0"),
            "singleton bit": frame([(3, 1)], 2, 1, 1, b"\x80", crc32(b"\3")),
            "bad padding": good[:-1] + bytes([good[-1] | 1]),
            "short code": frame([(0,1), (1,2), (2,2)], 2, 1, 1, b"\x80"),
            "impossible size": frame([(0,1), (1,1)], 1, 2**63, 8, b"\0"),
            "count mismatch": frame([(0,1), (1,2), (2,2)], 2, 1, 2, b"\0"),
            "checksum": good[:-1]+bytes([good[-1] ^ 128]),
        }
        for name, packet in fixtures.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                unpack(packet)

    def test_cli(self):
        cli = str(Path(__file__).with_name("prefix.py").resolve())
        def run(*args):
            return subprocess.run([sys.executable, "-B", cli, *args], capture_output=True)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, blob, restored, model = (root / n for n in ("raw", "frame", "restored", "counts"))
            src.write_bytes(b"ABABAAC")
            model.write_text('{"41":4,"42":2,"43":1}')
            for args in [("book", model, "--max-bits", "2"),
                         ("pack", src, blob, "--max-bits","2","--counts",model),
                         ("inspect", blob), ("unpack", blob, restored)]:
                result = run(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("symbols", json.loads(result.stdout))
            self.assertEqual(src.read_bytes(), restored.read_bytes())
            model.write_text('{"aa":1,"AA":2}')
            self.assertNotEqual(run("book", model).returncode, 0)
            model.write_text('{"aa":1,"aa":2}')
            self.assertNotEqual(run("book", model).returncode, 0)
            blob.write_bytes(blob.read_bytes()[:-1])
            self.assertNotEqual(run("unpack",blob,restored).returncode, 0)
            self.assertEqual(src.read_bytes(), restored.read_bytes())
            self.assertNotEqual(run("pack", src, src).returncode, 0)
