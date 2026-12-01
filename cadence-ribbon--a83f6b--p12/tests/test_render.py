import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np


SCRIPT = Path(__file__).resolve().parents[1] / "cadence.py"


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


class RenderTests(unittest.TestCase):
    def test_complete_movement_and_seeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            folders = [Path(tmp) / name for name in ("first", "repeat", "variant")]
            for folder, seed in zip(folders, (28, 28, 29)):
                result = cli("render", "undertow", "--seconds", 12, "--seed", seed, "--out", folder)
                self.assertEqual(result.returncode, 0, result.stderr)
            original = folders[0]
            for name in ("beats.csv", "audio.wav"):
                self.assertEqual((original / name).read_bytes(), (folders[1] / name).read_bytes())
            self.assertNotEqual((original / "audio.wav").read_bytes(), (folders[2] / "audio.wav").read_bytes())
            with (original / "beats.csv").open() as f:
                ledger = list(csv.DictReader(f))
            manifest = json.loads((original / "score.json").read_text())
            end = int(manifest["beats"])
            for item in ledger:
                b = int(item["beat"])
                f = int(item["frame"])
                drift = float(item["drift_beats"])
                phase = lambda x: end*x + drift * math.sin(math.pi*x)**2
                self.assertLessEqual(phase((f - .50001)/(44100*12)), b)
                self.assertGreaterEqual(phase((f + .50001)/(44100*12)), b)
            self.assertEqual(len([e for e in ledger if int(e["beat"]) == end]), 3)
            self.assertEqual({int(e["frame"]) for e in ledger if int(e["beat"]) == end}, {529200})
            with wave.open(str(original / "audio.wav")) as w:
                self.assertEqual((w.getframerate(), w.getnchannels(), w.getsampwidth()), (44100, 2, 2))
                pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float)/32768
            self.assertLess(np.max(np.abs(pcm)), 0.91)
            self.assertGreater(np.std(pcm), 0.035)
            self.assertLess(np.max(np.abs(pcm[-400:])), .001)
            self.assertLess(abs(np.mean(pcm)), .002)
            self.assertNotEqual(cli("render", "bobbin", "--out", original).returncode, 0)
            self.assertEqual((original / "audio.wav").read_bytes(), (folders[1] / "audio.wav").read_bytes())

    def test_invalid_arguments_create_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "album"
            for flag, value in (("--seconds", "nan"), ("--seconds", 61), ("--seed", -1), ("--seed", 4294967296)):
                self.assertNotEqual(cli("render", "bobbin", flag, value, "--out", folder).returncode, 0)
                self.assertFalse(folder.exists())
