"""Black-box checks of failure paths and publication through the WAV/NPZ CLI."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile

from separator import export, load_model, read_wav, write_pcm
from session import demo

KIT = Path(__file__).parent / "evidence/session/kit"


class FailureCases(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)

    def call(self, *args):
        return subprocess.run([sys.executable, Path(__file__).with_name("stem.py"), *args],
                              text=True, capture_output=True)

    def test_truncated_wave_and_model_errors_are_actionable(self):
        audio = (KIT / "mix.wav").read_bytes()
        for truncation in (audio[:-1], audio[:42], audio[:3]):
            bad = self.work / "bad.wav"
            bad.write_bytes(truncation)
            out = self.work / "new"
            run = self.call("split", KIT / "kit.npz", bad, out)
            self.assertEqual(run.returncode, 2)
            self.assertIn(str(bad), run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(out.exists())
        bad_model = self.work / "damaged.npz"
        bad_model.write_bytes((KIT / "kit.npz").read_bytes()[:-15])
        run = self.call("inspect", bad_model)
        self.assertEqual(run.returncode, 2)
        self.assertIn(str(bad_model), run.stderr)
        self.assertNotIn("Traceback", run.stderr)

    def test_rate_and_channel_policy(self):
        model = load_model(KIT / "kit.npz")
        path = self.work / "clip.wav"
        for rate, channels, msg in [(22050, 1, "expects 16000 Hz"), (16000, 3, "mono and stereo")]:
            wavfile.write(path, rate, np.zeros((8192, channels), dtype=np.int16))
            with self.assertRaisesRegex(ValueError, msg):
                export(model, path, self.work / "split")
            self.assertFalse((self.work / "split").exists())
        # Mono training and stereo inference is explicitly supported.
        _, x = read_wav(KIT / "mix.wav")
        write_pcm(path, model.rate, np.column_stack((x, -x)))
        report = export(model, path, self.work / "split")
        self.assertEqual(report["channels"], 2)
        self.assertLess(report["pcm_sum_peak_error"], .0001)

    def test_interrupted_split_and_demo_leave_no_results_and_allow_retry(self):
        model = load_model(KIT / "kit.npz")
        destination = self.work / "result"
        with patch("separator.write_pcm", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                export(model, KIT / "mix.wav", destination)
        self.assertEqual(list(self.work.iterdir()), [])
        with patch("session.export", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                demo(destination)
        self.assertEqual(list(self.work.iterdir()), [])
        export(model, KIT / "mix.wav", destination)
        before = {p.name: p.read_bytes() for p in destination.iterdir()}
        with self.assertRaisesRegex(ValueError, "already exists"):
            export(model, KIT / "mix.wav", destination)
        self.assertEqual(before, {p.name: p.read_bytes() for p in destination.iterdir()})
