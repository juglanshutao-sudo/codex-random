from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
import pymupdf as fitz

from edition import compare_editions
from recall import freeze, recall


def marked_pages(path, marks, size=(216, 288)):
    with fitz.open() as doc:
        for mark in marks:
            page = doc.new_page(width=size[0], height=size[1])
            if mark:
                page.insert_text((19, 45), mark, fontsize=19)
        doc.save(path)


def printed_sample(pdf, dest):
    subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dPrinted=true",
                    "-sDEVICE=png16m", "-r72", "-dFirstPage=1", "-dLastPage=1",
                    "-sOutputFile=" + str(dest), str(pdf)], check=True)
    with Image.open(dest) as im:
        return im.copy()


def flag_probe(directory):
    source = directory / "source.pdf"
    # Top row covers screen-only, print, hidden+print, invisible+print on a
    # recognized subtype, and print+NoView. A printable widget is checked below.
    flags = [0, 4, 6, 5, 36, 32]
    colors = [(1, 0, 0), (0, 0, 1), (1, 0, 0), (0, 0, 1), (0, 0, 1), (1, 0, 0)]
    with fitz.open() as doc:
        page = doc.new_page(width=300, height=400)
        for i, (flag, fill) in enumerate(zip(flags, colors)):
            a = page.add_rect_annot(fitz.Rect(16 + i*44, 60, 50 + i*44, 100))
            a.set_colors(fill=fill)
            a.set_flags(flag)
            a.update()
        for i, flag in enumerate((4, 0)):
            w = fitz.Widget()
            w.field_name = "Text" + str(i)
            w.field_type = fitz.PDF_WIDGET_TYPE_TEXT
            w.rect = fitz.Rect(20+i*90, 170, 80+i*90, 205)
            w.fill_color = (0, 1, 0)
            a = page.add_widget(w)
            doc.xref_set_key(a.xref, "F", str(flag))
        doc.save(source)
    run = directory / "run"
    freeze(source, run, 4)
    recall(run, "1", directory / "repair")
    points = [(32+i*44, 80) for i in range(len(flags))] + [(42, 184), (132, 184)]
    observed = {}
    for name, path, offset in (("source", source, 0), ("press", run/"press.pdf", 300),
                               ("repair", directory/"repair/repair.pdf", 300)):
        page = printed_sample(path, directory / (name + ".png"))
        observed[name] = [list(page.getpixel((x+offset, y))) for x,y in points]
    return dict(flags=flags, widget_flags=[4, 0], points=points, observed=observed)


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.labels = [f"Original page {i}" for i in range(1, 14)]

    def run_for(self, labels, name, capacity=8, size=(216, 288)):
        path = self.d / (name + ".pdf")
        marked_pages(path, labels, size)
        run = self.d / name
        freeze(path, run, capacity, job=name)
        return run

    def compare(self, old, new, output="delta"):
        return compare_editions(old, new, self.d/output, dpi=150)

    def test_print_flags_and_widgets_against_independent_print_renderer(self):
        observed = flag_probe(self.d)["observed"]
        white, blue, green = [255]*3, [0,0,255], [0,255,0]
        expected = [white, blue, white, blue, blue, white, green, white]
        self.assertEqual([expected]*3, [observed[n] for n in ("source","press","repair")])

    def test_metadata_only_different_source_same_paper(self):
        old = self.run_for(self.labels, "old")
        with fitz.open(self.d / "old.pdf") as doc:
            doc.set_metadata({"title":"New internal catalog entry"})
            doc.save(self.d / "metadata.pdf")
        new = self.d / "new"
        freeze(self.d/"metadata.pdf", new, 8)
        r = self.compare(old, new)
        self.assertNotEqual(r["old"]["source_sha256"], r["new"]["source_sha256"])
        self.assertEqual((0, 0, 4), (r["print_sheets"], r["withdraw_sheets"], r["kept_sheets"]))
        self.assertFalse((self.d / "delta/repair.pdf").exists())

    def test_one_edited_page_and_full_original_faces(self):
        old = self.run_for(self.labels, "old")
        labels = self.labels[:]
        labels[5] = "Corrected observation"
        new = self.run_for(labels, "corrected")
        r = self.compare(old, new)
        chosen = [x for x in r["actions"] if x["action"] != "keep"]
        self.assertEqual([(1,2,["front"])], [(x["signature"],x["depth"],x["changed_faces"]) for x in chosen])
        with fitz.open(new / "press.pdf") as expected, fitz.open(self.d/"delta/repair.pdf") as actual:
            self.assertEqual(2,len(actual))
            for n, p in enumerate(actual):
                self.assertEqual(p.get_pixmap().digest, expected[n+2].get_pixmap().digest)
            self.assertIn("Corrected observation", actual[0].get_text())

    def test_insert_at_three_requires_four_sheets(self):
        old = self.run_for(self.labels, "old")
        new = self.run_for(self.labels[:2] + ["Added slip"] + self.labels[2:], "new")
        r = self.compare(old,new)
        self.assertEqual(["replace"]*4,[x["action"] for x in r["actions"]])
        self.assertEqual((4,4,0), (r["print_sheets"],r["withdraw_sheets"],r["kept_sheets"]))
        self.assertEqual((new / "press.pdf").read_bytes(), (self.d/"delta/repair.pdf").read_bytes())

    def test_last_signature_added_and_removed(self):
        old = self.run_for(self.labels[:8], "eight")
        new = self.run_for(self.labels[:9], "nine")
        add = self.compare(old,new)
        self.assertEqual(["keep","keep","add"],[r["action"] for r in add["actions"]])
        remove = self.compare(new,old,"remove")
        self.assertEqual(["keep","keep","withdraw"],[r["action"] for r in remove["actions"]])
        self.assertFalse((self.d/"remove/repair.pdf").exists())
        with fitz.open(self.d/"remove/ticket.pdf") as doc:
            self.assertIn("Withdraw only",doc[0].get_text())

    def test_new_dimensions_or_capacity_requires_full_rebuild(self):
        old = self.run_for(self.labels, "old")
        for name, cap, size in [("new-stock", 8, (240,320)), ("new-fold", 16, (216,288))]:
            new = self.run_for(self.labels, name, cap, size)
            r = self.compare(old,new,name+"-report")
            self.assertEqual(("full rebuild",4,4,0),
                             (r["mode"],r["print_sheets"],r["withdraw_sheets"],r["kept_sheets"]))
            with fitz.open(self.d/(name+"-report")/"ticket.pdf") as doc:
                self.assertIn("REBUILD THE WHOLE BOOK",doc[0].get_text())

    def test_corrupt_new_edition_publishes_nothing(self):
        old = self.run_for(self.labels, "old")
        new = self.run_for(self.labels, "new")
        with (new/"press.pdf").open("ab") as stream:
            stream.write(b"broken")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.compare(old,new)
        self.assertFalse((self.d/"delta").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
