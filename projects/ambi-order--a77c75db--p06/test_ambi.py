"""Black-box PCM vectors; build and read WAV with Python's separate wave library."""
import json
from decimal import Decimal, localcontext
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
import wave

ROOT = Path(__file__).resolve().parent


def write_wav(path, rows, bits=16, channels=4):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, bits // 8, 48000, 0, "NONE", ""))
        stream.writeframes(b"".join(x.to_bytes(bits // 8, "little", signed=True)
                                    for frame in rows for x in frame))


def read_wav(path):
    with wave.open(str(path), "rb") as stream:
        width = stream.getsampwidth()
        raw = stream.readframes(stream.getnframes())
        values = [int.from_bytes(raw[i:i+width], "little", signed=True)
                  for i in range(0, len(raw), width)]
        return list(zip(*[iter(values)] * 4)), stream.getframerate(), width


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "ambi_order.py"), *map(str, args)],
                          text=True, capture_output=True)


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(self.sandbox.cleanup)
        self.src = Path(self.sandbox.name) / "source.wav"
        self.dst = self.src.with_name("out.wav")

    def test_data_cannot_precede_format(self):
        write_wav(self.src, [(1, 2, 3, 4)])
        raw = self.src.read_bytes()
        fmt_at = raw.index(b"fmt ")
        data_at = raw.index(b"data", fmt_at + 8)
        self.src.write_bytes(raw[:fmt_at] + raw[data_at:] + raw[fmt_at:data_at])
        self.assertEqual(cli("scan", self.src, "--from", "fuma").returncode, 2)
        self.assertEqual(self.convert().returncode, 2)
        self.assertFalse(self.dst.exists())

    def convert(self, convention="fuma", *options):
        return cli("convert", self.src, self.dst, "--from", convention, *options)

    def test_directions_and_precision_against_decimal(self):
        for bits in (16, 24, 32):
            for system in ("fuma", "ambix"):
                with self.subTest(bits=bits, system=system), localcontext() as ctx:
                    ctx.prec = 80
                    rows = [(0, 33, 0, 0), (0, 0, -16, 0), (0, 0, 0, 7),
                            (1000, -50, 68, 3), (-1000, 43, 7, 9), (1, 0, 0, 0)]
                    if bits == 32:
                        rows += [(46611179, 0, 1, 2), (-93222358, 2, 1, 0)]
                    k = Decimal(2).sqrt()
                    expected = []
                    for w, a, b, c in rows:
                        if system == "fuma":
                            expected.append((round(w*k), b, c, a))
                        else:
                            expected.append((round(w/k), c, a, b))
                    write_wav(self.src, rows, bits)
                    proc = self.convert(system)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(read_wav(self.dst), (expected, 48000, bits // 8))
                    report = json.loads(proc.stdout)
                    for i, name in enumerate(report["output_order"]):
                        self.assertEqual(report["output_peak_lsb"][name], max(abs(row[i]) for row in expected))
                    self.dst.unlink()

    def test_clipping_across_blocks_preserves_target(self):
        rows = [(0, 0, 0, 0)] * 8200 + [(32767, -8, 10, 6), (-32768, 0, 0, 0)]
        write_wav(self.src, rows)
        scan = cli("scan", self.src, "--from", "fuma")
        self.assertEqual(scan.returncode, 0, scan.stderr)
        self.assertEqual(json.loads(scan.stdout)["first_clip_frame"], 8200)
        self.assertNotEqual(self.convert().returncode, 0)
        self.assertFalse(self.dst.exists())
        proc = self.convert("fuma", "--clip", "saturate")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["clipped_w_samples"], 2)
        self.assertEqual(read_wav(self.dst)[0][-2:], [(32767, 10, 6, -8), (-32768, 0, 0, 0)])
        self.assertNotEqual(self.convert("fuma", "--clip", "saturate").returncode, 0)
        self.assertEqual(set(self.src.parent.iterdir()), {self.src, self.dst})

    def test_audit_rejects_one_lsb_change_and_wrong_rate(self):
        write_wav(self.src, [(1000, 200, -333, 171)])
        self.assertEqual(self.convert().returncode, 0)
        def audit():
            return cli("audit", self.src, self.dst, "--from", "fuma")
        self.assertEqual(audit().returncode, 0)
        write_wav(self.dst, [(1414, -333, 170, 200)])
        result = audit()
        self.assertNotEqual(result.returncode, 0)
        entry = json.loads(result.stdout)["first_mismatch"]
        self.assertEqual((entry["frame"], entry["component"], entry["expected"], entry["actual"]),
                         (0, "Z", 171, 170))
        raw = bytearray(self.dst.read_bytes())
        struct.pack_into("<II", raw, 24, 24000, 24000 * 8)
        self.dst.write_bytes(raw)
        self.assertNotEqual(audit().returncode, 0)

    def test_extensions_and_odd_padded_chunks(self):
        write_wav(self.src, [(707, 1, -2, 3)])
        original = self.src.read_bytes()
        for guid, mask in (("00000001-0000-0010-8000-00aa00389b71", 0x33),
                           ("00000001-0721-11d3-8644-c8c1ca000000", 0)):
            fmt = bytearray(original[20:36])
            fmt[:2] = b"\xfe\xff"
            fmt += struct.pack("<HHI", 22, 16, mask) + uuid.UUID(guid).bytes_le
            body = b"WAVEJUNK" + struct.pack("<I", 3) + b"abc\0"
            body += b"fmt " + struct.pack("<I", len(fmt)) + fmt + original[36:]
            self.src.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)
            if mask == 0:
                self.assertNotEqual(self.convert("ambix").returncode, 0)
            result = self.convert()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["input_speaker_mask"], mask)
            self.assertEqual(read_wav(self.dst)[0], [(1000, -2, 3, 1)])
            self.dst.unlink()

    def test_reject_input_equal_to_output_and_identical_conventions(self):
        write_wav(self.src, [(33, 0, 0, 0)])
        before = self.src.read_bytes()
        self.assertNotEqual(cli("convert", self.src, self.src, "--from", "fuma").returncode, 0)
        self.assertEqual(before, self.src.read_bytes())
        self.assertNotEqual(self.convert("fuma", "--to", "fuma").returncode, 0)
        self.assertFalse(self.dst.exists())

    def test_rejects_partial_fmt_extension(self):
        write_wav(self.src, [(1, 2, 3, 4)])
        raw = self.src.read_bytes()
        body = raw[8:16] + struct.pack("<I", 17) + raw[20:36] + b"\x00\x00" + raw[36:]
        self.src.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)
        self.assertNotEqual(self.convert().returncode, 0)

    def test_rejects_malformed_or_wrong_input(self):
        write_wav(self.src, [(12, 13)], channels=2)
        self.assertNotEqual(self.convert().returncode, 0)
        write_wav(self.src, [(1, 2, 3, 4)])
        self.src.write_bytes(self.src.read_bytes()[:-1])
        self.assertNotEqual(self.convert().returncode, 0)
        self.assertFalse(self.dst.exists())


if __name__ == "__main__":
    unittest.main()
