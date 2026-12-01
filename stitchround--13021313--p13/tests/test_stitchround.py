import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import stitchround as sr


class Topology(unittest.TestCase):
    def test_mixed_round_hand_trace(self):
        result = sr.compile_pattern("ring 4\nR2: inc dec sc\n")["rounds"][1]
        self.assertEqual([s["parents"] for s in result["stitches"]], [
            ["1.1"], ["1.1"], ["1.2", "1.3"], ["1.4"]])
        self.assertEqual([s["next"] for s in result["stitches"]], ["2.2", "2.3", "2.4", "2.1"])

    def test_nested_repeat_source_occurrences(self):
        result = sr.compile_pattern("ring 8\nR2: ((sc)*2 inc dec)*1 sc*3\n")
        stitches = result["rounds"][1]["stitches"]
        self.assertEqual([s["parents"] for s in stitches][-4:], [
            ["1.4", "1.5"], ["1.6"], ["1.7"], ["1.8"]])
        self.assertEqual(stitches[1]["source"]["col"], 7)
        self.assertEqual([i["iteration"] for i in stitches[1]["source"]["repeats"]], [1,2])
        self.assertEqual(result["rounds"][0]["stitches"][2]["children"], ["2.3", "2.4"])

    def test_under_and_over_show_round_and_token(self):
        for line, expected in [("R2: sc*2", "unused 1.3..1.3"), ("R2: (dec)*2", "needs 2")]:
            with self.subTest(line=line), self.assertRaises(sr.PatternError) as error:
                sr.compile_pattern("ring 3\n" + line)
            self.assertIn(expected, str(error.exception))
            self.assertIn("line 2", str(error.exception))
            self.assertIn("^", str(error.exception))

    def test_malformed_sources_are_diagnostics(self):
        for source in ["", "ring 0", "ring 2\nR3: sc*2", "ring 2\nR2: ()*2",
                       "ring 1\nR2: sc*0", "ring 2\nR2: (sc", "ring 4\nR2: sc+sc"]:
            with self.subTest(source=source), self.assertRaises(sr.PatternError):
                sr.compile_pattern(source)

    def test_cli_exports_whole_pattern(self):
        with tempfile.TemporaryDirectory() as dest:
            run = subprocess.run([sys.executable, "stitchround.py", "examples/tidecup.round",
                                  "-o", dest], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            output = Path(dest)
            graph = json.loads((output/"map.json").read_text())
            self.assertEqual([len(r["stitches"]) for r in graph["rounds"]], [6,12,18,18,15,15])
            for f in ["chart.svg", "worksheet.txt", "print.html"]:
                self.assertGreater((output/f).stat().st_size, 200)
