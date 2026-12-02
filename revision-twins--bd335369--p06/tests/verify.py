"""Exercise the distributable CLI, an independent DOCX reader, and failure isolation."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from xml.dom import minidom

from docx import Document

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import revision_twins as rt

FERRY = BASE / "examples/ferry.docx"
NOTICE = BASE / "examples/notice.docx"


def cli(source, output):
    return subprocess.run([sys.executable, "-B", str(BASE / "revision_twins.py"), str(source), str(output)],
                          text=True, capture_output=True)


def pandoc(path, mode):
    return subprocess.check_output(["pandoc", "--track-changes=" + mode, str(path), "-t", "plain"])


def changed_package(source, target, part, change):
    with ZipFile(source) as original, ZipFile(target, "w") as altered:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == part:
                data = change(data)
            altered.writestr(entry, data)


class Exports(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.out = self.work / "delivery"

    def test_ferry_delivery(self):
        result = cli(FERRY, self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        ledger = json.loads((self.out / "changes.json").read_text())
        self.assertEqual(ledger["revision_count"], 9)
        by_id = {int(row["id"]): row for row in ledger["changes"]}
        self.assertEqual(sorted(by_id), list(range(10, 19)))
        self.assertEqual(by_id[12]["text"], " 17:10 ")
        self.assertEqual(by_id[12]["author"], "陆遥")
        self.assertEqual(by_id[13]["date"], "2026-05-14T09:30:00Z")
        self.assertIn("w:tc[2]", by_id[16]["path"])
        self.assertEqual(by_id[10]["part"], "word/header1.xml")
        self.assertEqual(by_id[18]["part"], "word/footer1.xml")
        self.assertEqual(by_id[16]["paragraph"], 8)
        with ZipFile(FERRY) as source:
            for mode, clock, style, hall, header, footer in (
                ("accept", "18:20", "bold", "西厅", "发布", "B"),
                ("reject", "17:10", "italic", "东厅", "试行", ""),
            ):
                target = self.out / (mode + "ed.docx")
                doc = Document(target)
                self.assertEqual(doc.paragraphs[1].text, f"最后一班从北岸开出的时间为 {clock} ，请在栈桥验票。")
                self.assertTrue(getattr(doc.paragraphs[1].runs[2], style))
                self.assertEqual(doc.tables[0].cell(1, 1).text, hall)
                self.assertEqual(doc.sections[0].header.paragraphs[0].text, "港务处 / " + header)
                self.assertEqual(doc.sections[0].footer.paragraphs[0].text, "运营记录 " + footer)
                self.assertEqual(len(doc.inline_shapes), 1)
                self.assertEqual(pandoc(FERRY, mode), pandoc(target, "accept"))
                with ZipFile(target) as output:
                    self.assertEqual(source.namelist(), output.namelist())
                    modified = {n for n in source.namelist() if source.read(n) != output.read(n)}
                    self.assertEqual(modified, {"word/document.xml", "word/header1.xml", "word/footer1.xml"})
                    for name in modified:
                        root = minidom.parseString(output.read(name))
                        for tag in ("ins", "del", "delText"):
                            self.assertEqual(len(root.getElementsByTagNameNS(rt.W, tag)), 0)
                second = self.work / mode
                self.assertEqual(rt.export(target, second), 0)
                for replay in second.glob("*.docx"):
                    self.assertEqual(pandoc(target, "accept"), pandoc(replay, "accept"))
        print("ferry: 9 revisions, 3 edited parts, stable image, same relationships; Pandoc and python-docx agree")

    def test_writer_and_no_changes(self):
        self.assertEqual(rt.export(NOTICE, self.out), 2)
        for mode, clock in (("accept", "18:20"), ("reject", "17:10")):
            file = self.out / (mode + "ed.docx")
            self.assertEqual(pandoc(NOTICE, mode), pandoc(file, "accept"))
            self.assertIn(clock, Document(file).paragraphs[1].text)
        import docx
        real_template = Path(docx.__file__).parent / "templates/default.docx"
        self.assertEqual(rt.export(real_template, self.work / "template"), 0)
        Document(self.work / "template/accepted.docx")
        print("writer: original RTF via LibreOffice, 2 decisions; python-docx distribution template: 0 decisions")

    def test_structural_errors_have_location(self):
        cases = [("word/document.xml", "<w:p>", '<w:p><w:pPr><w:rPr><w:del w:id="987"/></w:rPr></w:pPr>', "w:rPr[1]/w:del[1]"),
                 ("word/document.xml", "<w:tr>", '<w:tr><w:trPr><w:ins w:id="987"/></w:trPr>', "w:trPr[1]/w:ins[1]"),
                 ("word/document.xml", "<w:p>", '<w:p><w:pPr><w:pPrChange w:id="987"/></w:pPr>', "w:pPrChange[1]"),
                 ("word/document.xml", "<w:p>", '<w:p><w:moveFromRangeStart w:id="987"/>', "w:moveFromRangeStart[1]"),
                 ("word/settings.xml", "</w:settings>", '<w:ins w:id="987"/></w:settings>', "w:settings[1]/w:ins[1]")]
        for i, (part, needle, newval, path) in enumerate(cases):
            with self.subTest(case=path):
                altered = self.work / f"unsupported-{i}.docx"
                def replace(data):
                    self.assertIn(needle.encode(), data)
                    return data.replace(needle.encode(), newval.encode(), 1)
                changed_package(FERRY, altered, part, replace)
                result = cli(altered, self.out)
                self.assertEqual(result.returncode, 2)
                self.assertIn(part, result.stderr)
                self.assertIn(path, result.stderr)
                self.assertFalse(self.out.exists())
        print("unsupported: paragraph mark, table row, property change, movement, non-story revision; no outputs")

    def test_atomic_failure(self):
        real_write = rt.write_docx
        def fail_second(dest, *args):
            if dest.name == "rejected.docx":
                raise OSError("simulated full volume")
            real_write(dest, *args)
        with patch.object(rt, "write_docx", side_effect=fail_second):
            with self.assertRaisesRegex(OSError, "full volume"):
                rt.export(FERRY, self.out)
        self.assertEqual(list(self.work.iterdir()), [])
        self.assertEqual(rt.export(FERRY, self.out), 9)
        before = {p.name: sha256(p.read_bytes()).hexdigest() for p in self.out.iterdir()}
        self.assertEqual(cli(NOTICE, self.out).returncode, 2)
        self.assertEqual(before, {p.name: sha256(p.read_bytes()).hexdigest() for p in self.out.iterdir()})
        damaged = self.work / "broken.docx"
        damaged.write_bytes(b"damaged")
        result = cli(damaged, self.work / "broken")
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.work / "broken").exists())
        print("atomic: failure after first DOCX cleaned; retry succeeded; prior 3 file hashes unchanged")


if __name__ == "__main__":
    unittest.main(verbosity=2)
