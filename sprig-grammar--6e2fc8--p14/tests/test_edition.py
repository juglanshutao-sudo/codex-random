from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

CLI = Path(__file__).resolve().parents[1] / "sprig.py"
SAMPLE = '''title Bounded fork
paper 105 148 #f7f2e7
ink soot #17212b
shape sliver M 0 0 L 2 0 L 1 2 Z
start fork
limit fork 3
rule fork 1
  mark sliver soot
  call fork 0 3 0 1 1
  call fork 2 0 90 1 1
'''


class Edition(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rule = self.root / "work.sprig"
        self.rule.write_text(SAMPLE, encoding="utf8")

    def render(self, name="edition", *options):
        return subprocess.run([sys.executable, str(CLI), str(self.rule),
                               str(self.root/name), *options], capture_output=True, text=True)

    def test_full_binary_tree_known_solution(self):
        run = self.render("one", "--seeds", "4,8")
        self.assertEqual(run.returncode, 0, run.stderr)
        folder = self.root / "one"
        book = json.loads((folder / "edition.json").read_bytes())
        self.assertEqual(len(book["plates"]), 2)
        for plate in book["plates"]:
            self.assertEqual((plate["marks"], plate["expanded"], plate["pruned"]), (7, 7, 8))
            svg = ET.parse(folder / plate["file"])
            self.assertEqual(svg.getroot().get("width"), "105mm")
            self.assertEqual(len(svg.findall(".//{*}use")), 7)
        self.rule = folder / "source.sprig"
        self.assertEqual(self.render("two", "--seeds", "4,8").returncode, 0)
        for path in folder.iterdir():
            self.assertEqual(path.read_bytes(), (self.root/"two"/path.name).read_bytes())

    def test_bad_link_in_unselected_rule_is_diagnosed_before_writing(self):
        self.rule.write_text(SAMPLE + "rule lost 1\n  call missing\n")
        run = self.render()
        self.assertEqual(run.returncode, 2)
        self.assertIn("line 12", run.stderr)
        self.assertIn("missing", run.stderr)
        self.assertFalse((self.root/"edition").exists())

    def test_hard_budget_aborts_publication(self):
        run = self.render("edition", "--budget", "5")
        self.assertEqual(run.returncode, 2)
        self.assertIn("budget", run.stderr)
        self.assertFalse((self.root/"edition").exists())

    def test_existing_output_preserved(self):
        dest = self.root / "edition"
        dest.mkdir()
        (dest/"keep").write_text("saved")
        self.assertEqual(self.render().returncode, 2)
        self.assertEqual([p.name for p in dest.iterdir()], ["keep"])
