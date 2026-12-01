import copy
import json
from pathlib import Path
import tempfile
import unittest
import wave

import numpy as np

from inspect_cue import inspect
from stair import blocks, compile_score, render
from verify_edits import channel_trials, edit_trials


class StairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.score = json.loads((Path(__file__).parent / "examples/the-third-landing.json").read_text())
        cls.score["sample_rate"] = 16000
        cls.score["sections"] = [{"name": "Lift", "seconds": 1.2, "travel_oct": .72},
                                 {"name": "Settle", "seconds": 1.7, "travel_oct": -.72}]

    def test_partition_preserves_pcm(self):
        _, rows = compile_score(self.score)
        full = np.concatenate(list(blocks(self.score, rows, 65536)))
        fine = np.concatenate(list(blocks(self.score, rows, 151)))
        self.assertLessEqual(np.max(np.abs(full.astype(int) - fine)), 1)

    def test_edit_export_reload_and_check_click(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            render(self.score, dest)
            clean = (dest / "cue.wav").read_bytes()
            self.assertTrue(inspect(self.score, dest)["pass"])
            variant = copy.deepcopy(self.score)
            variant["sections"][1].update(name="Glass", reed=1, stereo=1, seconds=1.15)
            render(variant, dest)
            self.assertTrue(inspect(variant, dest)["pass"])
            self.assertNotEqual(clean, (dest / "cue.wav").read_bytes())
            with wave.open(str(dest / "cue.wav")) as stream:
                params = stream.getparams()
                pcm = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2").copy().reshape(-1, 2)
            pcm[19200] = [32000, -32000]
            with wave.open(str(dest / "cue.wav"), "wb") as stream:
                stream.setparams(params)
                stream.writeframes(pcm.tobytes())
            self.assertFalse(inspect(variant, dest)["seams"][0]["pass"])

    def test_channel_integrity_follows_scored_width(self):
        with tempfile.TemporaryDirectory() as directory:
            outcomes = channel_trials(Path(directory))
            self.assertTrue(outcomes["pass"], outcomes)

    def test_curved_performance_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            outcomes = edit_trials(Path(directory))
            self.assertTrue(outcomes["pass"], outcomes)

    def test_invalid_controls_preserve_existing_master(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "cue.wav"
            destination.write_bytes(b"existing master")
            for changes in [{"seconds": 0}, {"reed": float("nan")}, {"travel_oct": 50}, {"typo": 1},
                            {"motion": "unknown"}, {"motion": "push", "seconds": 1, "travel_oct": 3}]:
                bad = copy.deepcopy(self.score)
                bad["sections"][0].update(changes)
                with self.assertRaises(ValueError):
                    render(bad, directory)
                self.assertEqual(destination.read_bytes(), b"existing master")

    def test_silent_replacement_fails_spectrum(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            rows = render(self.score, dest)
            frames = rows[-1]["end_frame"]
            with wave.open(str(dest / "cue.wav"), "wb") as stream:
                stream.setparams((2, 2, 16000, frames, "NONE", "not compressed"))
                stream.writeframes(bytes(frames * 4))
            self.assertFalse(inspect(self.score, dest)["pass"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
