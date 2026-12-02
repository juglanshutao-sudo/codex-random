import json
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
import unittest

from opbook import decode_pam, make_pam, measure, read_pam
from qoi_codec import END, FormatError, Header, decode, encode, events

ROOT = Path(__file__).resolve().parents[1]


def packet(width, chunks, depth=4):
    return struct.pack(">4sIIBB", b"qoif", width, 1, depth, 0) + chunks + END


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "opbook.py"), *map(str, args)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


class TestCodec(unittest.TestCase):
    def test_hand_worked_literal_vectors(self):
        vectors = [
            (b"\xfd", bytes.fromhex("000000ff")*62),
            (b"\x00", bytes(4)),
            (b"\x53", bytes.fromhex("fffe01ff")),
            (b"\x7f", bytes.fromhex("010101ff")),
            (b"\x80\x00", bytes.fromhex("d8e0d8ff")),
            (b"\xbf\xff", bytes.fromhex("261f26ff")),
            (bytes.fromhex("ff0a0b0c1d fe00ffee"), bytes.fromhex("0a0b0c1d 00ffee1d")),
            (bytes.fromhex("c0 fef00000 35"), bytes.fromhex("000000ff f00000ff 000000ff")),
        ]
        for chunks, rgba in vectors:
            with self.subTest(chunks=chunks.hex()):
                self.assertEqual(decode(packet(len(rgba)//4, chunks))[1], rgba)

    def test_modular_encoding_and_thresholds(self):
        vectors = {
            "fffe01ff": "53", "010101ff": "7f", "d8e0d8ff": "8000",
            "261f26ff": "bfff", "261f27ff": "fe261f27", "00000000": "00",
            "00000001": "ff00000001",
        }
        for pixel, chunks in vectors.items():
            with self.subTest(pixel=pixel):
                raw = bytes.fromhex(pixel)
                self.assertEqual(encode(Header(1, 1, 4, 0), raw)[14:-8].hex(), chunks)

    def test_run_boundaries(self):
        for n, hex_chunks in [(1, "c0"), (61, "fc"), (62, "fd"), (63, "fdc0"), (124, "fdfd"), (125, "fdfdc0")]:
            h = Header(n, 1, 3, 1)
            enc = encode(h, bytes(n*3))
            self.assertEqual(enc[14:-8].hex(), hex_chunks)
            self.assertEqual(decode(enc)[1], bytes.fromhex("000000ff")*n)

    def test_initial_slot_read_can_write_another_slot(self):
        data = packet(1, bytes([42]))
        h, raw = decode(data)
        self.assertEqual(raw, bytes(4))
        row, = events(data, h)
        self.assertEqual((row.read_slot, row.read_pixel, row.write_slot, row.collision), (42, None, 0, False))

    def test_rgb_header_preserves_unexpected_alpha(self):
        data = packet(1, bytes.fromhex("ff11223380"), 3)
        h, raw = read_pam(decode_pam(data), 0)
        self.assertEqual((h.channels, raw), (4, bytes.fromhex("11223380")))

    def test_ledger_covers_bytes_and_pixels(self):
        src = (ROOT / "examples/workshop.qoi").read_bytes()
        header, raw = decode(src)
        rows = list(events(src, header))
        byte, pixel = 14, 0
        for row in rows:
            self.assertEqual((row.byte, row.pixel), (byte, pixel))
            self.assertEqual(raw[pixel*4:(pixel+row.count)*4], bytes(row.after)*row.count)
            byte += row.size
            pixel += row.count
        self.assertEqual((byte+8, pixel), (len(src), header.pixels))
        stats = measure(src, header)
        self.assertEqual(stats["collisions"], 6)
        self.assertEqual(stats["ops"]["RGB"], {"chunks": 6, "bytes": 24, "pixels": 6})
        self.assertEqual({r.op for r in rows}, {"RGBA", "RGB", "DIFF", "LUMA", "RUN", "INDEX"})
        # Slot 28's last reader is pixel 67 even though its earlier value first arrived at pixel 65.
        evict = next(r for r in rows if r.pixel == 68)
        self.assertEqual((evict.write_slot, evict.prior_pixel, evict.prior_value), (28, 67, (23,63,97,255)))

    def test_all_truncated_prefixes_and_markers(self):
        src = (ROOT / "examples/workshop.qoi").read_bytes()
        for i in range(len(src)):
            with self.subTest(cut=i), self.assertRaises(FormatError):
                decode(src[:i])
        for i in range(8):
            broken = bytearray(src)
            broken[-8+i] ^= 0x42
            with self.assertRaisesRegex(FormatError, "end marker"):
                decode(broken)

    def test_malformed_streams(self):
        for data, why in [
            (packet(1,b"\x80"), "truncated LUMA"), (packet(1,b"\xfe\x00"), "truncated RGB"),
            (packet(1,b"\xff\x00\x00\x00"), "truncated RGBA"), (packet(1,b"\xc1"), "run exceeds"),
            (packet(3,b"\xc0"), "declared pixel count"), (packet(1,b"\xc0\xc0"), "surplus payload"),
            (packet(2,b"\x00\x00"), "consecutive INDEX"), (packet(1,b"\xc0")+b"X", "trailing bytes"),
            (packet(0,b""), "positive"), (packet(2**30,b""), "limit"),
            (packet(1,b"\xc0",5), "channel"), (b"xxxx"+packet(1,b"\xc0")[4:], "magic"),
            (packet(1,b"\xc0")[:13]+b"\x02"+packet(1,b"\xc0")[14:], "colorspace"),
        ]:
            with self.subTest(why=why), self.assertRaisesRegex(FormatError, why):
                decode(data)

    def test_seeded_roundtrips(self):
        for seed in range(12):
            rng = random.Random(seed)
            depth = 3 + seed%2
            h = Header(13, 17, depth, seed%2)
            palette = [rng.randbytes(depth) for _ in range(19)]
            raw = b"".join(rng.choice(palette) for _ in range(h.pixels))
            encoded = encode(h,raw)
            self.assertEqual(read_pam(decode_pam(encoded), h.colorspace), (h,raw))

    def test_summary_distinguishes_bytes_and_chunk_count(self):
        path = ROOT / "examples/workshop.qoi"
        readable = cli("inspect", path, "--summary")
        self.assertEqual(readable.returncode, 0)
        self.assertIn("68 bytes = 14 header bytes + 46 payload bytes + 8 end-marker bytes", readable.stdout)
        self.assertIn("23 chunks | 84 pixels", readable.stdout)
        summary = json.loads(cli("inspect", path, "--summary", "--jsonl").stdout)
        self.assertEqual(summary["chunks"], sum(row["chunks"] for row in summary["ops"].values()))
        self.assertEqual(summary["payload_bytes"], sum(row["bytes"] for row in summary["ops"].values()))

    def test_file_and_cache_queries(self):
        path = ROOT / "examples/workshop.qoi"
        def last(*args):
            result = cli("inspect", path, "--jsonl", *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout.splitlines()[-1])
        for offset, field in [(0,"magic"),(6,"width"),(11,"height"),(12,"channels"),
                              (13,"colorspace"),(60,"end_marker"),(67,"end_marker")]:
            self.assertEqual(last("--byte", offset)["field"], field)
        self.assertEqual(last("--byte", 18)["pixel_span"], [64,65])
        trace = cli("inspect", path, "--slot", "28", "--jsonl")
        rows = list(map(json.loads, trace.stdout.splitlines()))[1:]
        self.assertEqual([r["pixel_span"][0] for r in rows], [65,67,68,70,78,79,80,82])
        self.assertEqual([r["read_pixel"] for r in rows if r["read_slot"]==28], [65,70])
        for flag, n in [("--byte",68),("--byte",-1),("--slot",64),("--slot",-1)]:
            failed = cli("inspect", path, flag, n)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(failed.stdout, "")

    def test_pam_validation(self):
        valid = make_pam(1,1,3,b"abc")
        for bad in [valid[:-1],valid+b"!", valid.replace(b"255",b"256"), valid.replace(b"RGB",b"GRAYSCALE"),
                    valid.replace(b"HEIGHT",b"WIDTH"),valid.replace(b"ENDHDR",b"NO_ENDHDR")]:
            with self.assertRaises(FormatError):
                read_pam(bad,0)
        commented = valid.replace(b"WIDTH", b"# comment\nWIDTH").replace(b"ENDHDR\n", b"ENDHDR\r\n")
        self.assertEqual(read_pam(commented, 0)[1], b"abc")

    def test_cli_roundtrip_and_failure_preserves_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pam = ROOT / "examples/workshop.pam"
            qoi, out = base / "test.qoi", base / "test.pam"
            self.assertEqual(cli("encode", pam, qoi).returncode, 0)
            self.assertEqual(qoi.read_bytes(), (ROOT / "examples/workshop.qoi").read_bytes())
            self.assertEqual(cli("decode", qoi, out).returncode, 0)
            self.assertEqual(out.read_bytes(), pam.read_bytes())
            result = cli("inspect", qoi, "--jsonl", "--pixel", 55)
            summary, chunk = map(json.loads, result.stdout.splitlines())
            self.assertEqual(summary["pixels"], 84)
            self.assertEqual((chunk["pixel_span"], chunk["byte_span"]), ([0,62], [14,15]))
            self.assertNotEqual(cli("inspect", qoi, "--pixel", 84).returncode, 0)
            qoi.write_bytes(qoi.read_bytes()[:-1])
            self.assertNotEqual(cli("decode", qoi, out).returncode, 0)
            self.assertEqual(out.read_bytes(), pam.read_bytes())
            self.assertEqual(cli("inspect", qoi, "--jsonl").stdout, "")


if __name__ == "__main__":
    unittest.main()
