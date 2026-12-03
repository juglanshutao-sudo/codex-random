import csv
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "run.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


class CliTests(unittest.TestCase):
    def test_demo_and_scan(self):
        p = cli("demo")
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = list(csv.DictReader(StringIO(p.stdout)))
        self.assertEqual([r["relation"] for r in rows], ["reversed", "same"])
        p = cli("scan", ROOT / "examples/tail2.csv")
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = list(csv.DictReader(StringIO(p.stdout)))
        self.assertEqual(rows[0]["relation"], "standardized_tie")
        self.assertEqual(rows[-1]["relation"], "same")
        self.assertEqual(rows[-1]["last_depth"], "360")

    def test_bad_depth_no_partial_output(self):
        p = cli("compare", ROOT / "examples/tail2.csv", "--depth", 10, 361)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("360", p.stderr)
        self.assertEqual(p.stdout, "")

    def test_reject_duplicate_and_blank_cells(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "bad.csv")
            for rows in ["x,a,2\nx,a,3\ny,b,5", "x,a,\ny,b,5", "x,a,2,extra\ny,b,5"]:
                path.write_text("group,category,count\n" + rows)
                self.assertNotEqual(cli("compare", path, "--depth", 1).returncode, 0)
