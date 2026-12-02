"""Exercise CLI output, loop geometry, and corrupted metadata."""
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

import loopledger as ll
from samples.make_demo import build, chunk, instrument

ROOT = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "loopledger.py"), *map(str,args)],
                          capture_output=True, text=True)


def sample(values, width=2, channels=2, sustain=(1, 5, 8), release=(2, 5, 8), interval=(1, 5)):
    frames = len(values) // channels
    raw = b"".join(v.to_bytes(width, "big", signed=True) for v in values)
    return build(raw, frames, [(8, interval[1], "End"), (5, interval[0], "Dé")],
                 instrument(sustain, release), channels=channels, bits=width*8)


class LoopTests(unittest.TestCase):
    def test_all_pcm_widths_both_modes(self):
        for width in (1, 2, 3, 4):
            values = [-9, 27, -7, 13, 12, -91, 63, 42, -51, -73, 20, -5]
            with self.subTest(width=width), tempfile.TemporaryDirectory() as folder:
                src = Path(folder, "test.aiff")
                src.write_bytes(sample(values, width))
                data = json.loads(cli("inspect", src).stdout)
                self.assertEqual(data["markers"][1]["name"], "Dé")
                for action, role, indices in [
                    ("extract", "sustain", [1,2,3,4]), ("extract", "release", [1,2,3,4]),
                    ("audition","release", [1,2,3,4,3,2]*2), ("audition","sustain", [1,2,3,4]*2)]:
                    dst = Path(folder, action + role + ".wav")
                    args = ["--cycles", 2] if action=="audition" else []
                    run = cli(action, src, role, dst, *args)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    with wave.open(str(dst)) as wav:
                        self.assertEqual((wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getframerate()),
                                         (len(indices), 2, width, 16000))
                        raw = wav.readframes(len(indices))
                    samples = [int.from_bytes(raw[i:i+width], "little", signed=width>1) - (128 if width==1 else 0)
                               for i in range(0,len(raw),width)]
                    self.assertEqual(samples, [values[2*i+j] for i in indices for j in range(2)])

    def test_bad_and_off(self):
        with self.assertRaisesRegex(ll.FormatError, "missing MARK id"):
            ll.inspect(io.BytesIO(sample(range(12), release=(1,5,6))))
        with self.assertRaisesRegex(ll.FormatError, "reversed"):
            ll.inspect(io.BytesIO(sample(range(12), interval=(5,2))))
        with self.assertRaisesRegex(ll.FormatError, "exceeds"):
            ll.inspect(io.BytesIO(sample(range(12), interval=(0,7))))
        self.assertEqual(ll.inspect(io.BytesIO(sample(range(12), release=(0,-99,30))))["loops"]["release"], {"mode":"off"})
        with self.assertRaisesRegex(ll.FormatError, "FORM size"):
            ll.inspect(io.BytesIO(sample(range(12))[:-1]))

    def test_one_frame_and_existing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder, "odd.aiff")
            src.write_bytes(sample([-60, 45, 81], width=1, channels=1, interval=(2,3)))
            dst = Path(folder, "one.wav")
            self.assertEqual(cli("audition", src, "release", dst, "--cycles", 3).returncode, 0)
            with wave.open(str(dst)) as wav:
                self.assertEqual(wav.readframes(9), bytes([209]*3))
            raw = dst.read_bytes()
            self.assertEqual(len(raw)%2, 0)
            self.assertEqual(struct.unpack_from("<I", raw, 4)[0], len(raw)-8)
            self.assertEqual(cli("extract", src, "release", dst).returncode, 2)
            self.assertEqual(raw, dst.read_bytes())

    def test_instrument_ranges_and_salvage(self):
        raw = bytearray(sample(range(12)))
        inst_at = raw.index(b"INST") + 8
        for field, i, value in [
            ("base_note", 0, -1), ("detune_cents", 1, 51), ("detune_cents", 1, -51),
            ("low_note", 2, -1), ("high_note", 3, -1),
            ("low_velocity", 4, 0), ("high_velocity", 5, 0),
            ("low_note", 2, 110), ("low_velocity", 4, 127),
        ]:
            with self.subTest(field=field, value=value):
                corrupted = raw.copy()
                corrupted[inst_at+i] = value & 0xff
                if i == 4 and value == 127:
                    corrupted[inst_at+5] = 100
                result = ll.inspect(io.BytesIO(corrupted))
                self.assertEqual(result["warnings"][0]["field"], field)
                self.assertEqual(result["loops"]["sustain"]["frames"], 4)
                self.assertEqual(result["instrument"][field], value)
        for values in [(0,-50,0,127,1,127), (127,50,0,0,127,127)]:
            raw[inst_at:inst_at+6] = struct.pack(">6b", *values)
            self.assertEqual(ll.inspect(io.BytesIO(raw))["warnings"], [])
        raw[inst_at] = 255
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder, "damaged.aif")
            src.write_bytes(raw)
            dst = Path(folder, "salvaged.wav")
            run = cli("extract", src, "sustain", dst)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout)["warnings"][0]["field"], "base_note")
            with wave.open(str(dst)) as exported:
                self.assertEqual(exported.readframes(4), struct.pack("<8h", *range(2,10)))

    def test_recursive_catalog(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            nested = base / "patches"
            nested.mkdir()
            raw = sample(range(12), sustain=(2,5,8), release=(1,5,8))
            (nested / "Bell.AIF").write_bytes(raw)
            (base / "irrelevant.txt").write_text("ignored")
            run = cli("catalog", base)
            self.assertEqual(run.returncode, 0, run.stderr)
            entry = json.loads(run.stdout)["entries"][0]
            self.assertEqual(entry["path"], "patches/Bell.AIF")
            self.assertEqual(entry["playback_differences"], [])
            bad = bytearray(raw)
            bad[bad.index(b"INST")+8] = 255
            (base / "warning.aif").write_bytes(bad)
            (base / "broken.aifc").write_bytes(b"bad")
            run = cli("catalog", base, "--target", "trinity-pbs")
            self.assertEqual(run.returncode, 1)
            result = json.loads(run.stdout)
            self.assertEqual(result["files"], 3)
            self.assertEqual(result["totals"], {"ok":0, "review":2, "error":1})
            first, bell, warned = result["entries"]
            self.assertIn("truncated", first["error"])
            self.assertEqual(bell["path"], "patches/Bell.AIF")
            self.assertEqual([d["role"] for d in bell["playback_differences"]], ["release", "sustain"])
            self.assertEqual(warned["warnings"][0]["field"], "base_note")
            self.assertEqual(cli("catalog", base / "missing").returncode, 2)

    def test_plain_file(self):
        comm = struct.pack(">hIhHQ", 1, 0, 16, 16396, 16000<<50)
        raw = chunk(b"FORM", b"AIFF" + chunk(b"COMM",comm))
        self.assertEqual(ll.inspect(io.BytesIO(raw))["loops"], {})


if __name__ == "__main__":
    unittest.main()
