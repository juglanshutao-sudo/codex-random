import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Compressed(unittest.TestCase):
    def test_gzip_handoff_and_damage(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)/"out"
            source = ROOT/"examples/monitor.arff"
            def call(script, *args):
                return subprocess.run([sys.executable, "-B", str(ROOT/script), *map(str,args)],
                                      text=True, capture_output=True)
            export = call("unfold.py", "--gzip", source, folder)
            self.assertEqual(export.returncode, 0, export.stderr)
            for name in ("data.csv", "origins.csv"):
                packed = folder/(name+".gz")
                self.assertEqual(gzip.decompress(packed.read_bytes()),
                                 (ROOT/"demo/monitor"/name).read_bytes())
                self.assertFalse((folder/name).exists())
            self.assertEqual(call("verify.py", source, folder).returncode, 0)
            packed = folder/"data.csv.gz"
            (folder/"data.csv").write_bytes(b"\n")
            ambiguous = call("verify.py", source, folder)
            self.assertEqual(ambiguous.returncode, 2)
            self.assertIn("data.csv", ambiguous.stderr)
            (folder/"data.csv").unlink()
            packed.write_bytes(packed.read_bytes()[:-5])
            damaged = call("verify.py", source, folder)
            self.assertEqual(damaged.returncode, 2)
            self.assertIn("data.csv.gz", damaged.stderr)
            self.assertNotIn("Traceback", damaged.stderr)
            invalid = bytearray(gzip.compress(b"abc", mtime=0))
            invalid[10] = 7
            packed.write_bytes(invalid)
            invalid_block = call("verify.py", source, folder)
            self.assertEqual(invalid_block.returncode, 2, invalid_block.stderr)
            self.assertIn("data.csv.gz", invalid_block.stderr)
