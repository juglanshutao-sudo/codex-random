import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import numpy as np
import porcelain
from restore import restore
from score import compose, write_score


class OutputSafetyTests(unittest.TestCase):
    def test_aliases_rejected_before_render(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/"music.csv"
            write_score(source, compose(73))
            original = source.read_bytes()
            hard = source.with_name("same.wav")
            os.link(source, hard)
            symbolic = source.with_name("link.wav")
            symbolic.symlink_to(source)
            for alias in (source, hard, symbolic):
                with patch.object(sys, "argv", ["porcelain", "render", str(alias), "--score", str(source)]), \
                     patch.object(porcelain, "render") as render, redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as err:
                        porcelain.main()
                    self.assertEqual(err.exception.code, 2)
                    render.assert_not_called()
                self.assertEqual(source.read_bytes(), original)
                self.assertTrue(os.path.samefile(source, alias))

    def test_failing_encoder_preserves_output_and_cleans_temporary(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)/"existing.wav"
            dest.write_bytes(b"old master")
            with patch.object(wave.Wave_write, "writeframesraw", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    porcelain.save_wav(dest, np.zeros((32,2)), 48000)
            self.assertEqual(dest.read_bytes(), b"old master")
            self.assertEqual(list(dest.parent.iterdir()), [dest])

    @unittest.skipUnless(shutil.which("ffmpeg"), "requires FFmpeg")
    def test_restore_checks_edition_identity_before_replacing_wav(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            wrong = root / "different.flac"
            dest = root / "master.wav"
            dest.write_bytes(b"existing recording")
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=48000:cl=stereo", "-t", "0.02", str(wrong)], check=True)
            with self.assertRaisesRegex(ValueError, "checksum"):
                restore(wrong, dest)
            self.assertEqual(dest.read_bytes(), b"existing recording")
            self.assertEqual(set(root.iterdir()), {wrong, dest})
