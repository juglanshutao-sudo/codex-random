import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

CLI = Path(__file__).with_name("ledger.py")


def form(path, value, font="Helvetica"):
    page = canvas.Canvas(str(path), invariant=1)
    page.drawString(50, 730, "Certificate")
    page.acroForm.textfield(name="person", value=value, x=50, y=660, fontName=font)
    page.acroForm.checkbox(name="approved", checked=value == "Ada", x=50, y=610)
    page.showPage()
    page.save()


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.a, self.b = self.root / "one.pdf", self.root / "two.pdf"
        form(self.a, "Ada")
        form(self.b, "Grace")

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(CLI), *map(str, args)], capture_output=True, text=True
        )

    def test_naive_merge_is_a_real_collision(self):
        target = self.root / "naive.pdf"
        writer = PdfWriter()
        for source in (self.a, self.b):
            writer.append(source)
        with target.open("wb") as stream:
            writer.write(stream)
        self.assertEqual(len(PdfReader(target).get_fields()), 2)

    def test_merge_keeps_both_values_and_page_widgets(self):
        target = self.root / "merged.pdf"
        response = self.cli("merge", "-o", target, self.a, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        report = json.loads(response.stdout)
        self.assertEqual(set(report["collisions"]), {"person", "approved"})
        self.assertEqual(report["fields_verified"], 4)
        reader = PdfReader(target)
        self.assertEqual(len(reader.pages), 2)
        values = reader.get_fields()
        self.assertEqual(values["doc1.person"]["/V"], "Ada")
        self.assertEqual(values["doc2.person"]["/V"], "Grace")
        self.assertEqual(values["doc1.approved"]["/V"], "/Yes")
        self.assertEqual(values["doc2.approved"]["/V"], "/Off")
        self.assertEqual([[w.get_object().get("/T") for w in p["/Annots"]] for p in reader.pages],
                         [["person", "approved"], ["person", "approved"]])

    def test_repeated_widget_is_one_field(self):
        from pypdf.generic import ArrayObject, DictionaryObject, NameObject

        cloned = PdfWriter(clone_from=self.a)
        first = cloned.pages[0]
        widget1_ref = first["/Annots"][0]
        widget1 = widget1_ref.get_object()
        field = DictionaryObject()
        for key in ("/T", "/FT", "/V", "/DV", "/Ff"):
            name = NameObject(key)
            if name in widget1:
                field[name] = widget1.pop(name)
        field_ref = cloned._add_object(field)
        cloned.root_object["/AcroForm"]["/Fields"][0] = field_ref
        widget1[NameObject("/Parent")] = field_ref

        second = cloned.add_blank_page(width=612, height=792)
        widget2 = DictionaryObject(widget1)
        widget2[NameObject("/P")] = second.indirect_reference
        widget2ref = cloned._add_object(widget2)
        field[NameObject("/Kids")] = ArrayObject([widget1_ref, widget2ref])
        second[NameObject("/Annots")] = ArrayObject([widget2ref])
        shared = self.root / "shared.pdf"
        with shared.open("wb") as stream:
            cloned.write(stream)
        response = self.cli("audit", shared, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        report = json.loads(response.stdout)
        person = next(x for x in report["sources"][0]["fields"] if x["name"] == "person")
        self.assertEqual([w["page"] for w in person["widgets"]], [1, 2])
        output = self.root / "grouped.pdf"
        response = self.cli("merge", "-o", output, shared, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        fields = PdfReader(output).get_fields()
        self.assertEqual(len(fields["doc1.person"]["/Kids"]), 2)
        self.assertEqual(fields["doc2.person"]["/V"], "Grace")

    def test_merge_preserves_fonts_from_both_sources(self):
        form(self.b, "Grace", font="Courier")
        target = self.root / "fonts.pdf"
        response = self.cli("merge", "-o", target, self.a, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        reader = PdfReader(target)
        fonts = reader.root_object["/AcroForm"]["/DR"]["/Font"]
        self.assertEqual(fonts["/Helv"]["/BaseFont"], "/Helvetica")
        self.assertEqual(fonts["/Cour"]["/BaseFont"], "/Courier")

    def test_alias_conflict_rejects_without_output(self):
        from pypdf.generic import NameObject, TextStringObject

        form(self.b, "Grace", font="Courier")
        writer = PdfWriter(clone_from=self.b)
        form_dict = writer.root_object["/AcroForm"]
        fonts = form_dict["/DR"]["/Font"]
        fonts[NameObject("/Helv")] = fonts.pop(NameObject("/Cour"))
        for obj in [form_dict, *[ref.get_object() for ref in form_dict["/Fields"]]]:
            if "/DA" in obj:
                obj[NameObject("/DA")] = TextStringObject(obj["/DA"].replace("/Cour", "/Helv"))
        writer.write(self.b)
        target = self.root / "conflict.pdf"
        response = self.cli("merge", "-o", target, self.a, self.b)
        self.assertEqual(response.returncode, 2, response.stderr)
        self.assertIn("font alias conflict /Helv", response.stderr)
        self.assertFalse(target.exists())

    def test_missing_font_is_reported_in_audit_and_merge(self):
        from pypdf.generic import NameObject

        writer = PdfWriter(clone_from=self.b)
        writer.root_object["/AcroForm"]["/DR"]["/Font"].pop(NameObject("/Helv"))
        writer.write(self.b)
        target = self.root / "missing-font.pdf"
        for args in (("audit",), ("merge", "-o", target)):
            with self.subTest(command=args[0]):
                response = self.cli(*args, self.a, self.b)
                self.assertEqual(response.returncode, 2, response.stderr)
                self.assertIn("default appearance references missing font /Helv", response.stderr)
                self.assertFalse(target.exists())

    def test_need_appearances_preserves_effective_boolean(self):
        from pypdf.generic import BooleanObject, NameObject

        writer = PdfWriter(clone_from=self.b)
        writer.root_object["/AcroForm"][NameObject("/NeedAppearances")] = BooleanObject(False)
        writer.write(self.b)
        target = self.root / "keep-false.pdf"
        response = self.cli("merge", "-o", target, self.a, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        result = PdfReader(target)
        self.assertFalse(result.root_object["/AcroForm"]["/NeedAppearances"].value)

    def test_widget_appearance_fingerprint_is_verified(self):
        target = self.root / "appearance.pdf"
        response = self.cli("merge", "-o", target, self.a, self.b)
        self.assertEqual(response.returncode, 0, response.stderr)
        report = json.loads(response.stdout)
        fields = {item["name"]: item for item in report["output_fields"]}
        alice_button = fields["doc1.approved"]["widgets"][0]
        other_button = fields["doc2.approved"]["widgets"][0]
        self.assertEqual(len(alice_button["appearance_sha256"]), 64)
        self.assertEqual(len(other_button["appearance_sha256"]), 64)
        self.assertNotEqual(
            fields["doc1.person"]["widgets"][0]["appearance_sha256"],
            fields["doc2.person"]["widgets"][0]["appearance_sha256"],
        )

    def test_existing_output_is_left_untouched(self):
        response = self.cli("merge", "-o", self.a, self.a, self.b)
        self.assertEqual(response.returncode, 2, response.stderr)
        self.assertEqual(PdfReader(self.a).get_fields()["person"]["/V"], "Ada")


if __name__ == "__main__":
    unittest.main()
