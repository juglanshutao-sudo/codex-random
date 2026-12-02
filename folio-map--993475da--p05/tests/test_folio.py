import contextlib
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject as A, DictionaryObject as D, NameObject as K, NumberObject as N
from folio import main
from labels import FolioError, LabelMap, Section, read_map
from pdfio import apply_map, read_pdf, sections_from_tree

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "examples/north-inlet.pdf"
MAP = ROOT / "examples/tide-map.json"
EXPECTED = ["Cover", "i", "ii", "1", "2", "3", "Plate", "Plate", "App-Z", "App-AA", "App-BB", "1"]

class LabelTests(unittest.TestCase):
    def test_all_styles(self):
        samples = {"roman-upper": (49, "Vol.", "XLIX"), "roman-lower": (9, "", "ix"),
                   "alpha-lower": (79, "", "aaaa"), "decimal": (10, "", "10"),
                   "alpha-upper": (53, "", "AAA"), "literal": (1, "", "")}
        for style, (start, prefix, expected) in samples.items():
            with self.subTest(style=style):
                self.assertEqual(Section(1, style, prefix, start).label(1), prefix + expected)

    def test_sequence_and_duplicate_matches(self):
        mapping = read_map(MAP)
        self.assertEqual([mapping.label(i) for i in range(1, 13)], EXPECTED)
        self.assertEqual(mapping.find("1"), [[4, 4], [12, 12]])
        self.assertEqual(mapping.find("Plate"), [[7, 8]])
        self.assertEqual(mapping.find("app-AA"), [])

    def test_invalid(self):
        for sections in [[Section(2, "decimal")], [Section(1, "D")], [Section(1, "decimal", start=False)],
                         [Section(1, "roman-lower"), Section(3, "literal")]]:
            with self.subTest(sections=sections), self.assertRaises(FolioError):
                LabelMap(2, sections)
        with self.assertRaises(FolioError):
            read_map(MAP).label(0)

    def test_roman_limit_interior_and_control(self):
        for number, limit in [(8, 4), (38, 7), (888, 12), (1888, 13)]:
            with self.subTest(first=number):
                valid = LabelMap(2, [Section(1, "roman-upper", "x" * (4096-limit), number)])
                self.assertEqual(len(valid.label(1)), 4096)
                with self.assertRaisesRegex(FolioError, "4096"):
                    LabelMap(2, [Section(1, "roman-lower", "x" * (4097-limit), number)])
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "oversize.json"
            dest = Path(d) / "bad.pdf"
            m.write_text(json.dumps({"format": "folio-map/1", "pages": 12, "ranges": [
                {"page": 1, "style": "roman-upper", "prefix": "x"*4093, "start": 8},
                {"page": 3, "style": "decimal"}]}))
            with contextlib.redirect_stderr(StringIO()):
                self.assertEqual(main(["apply", str(PDF), str(m), "-o", str(dest)]), 2)
            self.assertFalse(dest.exists())

    def test_revision_chain(self):
        with tempfile.TemporaryDirectory() as d, self.assertNoLogs("pypdf", level="WARNING"):
            folder = Path(d)
            writer = PdfWriter(PDF, incremental=True)
            writer.root_object[K("/PageLabels")] = D({K("/Nums"): A([
                N(0), D({K("/S"): K("/r")})])})
            src = folder / "pypdf-stream.pdf"
            writer.write(src)
            original = PdfReader(src, strict=True)
            original_outline = [e.title for e in original.outline]
            target_ref = original.pages[1]["/Annots"][0].get_object()["/Dest"][0].idnum
            size = int(original.trailer["/Size"])
            first_id = original.trailer["/ID"][0].original_bytes
            for i, mapping in enumerate([read_map(MAP), read_pdf(PDF), read_map(MAP)]):
                dest = folder / f"revision-{i}.pdf"
                apply_map(src, mapping, dest)
                self.assertTrue(dest.read_bytes().startswith(src.read_bytes()))
                reader = PdfReader(dest, strict=True)
                size += 1
                self.assertEqual(int(reader.trailer["/Size"]), size)
                self.assertEqual(reader.trailer["/ID"][0].original_bytes, first_id)
                self.assertNotEqual(reader.trailer["/ID"][1].original_bytes, first_id)
                self.assertEqual(reader.page_labels, [mapping.label(n) for n in range(1, 13)])
                self.assertEqual([e.title for e in reader.outline], original_outline)
                self.assertEqual(reader.pages[1]["/Annots"][0].get_object()["/Dest"][0].idnum, target_ref)
                src = dest

    def test_tree(self):
        first = D({K("/Nums"): A([N(0), D({K("/S"): K("/r")})]), K("/Limits"): A([N(0), N(0)])})
        second = D({K("/Nums"): A([N(2), D({K("/S"): K("/D")})]), K("/Limits"): A([N(2), N(2)])})
        tree = D({K("/Kids"): A([first, second])})
        self.assertEqual(sections_from_tree(tree), [Section(1, "roman-lower"), Section(3, "decimal")])
        second[K("/Limits")] = A([N(2), N(3)])
        with self.assertRaisesRegex(FolioError, "Limits"):
            sections_from_tree(tree)
        with self.assertRaisesRegex(FolioError, "reused"):
            sections_from_tree(D({K("/Kids"): A([first, first])}))

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.pdf"
            raw = PDF.read_bytes()
            apply_map(PDF, read_map(MAP), out)
            self.assertTrue(out.read_bytes().startswith(raw))
            self.assertEqual(PdfReader(out).page_labels, EXPECTED)
            self.assertEqual(read_pdf(out).record(), read_map(MAP).record())
            source, saved = PdfReader(PDF), PdfReader(out)
            self.assertEqual(len(saved.outline), len(source.outline))
            for a, b in zip(source.pages, saved.pages):
                self.assertEqual(a.get_contents().get_data(), b.get_contents().get_data())
                self.assertEqual(len(a.get("/Annots", [])), len(b.get("/Annots", [])))
            with self.assertRaisesRegex(FolioError, "already exists"):
                apply_map(PDF, read_map(MAP), out)

    def test_failures_preserve_destination(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out.pdf"
            with self.assertRaisesRegex(FolioError, "count differs"):
                apply_map(PDF, LabelMap(1, [Section(1, "decimal")]), out)
            self.assertFalse(out.exists())
            self.assertEqual(list(Path(d).iterdir()), [])
            wrong = Path(d) / "bad.json"
            wrong.write_text('{"pages":1,"pages":2}', encoding="utf-8")
            with contextlib.redirect_stderr(StringIO()):
                self.assertEqual(main(["apply", str(PDF), str(wrong), "-o", str(out)]), 2)
            self.assertFalse(out.exists())

    def test_encrypted_and_signed(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "source.pdf", Path(d) / "out.pdf"
            w = PdfWriter()
            w.add_blank_page(40, 40)
            w.encrypt("test-only")
            w.write(src)
            one = LabelMap(1, [Section(1, "decimal")])
            with self.assertRaisesRegex(FolioError, "encrypted"):
                apply_map(src, one, out)
            w = PdfWriter()
            w.add_blank_page(40, 40)
            fld = D({K("/FT"): K("/Sig"), K("/V"): D({K("/Type"): K("/Sig")})})
            w.root_object[K("/AcroForm")] = D({K("/Fields"): A([fld])})
            w.write(src)
            with self.assertRaisesRegex(FolioError, "signed"):
                apply_map(src, one, out)
            self.assertFalse(out.exists())

    def test_cli_export_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "map.json"
            self.assertEqual(main(["extract", str(PDF), "-o", str(dest)]), 0)
            out = StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["lookup", str(dest), "--page", "2"]), 0)
            self.assertEqual(json.loads(out.getvalue()), {"page": 2, "label": "2"})

if __name__ == "__main__":
    unittest.main()
