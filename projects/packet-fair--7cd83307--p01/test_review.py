import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import paired

CLI = Path(__file__).with_name("clocklab.py")
ARRIVALS = b"arrival,flow,bytes\n0,foo,90\n"


class ReviewRegressions(unittest.TestCase):
    def test_protect_input_before_writing_either_export(self):
        for name in ("service.csv", "summary.json"):
            other = "summary.json" if name == "service.csv" else "service.csv"
            for alias in ("exact", "symlink", "hardlink"):
                with self.subTest(name=name, alias=alias), tempfile.TemporaryDirectory() as folder:
                    out = Path(folder)
                    target = out / name
                    source = target if alias == "exact" else out / "caller.csv"
                    source.write_bytes(ARRIVALS)
                    if alias == "symlink":
                        target.symlink_to(source)
                    elif alias == "hardlink":
                        os.link(source, target)
                    (out / other).write_bytes(b"previous export")
                    run = subprocess.run([sys.executable, "-B", CLI, source, "--out", out],
                                         text=True, capture_output=True)
                    self.assertEqual(run.returncode, 2)
                    self.assertIn("alias", run.stderr)
                    self.assertEqual(source.read_bytes(), ARRIVALS)
                    self.assertEqual((out / other).read_bytes(), b"previous export")

    def test_distinct_dynamic_controls(self):
        rows = [paired(i, "equal_dynamic") for i in range(24)]
        self.assertEqual(len({r["offered_sha256"] for r in rows}), 24)
        self.assertTrue(all(r["same_order"] for r in rows))
