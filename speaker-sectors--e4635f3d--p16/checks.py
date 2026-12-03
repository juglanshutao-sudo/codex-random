"""Regression checks for physical routing, seam, holes, CLI recovery and PCM."""
import csv
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from vbap import gains, geometry
from verify import audit

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"


class Bench(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)

    def layout(self, text):
        path = self.d / "boxes.csv"
        path.write_text("channel,box,az_deg\n" + text)
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "vbap.py"), *map(str, args)],
                              capture_output=True, text=True)

    def test_symmetric_and_sparse(self):
        g = geometry(self.layout("2,L,30\n1,R,-30\n"), [])
        values, covered = gains([0, 30, 180, 330], g)
        np.testing.assert_allclose(values, [[2**-.5, 2**-.5], [0, 1], [0, 0], [1, 0]])
        self.assertEqual(covered.tolist(), [True, True, False, True])

    def test_full_rotation_and_seam(self):
        geom = geometry(EX / "boxes.csv", [])
        angle = np.linspace(-200, 160, 36001)
        g, ok = gains(angle, geom)
        self.assertTrue(ok.all())
        self.assertLess(np.abs((g*g).sum(1) - 1).max(), 1e-12)
        self.assertLess(np.abs(np.diff(g, axis=0)).max(), .001)
        self.assertLessEqual(np.count_nonzero(g, axis=1).max(), 2)
        np.testing.assert_allclose(g[0], g[-1], atol=1e-12)
        for row, (_, _, deg) in enumerate(geom[0]):
            np.testing.assert_allclose(gains([deg], geom)[0][0], np.eye(5)[row])

    def test_degenerate_and_duplicate(self):
        geom = geometry(self.layout("1,A,10\n2,B,190\n"), [])
        self.assertEqual(gains([10, 11, 189, 190, 191, 9], geom)[1].tolist(),
                         [True, False, False, True, False, False])
        with self.assertRaisesRegex(ValueError, "coincide"):
            geometry(self.layout("1,A,30\n2,B,390\n"), [])

    def test_permutation_and_tamper(self):
        layout = self.layout("3,C,0\n5,SL,94\n2,FR,-43\n1,FL,46\n4,RR,-142\n")
        out = self.d / "perm"
        run = self.cli("render", layout, EX / "lap.csv", EX / "cue.wav", out)
        self.assertEqual(run.returncode, 0, run.stderr)
        audit(layout, EX / "lap.csv", EX / "cue.wav", out)
        _, original = wavfile.read(ROOT / "demo/full/speakers.wav")
        rate, routed = wavfile.read(out / "speakers.wav")
        np.testing.assert_array_equal(routed, original[:, [4, 2, 3, 1, 0]])
        wavfile.write(out / "speakers.wav", rate, routed[:, [1, 0, 2, 3, 4]])
        with self.assertRaisesRegex(ValueError, "PCM differs"):
            audit(layout, EX / "lap.csv", EX / "cue.wav", out)

    def test_hole_recovery(self):
        out = self.d / "mix"
        args = ["render", EX / "boxes.csv", EX / "lap.csv", EX / "cue.wav", out, "--omit", "RR"]
        fail = self.cli(*args)
        self.assertEqual(fail.returncode, 2)
        self.assertIn("uncovered frame 0", fail.stderr)
        self.assertFalse(out.exists())
        self.assertEqual(self.cli(*args, "--on-gap", "mute").returncode, 0)
        result, (_, _, _, decoded, _) = audit(EX/"boxes.csv", EX/"lap.csv", EX/"cue.wav", out, ["RR"])
        self.assertEqual(result["muted_frame_ranges_half_open"], [[0, 67200], [115201, 134400]])
        self.assertFalse(decoded[:, 1].any())
        self.assertIn("already exists", self.cli(*args).stderr)

    def test_source_widths_at_speaker(self):
        route = self.d / "hold.csv"
        route.write_text("time_s,az_deg\n0,0\n1,0\n")
        src = self.d / "levels.wav"
        samples = [-0.75, -0.125, 0, .25, .625]
        for width in [1, 2, 3, 4]:
            with self.subTest(width=width):
                with wave.open(str(src), "wb") as w:
                    w.setparams((1, width, 8000, 0, "NONE", "not compressed"))
                    w.writeframes(b"".join((int(v * 2**(width*8-1)) + (128 if width == 1 else 0))
                                           .to_bytes(width, "little", signed=width != 1) for v in samples))
                out = self.d / f"w{width}"
                proc = self.cli("render", EX/"boxes.csv", route, src, out)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                result, (_, _, _, decoded, _) = audit(EX/"boxes.csv", route, src, out)
                self.assertEqual(result["pcm_max_difference_lsb"], 0)
                np.testing.assert_array_equal(decoded[:, 3], np.array(samples) * 32768)


if __name__ == "__main__":
    unittest.main(verbosity=2)
