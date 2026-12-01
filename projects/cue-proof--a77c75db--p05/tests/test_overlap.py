import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "cueproof.py"


def stamp(ms):
    return f"{ms // 60000:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


class Overlap(unittest.TestCase):
    def report(self, intervals, single=True):
        data = "WEBVTT\n\n" + "\n\n".join(
            f"id-{i}\n{stamp(a)} --> {stamp(b)}\nvoice {i}"
            for i, (a, b) in enumerate(intervals))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.vtt"
            src.write_text(data)
            args = [sys.executable, CLI, "check", src, "--json"]
            if single:
                args.append("--single-lane")
            r = subprocess.run(args, capture_output=True, text=True)
            self.assertIn(r.returncode, [0, 1], r.stderr)
            issues = json.loads(r.stdout)["issues"]
            return {int(i["cue"].split("-")[1]) for i in issues if i["code"] == "overlap"}

    def test_nested_and_abutting(self):
        intervals = [(0, 100), (10, 20), (30, 50), (100, 101)]
        self.assertEqual(self.report(intervals, single=False), set())
        self.assertEqual(self.report(intervals), {1, 2})

    def test_generated_against_exhaustive_witness(self):
        rng = random.Random(8821)
        intervals = [(rng.randrange(980), rng.randrange(1, 55)) for _ in range(200)]
        intervals = [(a, a + duration) for a, duration in intervals]
        ordered = sorted(enumerate(intervals), key=lambda pair: (pair[1][0], pair[0]))
        expected = {cue for pos, (cue, (start, _)) in enumerate(ordered)
                    if any(end > start for _, (_, end) in ordered[:pos])}
        self.assertEqual(self.report(intervals), expected)
