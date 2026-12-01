import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import compare, run
from foundry import Policy, compose
from oracle import reference

ROOT = Path(__file__).resolve().parent


class Composition(unittest.TestCase):
    def test_exhaustive_corpus(self):
        result = run()
        self.assertEqual(result["generated"]["generated"], 640)
        self.assertGreater(result["generated"]["tied_minimum"], 0)
        self.assertGreater(result["generated"]["greedy_costlier"], 0)

    def test_tied_optimum(self):
        self.assertEqual(reference("an an an ink", 5), (532, 2))
        self.assertEqual(compare("an an an ink", Policy(5))["optimum"], 532)

    def test_mandatory_soft_hyphen_and_coupling(self):
        text = "ab\u00adcd\u00adefg"
        result = compose(text, Policy(3))["optimal"]
        self.assertEqual([line["preview"] for line in result["lines"]], ["ab-", "cd-", "efg"])
        self.assertEqual(result["lines"][1]["charges"]["consecutive_hyphens"], 160)
        self.assertEqual(result["total_cost"], 280)
        self.assertEqual(compose(text, Policy(3, 45, 0))["optimal"]["total_cost"], 120)

    def test_hard_resets_and_blank_lines(self):
        text = "a\r\n\n  b  \n"
        result = compose(text, Policy(8))["optimal"]
        self.assertEqual([line["source"] for line in result["lines"]], ["a\r\n", "\n", "  b  \n"])
        self.assertEqual(result["lines"][-1]["glue_offsets"], [])
        self.assertEqual(compose("", Policy(8))["optimal"]["lines"], [])

    def test_infeasible_nbsp_has_source_location(self):
        result = compose("ok\nfig\u00a07", Policy(4))["optimal"]
        self.assertEqual(result["status"], "infeasible")
        self.assertEqual(result["furthest_reachable_offset"], 3)
        self.assertEqual(result["next_span"], "fig\u00a07")
        self.assertEqual(result["minimum_next_line_quarters"], 20)

    def test_glue_widths(self):
        result = compose("a b c", Policy(4))["optimal"]
        self.assertEqual(result["lines"][0]["each_glue_quarters"], "2")
        result = compose("a b c d e f", Policy(6))["greedy"]
        self.assertEqual(result["lines"][0]["each_glue_quarters"], "8/3")

    def call(self, data, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "foundry.py"), *args],
                              input=data, capture_output=True, check=False)

    def test_cli_reversible_and_deterministic(self):
        data = (ROOT / "examples/press-note.txt").read_bytes().replace(b"\n", b"\r\n")
        args = ("--json", "--width", "18")
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "source.txt"
            file.write_bytes(data)
            first = self.call(b"", str(file), *args)
            self.assertEqual(file.read_bytes(), data)
        second = self.call(data, *args)
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
        result = json.loads(second.stdout)
        for algorithm in ["optimal", "greedy"]:
            self.assertEqual("".join(i["source"] for i in result[algorithm]["lines"]).encode(), data)

    def test_invalid_cli_and_unreachable(self):
        cases = [(b"x\ty", "U+0009"), (b"x\ry", "offset 1"),
                 (b"\xff", "utf-8"), ("a\u00ad b".encode(), "offset 1"),
                 ("张".encode(), "U+5F20")]
        for data, expected in cases:
            with self.subTest(data=data):
                result = self.call(data, "--width", "3")
                self.assertEqual(result.returncode, 2)
                self.assertIn(expected.encode(), result.stderr)
                self.assertEqual(result.stdout, b"")
        self.assertEqual(self.call(b"a", "--width", "0").returncode, 2)
        self.assertEqual(self.call(b"a", "--width", "4", "--hyphen", "-1").returncode, 2)
        result = self.call(b"toolong", "--width", "4", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["optimal"]["next_break_offset"], 7)


if __name__ == "__main__":
    unittest.main()
