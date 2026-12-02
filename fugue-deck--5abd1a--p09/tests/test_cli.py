import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from test_score import SCORE

CLI = Path(__file__).resolve().parents[1] / "fugue.py"

class PortableSources(unittest.TestCase):
    def test_bom_and_newlines_survive_edit_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "score.fug")
            bundle = Path(folder, "project.zip")
            for enc, newline in [("utf-8", "\r\n"), ("utf-8-sig", "\n"), ("utf-8-sig", "\r\n")]:
                with self.subTest(encoding=enc, newline=newline):
                    original = SCORE.replace("\n", newline).encode(enc)
                    source.write_bytes(original)
                    result = subprocess.run([sys.executable, str(CLI), str(source), str(bundle)],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    with zipfile.ZipFile(bundle) as z:
                        self.assertEqual(original, z.read("score.fug"))

    def test_error_preserves_the_previous_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "score.fug")
            bundle = Path(folder, "project.zip")
            source.write_text(SCORE)
            args = [sys.executable, str(CLI), str(source), str(bundle)]
            subprocess.run(args, check=True, capture_output=True)
            previous = bundle.read_bytes()
            source.write_text(SCORE + "place Alto ghost at 20\n")
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("line 7", result.stderr)
            self.assertEqual(previous, bundle.read_bytes())
