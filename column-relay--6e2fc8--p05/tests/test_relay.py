from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from relay import Issue, METS, HREF, read_line


class Extraction(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / "paper"
        shutil.copytree(ROOT / "examples/river", self.folder)
        self.mets = self.folder / "issue.xml"

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "relay.py"), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def change(self, path, before, after):
        data = path.read_text()
        self.assertIn(before, data)
        path.write_text(data.replace(before, after))

    def test_cli_bundle_and_order(self):
        self.assertEqual([a["id"] for a in json.loads(self.cli("list", self.mets).stdout)], ["ferry", "market"])
        out = self.folder / "result"
        cmd = ("extract", self.mets, "ferry", "--out", out)
        self.assertEqual(self.cli(*cmd).returncode, 0)
        self.assertEqual((out/"article.txt").read_text(), (ROOT/"evidence/ferry/article.txt").read_text())
        report = json.loads((out/"article.json").read_text())
        self.assertEqual(report, json.loads((ROOT/"evidence/ferry/article.json").read_text()))
        parts = report["segments"][1]["parts"]
        self.assertEqual([p["file_id"] for p in parts], ["OCR_A", "OCR_D"])
        self.assertEqual(parts[1]["physical_pages"][0]["label"], "IV")
        self.assertEqual(parts[1]["bbox"], ["880","170","740","80"])
        self.assertEqual(json.loads((out/"errors.json").read_text()), [])
        self.assertEqual(json.loads(self.cli(*cmd).stderr)["code"], "output_exists")

    def test_partial_data(self):
        self.change(self.mets, 'BEGIN="watch"', 'BEGIN="vanished"')
        out = self.folder / "out"
        self.assertEqual(self.cli("extract", self.mets, "ferry", "--out", out).returncode, 1)
        report = json.loads((out / "article.json").read_text())
        self.assertFalse(report["complete"])
        self.assertEqual(report["errors"], json.loads((out / "errors.json").read_text()))
        self.assertEqual(report["errors"][0]["region"], "vanished")
        self.assertIn("[missing_region]", (out / "article.txt").read_text())
        self.assertIn("sounded twice", (out / "article.txt").read_text())

    def test_duplicate_region(self):
        self.change(self.folder/"alto/back.xml", 'ID="watch" HPOS', 'ID="lead" HPOS')
        self.assertEqual([e["code"] for e in Issue(self.mets).extract("ferry")["errors"]],
                         ["ambiguous_region", "missing_region"])

    def test_nonportable_reference(self):
        self.change(self.mets, "alto/back.xml", "../back.xml")
        self.assertEqual(Issue(self.mets).extract("ferry")["errors"][0]["code"], "outside_package")

    def test_missing_file(self):
        (self.folder/"alto/back.xml").unlink()
        self.assertEqual(Issue(self.mets).extract("ferry")["errors"][0]["code"], "source_unreadable")

    def test_malformed_input(self):
        self.mets.write_text("<mets")
        self.assertEqual(json.loads(self.cli("list", self.mets).stderr)["code"], "malformed_xml")

    def test_markup_preserves_hyphen(self):
        line = ET.fromstring('<TextLine><String CONTENT="un"/><HYP CONTENT="-"/></TextLine>')
        self.assertEqual(read_line(line)["text"], "un-")

    def test_missing_article(self):
        out = self.folder / "none"
        run = self.cli("extract", self.mets, "absent", "--out", out)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stderr)["code"], "missing_article")
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
