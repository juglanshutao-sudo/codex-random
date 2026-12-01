import ctypes.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FONT = Path("/usr/share/sounds/sf2/default-GM.sf2")

@unittest.skipUnless(ctypes.util.find_library("fluidsynth") and FONT.exists(), "optional GM render backend")
class AuditionTests(unittest.TestCase):
    def test_lazy_midi_loader_does_not_publish_empty_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/"bad.mid").write_bytes(b"plain text")
            (d/"listen.wav").write_bytes(b"old audition")
            cli = Path(__file__).resolve().parents[1] / "audition.py"
            p = subprocess.run([sys.executable, str(cli), str(d/"bad.mid"), str(d/"listen.wav")],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, p.stdout)
            self.assertEqual((d/"listen.wav").read_bytes(), b"old audition")
