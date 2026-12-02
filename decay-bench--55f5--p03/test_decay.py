import json
import math
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from decay import estimate, read_wav
from study import RATE, measurement, write_example


class DecayTests(unittest.TestCase):
    def test_exact_geometric_envelope(self):
        rt = 0.8
        data = [10 ** (-3 * i / (rt * RATE)) for i in range(2 * RATE)]
        self.assertAlmostEqual(estimate(data, RATE)["baseline"]["t20_s"], rt, places=8)

    def test_noisy_recovery_and_scale_invariance(self):
        data = measurement(0.7, 35, 105)
        first = estimate(data, RATE)
        scaled = estimate([-1e-12 * x for x in data], RATE)
        self.assertLess(abs(first["compensated"]["t20_s"] - 0.7), 0.06)
        self.assertGreater(first["baseline"]["t20_s"], 1.0)
        for key in first:
            self.assertAlmostEqual(first[key]["t20_s"], scaled[key]["t20_s"])

    def test_hard_inputs(self):
        self.assertEqual(estimate([0.0] * 100, RATE)["baseline"]["reason"], "zero_energy")
        for samples, rate in [([], RATE), ([1, math.nan], RATE), ([1], 0)]:
            with self.assertRaises(ValueError):
                estimate(samples, rate)
        result = estimate(measurement(0.7, 42, 101, kind="changing_noise"), RATE)
        self.assertEqual(result["compensated"]["reason"], "nonstationary_tail")

    def test_shape_preserves_t20_and_exposes_two_slope_case(self):
        for kind, expected in (("stationary", "similar"), ("two_slope", "slower_late_decay")):
            data = measurement(0.7, 42, 101, kind=kind)
            default = estimate(data, RATE)
            with_shape = estimate(data, RATE, shape=True)
            for method in default:
                self.assertEqual(default[method]["t20_s"], with_shape[method]["t20_s"])
            self.assertEqual(with_shape["compensated"]["shape"]["flag"], expected)

    def test_crop_offsets_and_invalid_ranges(self):
        cli = Path(__file__).with_name("decay.py")
        wav = cli.with_name("examples") / "voices-room1.wav"
        run = subprocess.run([sys.executable, cli, wav, "--start", "1.01", "--end", "1.3", "--shape"],
                             capture_output=True, check=True)
        report = json.loads(run.stdout)
        self.assertAlmostEqual(report["duration_s"], 0.29)
        self.assertEqual(report["source_start_s"], 1.01)
        self.assertIn("shape", report["baseline"])
        self.assertIsNone(report["compensated"]["t20_s"])
        for start, end in [("nan", "1.2"), ("0.5", "0.2"), ("0", "2.1"), ("0", "0.000001")]:
            run = subprocess.run([sys.executable, cli, wav, "--start", start, "--end", end],
                                 capture_output=True)
            self.assertEqual(run.returncode, 2)

    def test_subnormal_energy(self):
        result = estimate([1.0, 1.0, 2 ** -537], RATE)
        self.assertEqual(result["baseline"]["reason"], "too_few_fit_samples")
        self.assertIsNone(result["compensated"]["t20_s"])

    def test_declared_partial_frame_and_legal_padding(self):
        cli = Path(__file__).with_name("decay.py")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frames.wav"
            for width, channels, data in [(2, 1, bytes(3)), (2, 2, bytes(5)), (1, 1, bytes([127]))]:
                stride = width * channels
                fmt = struct.pack("<HHIIHH", 1, channels, RATE, RATE * stride, stride, 8 * width)
                payload = (b"WAVEfmt " + struct.pack("<I", 16) + fmt
                           + b"data" + struct.pack("<I", len(data)) + data + bytes(1))
                path.write_bytes(b"RIFF" + struct.pack("<I", len(payload)) + payload)
                run = subprocess.run([sys.executable, cli, path], capture_output=True)
                if len(data) % stride:
                    self.assertEqual(run.returncode, 2)
                    self.assertIn(b"incomplete WAV frame", run.stderr)
                else:
                    self.assertEqual(run.returncode, 0)
                    self.assertEqual(json.loads(run.stdout)["duration_s"], 1 / RATE)

    def test_declared_riff_and_chunk_boundaries(self):
        def chunk(tag, data):
            return tag + struct.pack("<I", len(data)) + data + bytes(len(data) % 2)

        def riff(chunks, declared=None):
            body = b"WAVE" + chunks
            length = len(body) if declared is None else declared
            return b"RIFF" + struct.pack("<I", length) + body

        fmt = chunk(b"fmt ", struct.pack("<HHIIHH", 1, 2, RATE, RATE * 4, 4, 16))
        frames = chunk(b"data", struct.pack("<hh", 16384, -16384))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "riff.wav"
            # Independent M3 reproducer: RIFF claims 42 bytes, of which only 40 exist.
            truncated = riff(fmt + b"data" + struct.pack("<I", 5) + bytes(4), declared=42)
            for case, raw in {
                "M3": truncated,
                "unbacked_outer_size": riff(fmt + frames, declared=80),
                "subchunk_beyond_declared_parent": riff(fmt + frames, declared=39),
                "unbacked_trailing_chunk": riff(fmt + frames + b"JUNK" + struct.pack("<I", 8) + b"xy"),
                "partial_chunk_header": riff(fmt + frames + b"JUN"),
                "absent_odd_chunk_pad": riff(fmt + frames + b"JUNK" + struct.pack("<I", 1) + b"x"),
            }.items():
                with self.subTest(case=case):
                    path.write_bytes(raw)
                    run = subprocess.run([sys.executable, Path(__file__).with_name("decay.py"), path],
                                         capture_output=True)
                    self.assertEqual(run.returncode, 2)
                    self.assertIn(b"input error", run.stderr)
            # Irregular ordering of optional and unknown top-level chunks, even and odd lengths.
            path.write_bytes(riff(chunk(b"JUNK", b"abc") + fmt + chunk(b"LIST", b"INFO")
                                  + frames + chunk(b"note", b"z")) + b"outside the RIFF form")
            self.assertEqual(read_wav(path, 1), ([0.5], RATE))
            self.assertEqual(read_wav(path, 2), ([-0.5], RATE))

    @unittest.skipUnless(Path("/dev/stdin").exists(), "requires POSIX stdin path")
    def test_nonseekable_recording_stream(self):
        root = Path(__file__).parent
        source = (root / "evidence" / "v1" / "example.wav").read_bytes()
        run = subprocess.run([sys.executable, root / "decay.py", "/dev/stdin"],
                             input=source, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), json.loads(
            (root / "evidence" / "v1" / "wav-result.json").read_text()))

    def test_channels_and_integer_widths(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "stereo.wav"
            for width in (1, 2, 3, 4):
                half = 2 ** (8 * width - 1)
                values = (-half, 0, 0, half // 2)  # L0, R0, L1, R1
                with wave.open(str(path), "wb") as wav:
                    wav.setparams((2, width, RATE, 2, "NONE", "uncompressed"))
                    wav.writeframes(b"".join((v + (128 if width == 1 else 0)).to_bytes(
                        width, "little", signed=width > 1) for v in values))
                self.assertEqual(read_wav(path, 1), ([-1.0, 0.0], RATE))
                self.assertEqual(read_wav(path, 2), ([0.0, 0.5], RATE))
                with self.assertRaises(ValueError):
                    read_wav(path, 3)

    def test_cli_reports_wav_and_rejects_damaged_header(self):
        cli = Path(__file__).with_name("decay.py")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.wav"
            write_example(path)
            run = subprocess.run([sys.executable, cli, path], capture_output=True, check=True)
            self.assertEqual(json.loads(run.stdout)["compensated"]["status"], "ok")
            path.write_bytes(b"bogus")
            run = subprocess.run([sys.executable, cli, path], capture_output=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn(b"input error", run.stderr)


if __name__ == "__main__":
    unittest.main()
