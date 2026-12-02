import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave


def call(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)


def silence(path, frames, rate=8000):
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 1, rate, 0, "NONE", "PCM"))
        out.writeframes(b"\x80" * frames)


class HandoffTests(unittest.TestCase):
    def test_label_positions_match_sheet_and_utf8(self):
        path = "examples/night-ferry.json"
        read = call("sidebreak.py", path, "--format", "json")
        self.assertEqual(read.returncode, 0)
        for name in "AB":
            labels = call("sidebreak.py", path, "--format", f"labels-{name.lower()}")
            self.assertEqual(labels.returncode, 0)
            cues = json.loads(read.stdout)["sides"][name]["cues"]
            expected = [f"{c['start_ms']/1000:.3f}\t{c['end_ms']/1000:.3f}\t{name}{i:02} {c['title']}"
                        for i, c in enumerate(cues, 1)]
            self.assertEqual(labels.stdout.splitlines(), expected)
        self.assertEqual(call("sidebreak.py", path, "--stock", "C24", "--format", "labels-b").stdout, "")
        self.assertEqual(call("sidebreak.py", "examples/invalid-group.json").returncode, 2)

    def test_audio_transfer_exact_and_sub_ms(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d)/"A.wav", Path(d)/"B.wav"
            a_ms, b_ms = 80, 90
            silence(a, 8*a_ms)
            silence(b, 8*b_ms)
            def check(*opts):
                return call("check_masters.py", "examples/proof.json", a, b, *opts)
            self.assertEqual(check().returncode, 0)
            silence(a, 8*a_ms-1)
            self.assertEqual(check().returncode, 1)
            self.assertEqual(check("--tolerance-ms", "1").returncode, 0)
            # A is already exactly at capacity, so even tolerable drift can overrun.
            silence(a, 8*a_ms+1)
            result = check("--tolerance-ms", "1")
            self.assertEqual(result.returncode, 1)
            self.assertIn("超出面长", result.stdout)
            a.write_bytes(a.read_bytes()[:-2])
            self.assertEqual(check().returncode, 2)
            a.write_bytes(b"corrupt")
            self.assertEqual(check().returncode, 2)

    def test_structure_status_and_duplicate_keys(self):
        self.assertEqual(call("sidebreak.py", "examples/continuous.json").returncode, 1)
        result = subprocess.run([sys.executable, "sidebreak.py", "-"], text=True,
                                input='{"title": "I", "title": "II"}', capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("重复", result.stderr)
