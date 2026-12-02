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


class BundleIntegrity(unittest.TestCase):
    def test_source_filename_and_aliases_survive(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            source = directory / "worksheet.txt"
            pattern = "ring 3\nR2: sc*3"
            source.write_text(pattern)
            for name in ("worksheet.txt", "by-symlink.round", "by-hardlink.round"):
                alias = directory / name
                if "symlink" in name:
                    alias.symlink_to(source)
                if "hardlink" in name:
                    import os
                    os.link(source, alias)
                result = subprocess.run([sys.executable, "stitchround.py", str(alias), "-o", root],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn("source", result.stderr)
                self.assertEqual(source.read_text(), pattern)
                self.assertFalse((directory / "map.json").exists())

    def test_obstruction_preserves_all_prior_files(self):
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root) / "edition"
            dest.mkdir()
            (dest/"chart.svg").mkdir()
            (dest/"worksheet.txt").write_bytes(b"prior sheet")
            result = subprocess.run([sys.executable, "stitchround.py", "examples/tidecup.round",
                                     "-o", str(dest)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual((dest/"worksheet.txt").read_bytes(), b"prior sheet")
            self.assertEqual(sorted(p.name for p in dest.iterdir()), ["chart.svg", "worksheet.txt"])

    def test_recompile_same_bundle_and_preserve_conflicting_edition(self):
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root)/"edition"
            args = [sys.executable, "stitchround.py", "examples/tidecup.round", "-o", str(dest)]
            subprocess.run(args, check=True, capture_output=True)
            original_time = (dest/"map.json").stat().st_mtime_ns
            subprocess.run(args, check=True, capture_output=True)
            self.assertEqual((dest/"map.json").stat().st_mtime_ns, original_time)
            (dest/"chart.svg").write_text("hand-edited")
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            self.assertEqual((dest/"chart.svg").read_text(), "hand-edited")


class PaperLookup(unittest.TestCase):
    def test_printed_shaping_rows_match_hand_traced_locations(self):
        from printwork import chart_svg, print_html, worksheet
        from html.parser import HTMLParser

        class Tables(HTMLParser):
            def __init__(self):
                super().__init__()
                self.rows, self.row, self.cell = [], None, None

            def handle_starttag(self, tag, attrs):
                if tag == "tr":
                    self.row = []
                elif tag == "td":
                    self.cell = []

            def handle_data(self, data):
                if self.cell is not None:
                    self.cell.append(data)

            def handle_endtag(self, tag):
                if tag == "td" and self.cell is not None:
                    self.row.append("".join(self.cell))
                    self.cell = None
                if tag == "tr" and self.row is not None:
                    self.rows.append(self.row)
                    self.row = None

        doc = sr.compile_pattern("ring 6\nR2: (inc dec)*2")
        tables = Tables()
        tables.feed(print_html(doc, chart_svg(doc)))
        expected = [
            ["inc", "1.1", "2.1, 2.2", "L2:6 · 1/2"],
            ["dec", "1.2, 1.3", "2.3", "L2:10 · 1/2"],
            ["inc", "1.4", "2.4, 2.5", "L2:6 · 2/2"],
            ["dec", "1.5, 1.6", "2.6", "L2:10 · 2/2"],
        ]
        self.assertEqual([r for r in tables.rows if r and r[0] in ("inc","dec")], expected)
        for row in expected:
            self.assertIn(" | ".join(row), worksheet(doc))

    def test_paper_chart_has_numbered_checkpoints_without_hover(self):
        from xml.etree import ElementTree
        from printwork import chart_svg
        obj = ElementTree.fromstring(chart_svg(sr.compile_pattern("ring 18")))
        labels = [t.text for t in obj.findall(".//{*}text")]
        self.assertIn("R1", labels)
        for address in ["6","11","16"]:
            self.assertIn(address, labels)
