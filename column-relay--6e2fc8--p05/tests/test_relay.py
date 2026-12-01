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

    def test_interleaved_nested_caption(self):
        xml = ET.parse(self.mets)
        body = xml.find(".//*[@ID='ferry']")
        for child in list(body):
            body.remove(child)
        for owner, rid in [(body, "bell"), (None, "market-block"), (body, "lead")]:
            if owner is None:
                owner = ET.SubElement(body, METS + "div", ID="aside", TYPE="CAPTION")
            ptr = ET.SubElement(owner, METS + "fptr")
            ET.SubElement(ptr, METS + "area", FILEID="OCR_A", BEGIN=rid)
        xml.write(self.mets, encoding="utf-8")
        groups = Issue(self.mets).extract("ferry")["segments"]
        self.assertEqual([(g["div"], [p["region"] for p in g["parts"]]) for g in groups],
                         [("ferry", ["bell"]), ("aside", ["market-block"]), ("ferry", ["lead"])])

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

    def mark_split(self, first="bell", second="keeper", left="bellkeeper", right="bellkeeper"):
        for name, word, half, whole, index in [
            ("front", first, "HypPart1", left, -1),
            ("back", second, "HypPart2", right, 0),
        ]:
            file = self.folder / f"alto/{name}.xml"
            page = ET.parse(file)
            line = page.find(".//*[@ID='lead']/{*}TextLine")
            token = line.findall("{*}String")[index]
            token.set("CONTENT", word)
            token.set("ID", name + "-split")
            token.set("SUBS_TYPE", half)
            token.set("SUBS_CONTENT", whole)
            if half == "HypPart1":
                ET.SubElement(line, token.tag.replace("String", "HYP"), CONTENT="-")
            page.write(file, encoding="utf-8")

    def test_reading_joins_marked_cross_page_word(self):
        self.mark_split()
        out = self.folder / "reading"
        self.assertEqual(self.cli("extract", self.mets, "ferry", "--out", out).returncode, 0)
        report = json.loads((out / "article.json").read_text())
        crossing = report["segments"][1]
        self.assertEqual(crossing["reading_text"], "At dawn the ferry bellkeeper twice over the water.")
        self.assertIn(crossing["reading_text"], (out / "reading.txt").read_text())
        self.assertIn("bell-", (out / "article.txt").read_text())
        event, = crossing["joins"]
        self.assertEqual((event["from"]["file_id"],event["from"]["string_id"]), ("OCR_A","front-split"))
        self.assertEqual((event["to"]["file_id"],event["to"]["string_id"]), ("OCR_D","back-split"))

    def test_conflicting_or_missing_tag_stays_literal(self):
        self.mark_split(right="bell-keeper")
        group = Issue(self.mets).extract("ferry")["segments"][1]
        self.assertIn("bell- keeper", group["reading_text"])
        self.assertEqual(group["joins"], [])
        self.change(self.folder / "alto/back.xml", 'SUBS_TYPE="HypPart2"', 'SUBS_TYPE="Abbreviation"')
        self.assertEqual(Issue(self.mets).extract("ferry")["segments"][1]["joins"], [])

    def test_gap_blocks_a_join(self):
        self.mark_split()
        xml = ET.parse(self.mets)
        seq = xml.find(".//" + METS + "seq")
        seq.insert(1, ET.Element(METS + "area", FILEID="OCR_D", BEGIN="absent"))
        xml.write(self.mets, encoding="utf-8")
        group = Issue(self.mets).extract("ferry")["segments"][1]
        self.assertEqual(group["joins"], [])
        self.assertIn("bell- [missing_region OCR_D#absent] keeper", group["reading_text"])

    def test_paragraph_boundary_blocks_a_join(self):
        self.mark_split()
        xml = ET.parse(self.mets)
        seq = xml.find(".//" + METS + "seq")
        second = seq[1]
        seq.remove(second)
        watch = xml.find(".//*[@ID='watch']/" + METS + "fptr")
        watch.insert(0, second)
        xml.write(self.mets, encoding="utf-8")
        groups = Issue(self.mets).extract("ferry")["segments"]
        self.assertTrue(all(not group["joins"] for group in groups))
        self.assertTrue(groups[1]["reading_text"].endswith("bell-"))
        self.assertTrue(groups[2]["reading_text"].startswith("keeper "))

    def test_missing_article(self):
        out = self.folder / "none"
        run = self.cli("extract", self.mets, "absent", "--out", out)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stderr)["code"], "missing_article")
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
