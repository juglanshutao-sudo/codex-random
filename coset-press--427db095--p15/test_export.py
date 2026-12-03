"""Exercise the two-output build as a single recoverable operation."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def build(archive, graph=None, regular=False):
    command = [sys.executable, "-B", str(ROOT/"press.py"), "build", ROOT/"examples/triangle.pres",
               "--out", archive]
    if graph is not None:
        command += ["--dot", graph]
    if regular:
        command += ["--subgroup"]
    return subprocess.run(command, capture_output=True, text=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Export(unittest.TestCase):
    def test_review_missing_dot_parent_keeps_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, bad_dot = root/"protected.json", root/"missing"/"x.dot"
            self.assertEqual(build(archive).returncode, 0)
            old = sha(archive)
            result = build(archive, bad_dot, regular=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(sha(archive), old)
            self.assertEqual(json.loads(archive.read_text())["index"], 3)
            self.assertEqual(set(root.iterdir()), {archive})

    def test_absent_archive_on_failure_and_matching_pair_on_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, dot = root/"regular.json", root/"fig"/"action.dot"
            self.assertEqual(build(archive, dot, regular=True).returncode, 2)
            self.assertFalse(archive.exists())
            dot.parent.mkdir()
            for regular, expected in ((False, 3), (True, 6)):
                self.assertEqual(build(archive, dot, regular=regular).returncode, 0)
                a = json.loads(archive.read_text())
                self.assertEqual(a["index"], expected)
                graph = re.findall(r'(\d+) -> (\d+) \[label="(\w)"\]', dot.read_text())
                self.assertEqual({(int(i), x, int(j)) for i, j, x in graph},
                                 {(i, x, row[a["columns"].index(x)]) for i, row in enumerate(a["table"], 1)
                                  for x in a["presentation"]["generators"]})
            self.assertEqual(set(root.iterdir()), {archive, dot.parent})
            self.assertEqual(set(dot.parent.iterdir()), {dot})

    def test_second_replace_rolls_back_old_or_absent_first(self):
        import os
        from unittest.mock import patch
        from output import publish

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, dot = root/"tri.json", root/"tri.dot"
            dot.write_text("original graph")
            replace = os.replace

            def fail_second(source, dest):
                if dest == dot:
                    raise OSError("injected second replacement failure")
                replace(source, dest)

            for old in (None, "original archive"):
                if old is not None:
                    archive.write_text(old)
                with patch("output.os.replace", side_effect=fail_second), self.assertRaises(OSError):
                    publish([(archive, "new archive"), (dot, "new graph")])
                self.assertEqual(archive.read_text() if archive.exists() else None, old)
                self.assertEqual(dot.read_text(), "original graph")
                self.assertFalse(list(root.glob(".coset-press-*")))
