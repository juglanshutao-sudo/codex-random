from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

from foundry import Policy, compose
from frontier_experiment import run, verify
from proof import SVG, positions, render

ROOT = Path(__file__).resolve().parent


class CountAndDrawing(unittest.TestCase):
    def call(self, module, data, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / module), "-", *args],
                              input=data, capture_output=True, check=False)

    def test_zero_empty_blank_and_mandatory(self):
        self.assertEqual(verify("", Policy(5)), {0: 0})
        self.assertEqual(verify("\n\r\n", Policy(5)), {2: 20})
        self.assertEqual(verify("a\u00a0b", Policy(2)), {})
        self.assertEqual(verify("a b c d", Policy(6))[1], 34)
        self.assertEqual(verify("a b c d", Policy(6))[2], 30)
        verify("a b c d\r\nx y z w", Policy(6))

    def test_generated_profiles(self):
        result = run()["oracle_comparison"]
        self.assertEqual(result["documents"], 220)
        self.assertGreater(result["reachable_counts_checked"], 220)

    def test_source_positions_and_svg(self):
        source = "<a & ab\u00adcd\u00adefg\r\n\n X\u00a0Y "
        policy = Policy(5)
        report = compose(source, policy, frontier=True)
        for name in ("optimal", "greedy"):
            root = ET.fromstring(render(report, name))
            rows = root.findall(f"{{{SVG}}}g")
            self.assertEqual(len(rows), len(report[name]["lines"]))
            for line, row in zip(report[name]["lines"], rows):
                glyphs = list(positions(line))
                self.assertEqual("".join(g[0] for g in glyphs), line["preview"])
                self.assertEqual(sum((g[3] for g in glyphs), Fraction()),
                                 4 * policy.width - line["right_margin_quarters"])
                with_meta = [node for node in row if "data-source" in node.attrib]
                expected = [g for g in glyphs if g[0] not in (" ", "\u00a0") or g[4]]
                self.assertEqual([int(node.get("data-source")) for node in with_meta],
                                 [g[1] for g in expected])
                for element, glyph in zip(with_meta, expected):
                    char, offset, x, width, elastic = glyph
                    self.assertEqual(Fraction(element.get("data-x-quarters")), x)
                    self.assertEqual(Fraction(element.get("data-width-quarters")), width)
                    self.assertEqual(element.tag, f"{{{SVG}}}" + ("rect" if elastic else "text"))
                    if not elastic:
                        self.assertEqual(element.text, char)
                        self.assertIn(source[offset], (char, "\u00ad"))
        self.assertIn("&lt;", render(report, "optimal"))
        with self.assertRaises(ValueError):
            render(report, "exact")

    def test_press_handoff_and_unreachable_count(self):
        ink = (ROOT / "examples/press-note.txt").read_bytes()
        args = ("--width", "18", "--lines", "13", "--json")
        result = self.call("foundry.py", ink, *args)
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["exact"]["lines"]), 13)
        self.assertEqual(report["exact"]["total_cost"], 2108)
        svg = self.call("proof.py", result.stdout, "--layout", "exact")
        self.assertEqual(svg.returncode, 0)
        self.assertEqual(len(ET.fromstring(svg.stdout).findall(f"{{{SVG}}}g")), 13)
        self.assertEqual("".join(x["source"] for x in report["exact"]["lines"]).encode(), ink)
        for n, code in [("11", 1), ("-1", 2)]:
            result = self.call("foundry.py", ink, "--width", "18", "--lines", n, "--json")
            self.assertEqual(result.returncode, code)
        self.assertEqual(self.call("foundry.py", "墨".encode(), *args).returncode, 2)
        result = self.call("foundry.py", b"\t", "--width", "18", "--frontier")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"U+0009", result.stderr)
        self.assertEqual(self.call("proof.py", b"{}", "--layout", "exact").returncode, 2)


if __name__ == "__main__":
    unittest.main()
