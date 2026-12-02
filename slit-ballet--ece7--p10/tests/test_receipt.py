import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReceiptChecks(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, ROOT / "ballet.py", *args],
                              capture_output=True, text=True)

    def test_legacy_metadata_and_downgrade(self):
        with tempfile.TemporaryDirectory() as folder:
            edition = Path(folder) / "edition"
            source = ROOT / "examples/hold.gif"
            shutil.copytree(ROOT / "works/hold", edition)
            file = edition / "recipe.json"
            current = json.loads(file.read_text())
            self.assertEqual(self.run_cli("verify", source, edition).returncode, 0)
            current["format"] = 1
            file.write_text(json.dumps(current))
            self.assertEqual(self.run_cli("verify", source, edition).returncode, 2)

            spec = Path(folder) / "score.json"
            spec.write_text(json.dumps({"width": 11, "knots": current["scan"]["knots"]}))
            legacy_dir = Path(folder) / "old"
            self.assertEqual(self.run_cli("scan", source, spec, legacy_dir).returncode, 0)
            file = legacy_dir / "recipe.json"
            old = json.loads(file.read_text())
            del old["sources"], old["output_sha256"]
            old["format"] = 1
            file.write_text(json.dumps(old))
            self.assertEqual(self.run_cli("verify", source, legacy_dir).returncode, 0)
            for key, value in [("frame_count", True), ("source_size", [99, 99]),
                               ("time_unit", "elapsed_ms"), ("format", True), ("sources", [])]:
                with self.subTest(key=key):
                    file.write_text(json.dumps({**old, key: value}))
                    self.assertEqual(self.run_cli("verify", source, legacy_dir).returncode, 2)

    def test_gif_dimensions_and_native_durations_govern_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            score = Path(folder) / "score.json"
            original = json.loads((ROOT / "works/hold/recipe.json").read_text())
            score.write_text(json.dumps({**original["scan"], "durations_ms": [800, 100, 100]}))
            result = self.run_cli("scan", ROOT / "examples/hold.gif", score, Path(folder) / "altered")
            self.assertEqual(result.returncode, 2)
            self.assertIn("source GIF delays", result.stderr)
