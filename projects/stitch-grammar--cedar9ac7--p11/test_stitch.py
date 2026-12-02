import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASE = "CO 4\n1 RS: K, K2TOG, KFB => 4\n2 WS: K2TOG, K, YO, K => 4\n3 RS: [K2]x2 => 4\n"


class CompilerTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "stitch.py"), *map(str, args)],
                              capture_output=True, text=True)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "pattern.knit"
        self.source.write_text(CASE)

    def test_split_merge_turn_and_yarn_over_origins(self):
        for target, roots in [("3:1", ["0:1"]), ("3:2", ["0:2", "0:3"]), ("3:3", ["2:3"])]:
            with self.subTest(target=target):
                proc = self.run_cli("trace", self.source, target)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(proc.stdout.strip(), "trace emitted no result")
                result = json.loads(proc.stdout)
                self.assertEqual(result["origins"], roots)
                self.assertIn(target, result["nodes"])
        result = json.loads(self.run_cli("trace", self.source, "3:1").stdout)
        self.assertEqual(result["nodes"]["2:1"]["parents"], ["1:1", "1:2"])

    def test_nested_fixed_repeats_account_for_every_stitch(self):
        self.source.write_text("CO 10\n1 RS: K, [[K, P]x2]x2, K => 10\n")
        proc = self.run_cli("check", self.source)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("10 -> 10", proc.stdout)

    def test_error_caret_points_to_repeated_operation(self):
        proc = self.run_cli("check", ROOT / "examples/overspent.knit")
        self.assertEqual(proc.returncode, 2)
        self.assertIn(":2:15:", proc.stderr)
        self.assertIn("K2TOG", proc.stderr)
        self.assertIn("iteration 3/3", proc.stderr)

    def test_check_rejects_bad_counts_sides_and_nested_syntax(self):
        for row in ["1 RS: K3", "1 WS: K4", "1 RS: K4 => 3", "1 RS: [K2]x0", "1 RS: []x2", "1 RS: [K2", "1 RS: Q4"]:
            with self.subTest(row=row):
                self.source.write_text(f"CO 4\n{row}\n")
                proc = self.run_cli("check", self.source)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("^", proc.stderr)

    def test_svg_row_geometry_and_split_group(self):
        dest = Path(self.temp.name) / "chart.svg"
        proc = self.run_cli("chart", self.source, "-o", dest)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(dest.exists())
        doc = ET.parse(dest)
        groups = doc.findall(".//{*}g[@data-op]")
        rs = [g for g in groups if g.get("data-row") == "1"]
        self.assertEqual([(g.get("data-op"), g.get("data-cols")) for g in rs],
                         [("KFB", "1-2"), ("K2TOG", "3"), ("K", "4")])
        row_y = {g.get("data-row"): float(g.find("{*}rect").get("y")) for g in groups}
        self.assertGreater(row_y["1"], row_y["3"])

    def test_long_title_wraps_and_reserves_title_height(self):
        title = "Double eyelet border and tapered rib swatch for the winter sleeve alteration - size medium"
        pattern = self.source.with_name(title + ".knit")
        pattern.write_text(CASE)
        dest = pattern.with_suffix(".svg")
        proc = self.run_cli("chart", pattern, "-o", dest)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        doc = ET.parse(dest)
        heading = doc.findall(".//{*}text[@data-role='title']")
        self.assertGreater(len(heading), 1)
        self.assertEqual(" ".join(x.text for x in heading), title)
        self.assertLess(float(heading[-1].get("y")), min(float(rect.get("y")) for rect in
                        doc.findall(".//{*}g[@data-op]/{*}rect")) - 40)

    def test_fill_keeps_both_edges_across_sizes_and_counts_consumed_loops(self):
        for cast, repeats in [(2, 0), (6, 1), (10, 2), (14, 3)]:
            with self.subTest(cast=cast):
                self.source.write_text(f"CO {cast}\n1 RS: K, [[YO, K2TOG]x2]*, P\n")
                proc = self.run_cli("check", self.source)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn(f"fill ×{repeats}", proc.stdout)
                self.assertIn(f"{cast} -> {cast}", proc.stdout)
                result = json.loads(self.run_cli("trace", self.source, "1:1").stdout)
                self.assertEqual(result["nodes"]["1:1"]["operation"], "P")
                self.assertEqual(result["origins"], ["0:1"])

    def test_fill_solves_using_inputs_even_when_output_grows(self):
        self.source.write_text("CO 5\n1 RS: K, [KFB]*, K => 8\n2 WS: [P]* => 8\n")
        proc = self.run_cli("check", self.source)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("fill ×3", proc.stdout)
        self.assertIn("fill ×8", proc.stdout)

    def test_ambiguous_and_impossible_fills_explain_failure(self):
        for row, reason in [("K, [K2]*, K", "remainder 1"), ("[YO]*, K5", "consumes no old"),
                            ("[K]*, [P]*", "one fill"), ("[[K]*]x2", "top level"),
                            ("K5, [P]*, P", "fixed instructions need 6")]:
            with self.subTest(row=row):
                self.source.write_text("CO 5\n1 RS: " + row + "\n")
                proc = self.run_cli("check", self.source)
                self.assertEqual(proc.returncode, 2)
                self.assertIn(reason, proc.stderr)

    def test_demo_and_invalid_trace(self):
        self.assertIn("11 -> 9", self.run_cli("check", ROOT / "examples/alder.knit").stdout)
        self.assertEqual(self.run_cli("trace", self.source, "3:0").returncode, 2)


if __name__ == "__main__":
    unittest.main()
