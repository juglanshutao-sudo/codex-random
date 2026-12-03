import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class PreserveInput(unittest.TestCase):
    def test_config_path_aliases(self):
        for kind in ("same", "dotdot", "hard", "symbolic"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as raw:
                directory = Path(raw)
                config = directory/"input.json"
                original = (ROOT/"examples/screen.json").read_bytes()
                config.write_bytes(original)
                destination = directory/"output"
                if kind == "same":
                    destination = config
                elif kind == "dotdot":
                    (directory/"sub").mkdir()
                    destination = directory/"sub"/".."/config.name
                elif kind == "hard":
                    os.link(config,destination)
                else:
                    destination.symlink_to(config)
                process = subprocess.run([sys.executable, "-B", ROOT/"foldover.py", config,
                                          "-o", destination],capture_output=True)
                self.assertEqual((process.returncode, config.read_bytes() == original), (2, True))
                self.assertIn(b"input",process.stderr)


if __name__ == "__main__":
    unittest.main()
