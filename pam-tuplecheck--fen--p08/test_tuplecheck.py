import hashlib
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tuplecheck import CHUNK, PamError, frames, split

ROOT = Path(__file__).parent


def pam(raw, w=1, h=1, depth=1, maximum=255, extra=b""):
    return f"P7\nWIDTH {w}\nHEIGHT {h}\nDEPTH {depth}\nMAXVAL {maximum}\n".encode() + extra + b"ENDHDR\n" + raw


class ShortReader(BytesIO):
    def read(self, size=-1):
        return super().read(min(size, 13))


class TupleTests(unittest.TestCase):
    def test_fields_and_repeated_type(self):
        raw = (b"P7\r\n\r\n#note\r\nMAXVAL 00255\r\n  DEPTH 3\r\nTUPLTYPE  wind  field\n"
               b"TUPLTYPE \t flux  \nWIDTH 1\nHEIGHT 1\nENDHDR\n\n#\x00")
        item, = frames(BytesIO(raw))
        self.assertEqual(item["tuple_type"], "wind  field flux")
        self.assertEqual(item["minimum"], [10, 35, 0])
        self.assertEqual(item["end"], len(raw))

    def test_reopen_split(self):
        sample = (ROOT / "examples/mixed.pam").read_bytes()
        with TemporaryDirectory() as dirname:
            out = Path(dirname) / "frames"
            split(ShortReader(sample), out)
            rows = [json.loads(line) for line in (out / "manifest.jsonl").read_text().splitlines()]
            self.assertEqual([r["minimum"] for r in rows], [[0, 55, 10], [1, 0], [0]])
            self.assertEqual([r["maximum"] for r in rows], [[80, 255, 35], [4095, 4095], [1]])
            for row in rows:
                part = (out / row["file"]).read_bytes()
                self.assertEqual(part, sample[row["start"]:row["end"]])
                self.assertEqual(hashlib.sha256(part).hexdigest(), row["sha256"])
                single, = frames(BytesIO(part))
                self.assertEqual(single["minimum"], row["minimum"])
                self.assertEqual(single["end"], len(part))
            self.assertEqual(b"".join(p.read_bytes() for p in sorted(out.glob("*.pam"))), sample)
            with self.assertRaises(FileExistsError):
                split(BytesIO(sample), out)

    def test_sample_width_boundary(self):
        for maximum in (1, 255, 256, 4095, 65535):
            size = 1 if maximum < 256 else 2
            values = (maximum, 0, maximum // 2, maximum)
            raw = b"".join(i.to_bytes(size, "big") for i in values)
            image, = frames(BytesIO(pam(raw, 2, depth=2, maximum=maximum)))
            self.assertEqual(image["bytes_per_sample"], size)
            self.assertEqual(image["minimum"], [maximum // 2, 0])

    def test_chunk_crosses_tuple(self):
        data = b"".join(struct.pack(">3H", 413, 999, 256) for _ in range(CHUNK // 6 + 3))
        row, = frames(ShortReader(pam(data, len(data)//6, depth=3, maximum=1000)))
        self.assertEqual(row["minimum"], row["maximum"])
        self.assertEqual(row["maximum"], [413, 999, 256])

    def test_invalid_header_and_tail(self):
        ok = pam(b"\x00")
        cases = [b"", b"P5\n", ok + b"\n", ok.replace(b"DEPTH 1\n", b""),
                 ok.replace(b"DEPTH 1", b"DEPTH 1\nDEPTH 1"), ok.replace(b"255", b"65536"),
                 ok.replace(b"HEIGHT 1", b"HEIGHT 0"), ok.replace(b"WIDTH 1", b"WIDTH +1"),
                 ok.replace(b"ENDHDR", b"EXT 1"), b"P7\nWIDTH 2", pam(b"", extra=b"TUPLTYPE\n")]
        for example in cases:
            with self.subTest(example=example), self.assertRaises(PamError):
                list(frames(BytesIO(example)))

    def test_malformed_stream_atomicity_and_offsets(self):
        first = pam(b"\x00")
        invalid = pam(b"\x01\x00\x01\x02", w=2, maximum=256)
        for tail, offset, reason in ((invalid, len(invalid)-2, "exceeds"),
                                     (invalid[:-1], len(invalid)-1, "short raster"),
                                     (b"junk", 0, "expected P7")):
            with self.subTest(reason=reason), TemporaryDirectory() as dirname:
                out = Path(dirname) / "split"
                p = subprocess.run([sys.executable, "-B", ROOT / "tuplecheck.py", "split", "-", out],
                                   input=first+tail, capture_output=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn(f"frame 2, byte {len(first)+offset}".encode(), p.stderr)
                self.assertIn(reason.encode(), p.stderr)
                self.assertEqual(list(Path(dirname).iterdir()), [])

    def test_inspect_pipe_complete_prefix_on_failure(self):
        p = subprocess.run([sys.executable, "-B", ROOT / "tuplecheck.py", "inspect", "-"],
                           input=pam(b"\x23")+b"P7\n", capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["maximum"], [35])
        self.assertIn(b"unexpected end of header", p.stderr)


if __name__ == "__main__":
    unittest.main()
