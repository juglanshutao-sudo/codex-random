from contextlib import redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZIP_STORED, ZipFile

import folio

BASE = Path(__file__).resolve().parent
NS = {"x": folio.XHTML, "o": folio.OPF, "dc": folio.DC}


class BookTests(unittest.TestCase):
    def test_reopen_archive(self):
        with TemporaryDirectory() as folder:
            _, files = folio.prepare(BASE / "example/folio.json")
            book = Path(folder, "one.epub")
            folio.write_epub(files, book)
            first = book.read_bytes()
            _, rebuilt = folio.prepare(BASE / "example/folio.json")
            folio.write_epub(rebuilt, book)
            self.assertEqual(first, book.read_bytes())
            with ZipFile(book) as archive:
                self.assertIsNone(archive.testzip())
                entry = archive.infolist()[0]
                self.assertEqual((entry.filename, entry.compress_type), ("mimetype", ZIP_STORED))
                self.assertEqual(archive.read("mimetype"), b"application/epub+zip")
                pkg_path = ET.fromstring(archive.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
                pkg = ET.fromstring(archive.read(pkg_path))
                refs = {r.get("id"): r.get("href") for r in pkg.findall("o:manifest/o:item", NS)}
                spine = [refs[r.get("idref")] for r in pkg.findall("o:spine/o:itemref", NS)]
                self.assertEqual(spine, [f"chapter-{i:03d}.xhtml" for i in (1, 2, 3)])
                for path in refs.values():
                    self.assertIn("EPUB/" + path, archive.namelist())
                docs = {path: ET.fromstring(archive.read("EPUB/" + path))
                        for path in refs.values() if path.endswith(".xhtml")}
                for doc in docs.values():
                    self.assertEqual(doc.get("lang"), "zh-Hans")
                    for a in doc.findall(".//x:a", NS):
                        url = urlsplit(a.get("href"))
                        if not url.scheme:
                            self.assertIn(url.path, docs)
                            if url.fragment:
                                target = {e.get("id") for e in docs[url.path].iter()}
                                self.assertIn(unquote(url.fragment), target)
                last = docs[spine[-1]]
                self.assertIn("=> 这行", last.find(".//x:pre", NS).text)
                self.assertEqual(last.findall(".//x:h2", NS)[1].get("id"), "两次回声-2")
                self.assertIn("gemini://geminiprotocol.net/", [e.get("href") for e in last.findall(".//x:a", NS)])
                self.assertIsNotNone(docs["nav.xhtml"].find(".//x:ol/x:li/x:ol/x:li/x:ol", NS))

    def test_error_keeps_last_book_and_source(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            conf = root / "folio.json"
            data = {"title":"A", "language":"en", "origin":"gemini://example.org",
                    "modified":"2025-01-02T00:00:00Z", "chapters":["index.gmi"]}
            conf.write_text(json.dumps(data))
            source = root / "index.gmi"
            source.write_text("# Valid\n")
            out = root / "book.epub"
            _, files = folio.prepare(conf)
            folio.write_epub(files, out)
            old = out.read_bytes()
            source.write_text("# Valid\n=> #absent Missing heading\n")
            with patch("sys.argv", ["folio", "build", str(conf), str(out)]), redirect_stderr(io.StringIO()) as err:
                self.assertEqual(folio.main(), 1)
            self.assertIn("index.gmi:2: heading #absent", err.getvalue())
            self.assertEqual(old, out.read_bytes())
            self.assertFalse(list(root.glob(".folio-*")))
            source.write_text("# Changed\n=> #changed Fixed\n")
            _, files = folio.prepare(conf)
            folio.write_epub(files, out)
            self.assertNotEqual(old, out.read_bytes())

    def test_escape_duplicate_and_utf8(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "capsule").mkdir()
            outside = root / "outside.gmi"
            outside.write_text("# external")
            (root / "capsule" / "link.gmi").symlink_to(outside)
            (root / "capsule" / "valid.gmi").write_text("# A\n")
            (root / "capsule" / "invalid.gmi").write_bytes(b"# OK\n\xff\n")
            manifest = root / "book.json"
            meta = {"title":"A", "language":"en", "origin":"gemini://example.org",
                    "root":"capsule", "modified":"2026-01-01T00:00:00Z"}
            cases = [(["valid.gmi", "valid.gmi"], "duplicate chapter"),
                     (["link.gmi"], "outside the capsule root"),
                     (["../outside.gmi"], "relative .gmi path"),
                     (["invalid.gmi"], "invalid.gmi:2: invalid UTF-8")]
            for paths, expected in cases:
                manifest.write_text(json.dumps(dict(meta, chapters=paths)))
                with self.subTest(paths=paths), self.assertRaisesRegex(folio.FolioError, expected):
                    folio.prepare(manifest)

    def test_literal_content(self):
        text = "#Host & <shore>\r\n\r\n\r\n* One\r\n* Two\r\n> Taken\r\n> Home\r\n``` table\r\n# 1\r\n\t<&  "
        chap = folio.parse_chapter("index.gmi", "a.xhtml", text)
        doc = ET.fromstring(folio.chapter_doc(chap, "en", ("example.org", 1965), {}))
        self.assertEqual(doc.find(".//x:h1", NS).text, "Host & <shore>")
        self.assertEqual(doc.find(".//x:pre", NS).text, "# 1\n\t<&  ")
        self.assertEqual(doc.find(".//x:figcaption", NS).text, "table")
        self.assertEqual(len(doc.findall(".//x:div[@class='gap']", NS)), 2)
        self.assertEqual(len(doc.findall(".//x:ul/x:li", NS)), 2)
        self.assertEqual(len(doc.findall(".//x:blockquote/x:p", NS)), 2)


if __name__ == "__main__":
    unittest.main()
