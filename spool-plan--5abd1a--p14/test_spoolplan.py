import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as Q
from pathlib import Path

import spoolplan as sp


ROOT = Path(__file__).resolve().parent
SHEET = ROOT / "examples/four-cues.tsv"
WAV = ROOT / "examples/four-cues.wav"


class ChapterTests(unittest.TestCase):
    def test_timestamps_and_half_ticks(self):
        for text, want in [("30@30000/1001", Q(1001,1000)), ("39961@24000", Q(39961,24000)),
                           ("24:59:59.01", Q(8999901,100)), ("1/8", Q(1,8))]:
            self.assertEqual(sp.timestamp(text), want)
        for text in ["00:60:00", "1@0", "-0.1", "nan", "12 frames", "1/0", "1@00/0"]:
            with self.assertRaises(ValueError, msg=text):
                sp.timestamp(text)
        self.assertEqual(sp.label_time(Q(1999999,2000000)), "1.000000")

    def test_invalid_cues(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.tsv"
            for cues in ["", "1\tIntro", "0\tA\n0\tB", "0\tA\n83171/24000\tEnd",
                         "0\tA\n0.00000001\tB", "0\tA\textra"]:
                path.write_text("start\ttitle\n" + cues + "\n")
                with self.assertRaises(sp.PlanError, msg=cues):
                    sp.plan(path, sp.inspect_master(WAV))

    def test_real_files_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "book"
            def run(action):
                return subprocess.run([sys.executable, ROOT / "spoolplan.py", action, SHEET, WAV, bundle], capture_output=True)
            self.assertEqual(run("compile").returncode, 0)
            self.assertEqual(run("audit").returncode, 0)
            self.assertEqual(run("compile").returncode, 2)
            labels = bundle / "labels.txt"
            original = labels.read_text()
            labels.write_text(original.replace("1.001000", "1.001001", 1))
            result = run("audit")
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"chapter 1 end", result.stderr)
            labels.write_text(original)
            shutil.copyfile(WAV, bundle / "episode.mka")
            self.assertIn(b"expected 4 chapters", run("audit").stderr)


if __name__ == "__main__":
    unittest.main()
