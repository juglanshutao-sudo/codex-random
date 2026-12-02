import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, "dep5atlas.py", *args], cwd=ROOT,
                          text=True, capture_output=True)


class Handoff(unittest.TestCase):
    def test_reopen_reports(self):
        audit = run("audit", "demo/source", "demo/before.dep5")
        self.assertEqual(audit.returncode, 0, audit.stderr)
        self.assertEqual(audit.stdout, (ROOT / "demo/audit.txt").read_text())
        args = ["diff", "demo/source", "demo/before.dep5", "demo/after.dep5"]
        self.assertEqual(run(*args).stdout, (ROOT / "demo/reroll.txt").read_text())
        report = json.loads(run(*args, "--json").stdout)
        self.assertEqual(report, json.loads((ROOT / "demo/reroll.json").read_text()))
        self.assertEqual([(c["path"], c["reasons"]) for c in report["changes"]],
                         [("assets/grid.txt", ["coverage-gained"]),
                          ("src/detail/glyph.c", ["copyright", "rule"])])

    def test_explain_and_failure(self):
        ok = run("explain", "demo/after.dep5", "src/detail/glyph.c", ".release", "--json")
        rows = json.loads(ok.stdout)["paths"]
        self.assertEqual([h["id"] for h in rows[0]["chain"]], [1, 2])
        self.assertIsNone(rows[1]["winner"])
        for args in [("audit", "demo/absent", "demo/before.dep5"),
                     ("explain", "demo/before.dep5", "/usr/sbin/adduser"),
                     ("audit", "demo/source", "demo/source/.release")]:
            failure = run(*args)
            self.assertEqual(failure.returncode, 2)
            self.assertEqual(failure.stdout, "")
            self.assertTrue(failure.stderr.startswith("dep5atlas:"))
