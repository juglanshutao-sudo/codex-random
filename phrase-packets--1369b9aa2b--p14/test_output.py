"""Output publication tests use temporary files and exercise the normal CLI."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from packets import write_frame


class OutputTests(unittest.TestCase):
    def test_paths_and_aliases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, message = root / "model", root / "message"
            model.write_text('{"bits":2,"alphabet":[["A",3],["B",1]]}')
            message.write_text('["A","B","B","A","A","A","B"]')
            for source in (model, message):
                original = source.read_bytes()
                hard, symbolic = root / "hard", root / "symbolic"
                os.link(source, hard)
                symbolic.symlink_to(source)
                for path in (source, hard, symbolic):
                    cmd = [sys.executable, "-B", "packets.py", "encode", model, message, path]
                    result = subprocess.run(cmd, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(b"aliases input", result.stderr)
                    self.assertEqual(source.read_bytes(), original)
                hard.unlink()
                symbolic.unlink()
            output = root / "frame.pp"
            output.write_bytes(b"previous generation")
            output.chmod(0o640)
            alias = root / "frame-link.pp"
            alias.symlink_to(output)
            subprocess.run([sys.executable, "-B", "packets.py", "encode",
                            model, message, alias], check=True, capture_output=True)
            self.assertTrue(alias.is_symlink())
            self.assertEqual(output.read_bytes().hex(), "00000007b3")
            self.assertEqual(output.stat().st_mode & 0o777, 0o640)

    def test_interruption_never_replaces_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "frame.pp"
            output.write_bytes(b"prior")
            for operation, exc in (("fsync", KeyboardInterrupt()), ("replace", OSError("I/O"))):
                with self.subTest(operation=operation), patch("packets.os." + operation, side_effect=exc):
                    with self.assertRaises(type(exc)):
                        write_frame(output, b"next", ())
                self.assertEqual(output.read_bytes(), b"prior")
                self.assertEqual(list(root.iterdir()), [output])
