"""Test manuscript subset exports including an external rendered-bibliography oracle."""
from decimal import Decimal
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples"


def rendered_ids(nodes):
    if isinstance(nodes, dict):
        if nodes.get("t") == "Div" and "csl-entry" in nodes["c"][0][1]:
            yield nodes["c"][0][0][len("ref-"):]
        for value in nodes.values():
            yield from rendered_ids(value)
    elif isinstance(nodes, list):
        for value in nodes:
            yield from rendered_ids(value)


class ExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)

    def export(self, doc, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "citation_hop.py"), str(doc),
                               "--format", "csljson", *args], capture_output=True, text=True)

    def test_full_records_in_source_order_and_exact_numbers(self):
        source = self.directory / "refs.json"
        text = (SAMPLE / "library.json").read_text().replace('"issued":',
                     '"custom":{"calibration":0.12345678901234567890123456789}, "issued":')
        source.write_text(text)
        run = self.export(SAMPLE / "manuscript.json", source, SAMPLE / "recovered.json")
        self.assertEqual(0, run.returncode, run.stderr)
        records = json.loads(run.stdout, parse_float=Decimal)
        self.assertEqual([r["id"] for r in records], ["transect-2018", "field-protocol", "harbor-2024"])
        self.assertEqual(records[:2], json.loads(text, parse_float=Decimal)[:2])

    def test_no_partial_export_when_ambiguous_and_strict_unused(self):
        destination = self.directory / "export.json"
        for libs in [(SAMPLE / "library.json", SAMPLE / "merge.json"),
                     (SAMPLE / "library.json", SAMPLE / "recovered.json", "--strict-unused")]:
            run = self.export(SAMPLE / "manuscript.json", *libs, "-o", destination)
            self.assertEqual(1, run.returncode)
            self.assertIn("blocked", run.stderr)
            self.assertEqual("", run.stdout)
            self.assertFalse(destination.exists())

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc needed for rendered bibliography oracle")
    def test_export_matches_rendered_bibliography(self):
        fixtures = {
            "group and note": "A [@transect-2018; @field-protocol]. B[^n].\n\n[^n]: [@archived-dune].",
            "metadata and literal": '---\ntitle: "Title [@field-protocol]"\n---\n\n`@archived-dune`',
            "explicit nocite": "---\nnocite: |\n  @archived-dune\n---\n\nBody @transect-2018.",
            "wildcard": "---\nnocite: |\n  @*\n---\n\nNo body citation.",
            "empty": "Literal `@transect-2018`.",
        }
        for name, manuscript in fixtures.items():
            with self.subTest(name=name):
                ast_path = self.directory / "manuscript.json"
                reader = ["pandoc", "-f", "markdown+citations", "-t", "json"]
                ast = subprocess.check_output(reader, input=manuscript, text=True)
                ast_path.write_text(ast)
                rendered = subprocess.check_output(
                    reader + ["--citeproc", "--bibliography", str(SAMPLE / "library.json")],
                    input=manuscript, text=True)
                expected = sorted(rendered_ids(json.loads(rendered)))
                result = self.export(ast_path, SAMPLE / "library.json")
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(expected, sorted(r["id"] for r in json.loads(result.stdout)))


if __name__ == "__main__":
    unittest.main()
