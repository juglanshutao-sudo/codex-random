import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

from test_render import cli, SCRIPT


def samples(path):
    with wave.open(str(path)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.int32)


class PracticeTests(unittest.TestCase):
    def test_sample_aligned_editions(self):
        with tempfile.TemporaryDirectory() as tmp:
            original, practice = (Path(tmp) / n for n in ("take", "practice"))
            self.assertEqual(cli("render", "undertow", "--seconds", 12, "--out", original).returncode, 0)
            cmd = [sys.executable, str(SCRIPT.with_name("practice.py")), str(original), "--out", str(practice)]
            output = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(output.returncode, 0, output.stderr)
            edition = json.loads((practice/"edition.json").read_text())
            source = json.loads((original/"score.json").read_text())
            master = samples(practice/"phase.wav")
            straight = samples(practice/"straight.wav")
            stems = [samples(practice/"stems"/(p["name"]+".wav")) for p in source["parts"]]
            self.assertTrue(all(s.shape == master.shape == straight.shape for s in stems))
            self.assertLessEqual(np.abs(sum(stems)-master).max(), 2)
            ratio = edition["common_gain"]/source["master_gain"]
            self.assertLessEqual(np.abs(samples(original/"audio.wav")*ratio - master).max(), 1.01)
            np.testing.assert_array_equal(master[:4410], straight[:4410])
            self.assertGreater(np.std(master[5*44100:7*44100]-straight[5*44100:7*44100]), 1000)
            np.testing.assert_array_equal(master[-int(.8*44100):], straight[-int(.8*44100):])
            with (practice/"cues.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), source["attacks"])
            self.assertEqual({r["phase_frame"] for r in rows if int(r["beat"]) == 48}, {"529200"})
            self.assertEqual({int(r["straight_frame"]) for r in rows if int(r["beat"]) == 48}, {529200})
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode, 0)
            (original/"beats.csv").write_text("changed")
            cmd[-1] += "-bad"
            failed = subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("beats.csv", failed.stderr)
            self.assertFalse(Path(cmd[-1]).exists())
