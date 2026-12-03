"""Replay the independent review's page-3 insertion on the bundled frozen edition."""
import argparse
from pathlib import Path
import pymupdf as fitz
from edition import compare_editions
from recall import freeze, new_folder


def build(out):
    demo = Path(__file__).resolve().parent / "demo"
    with new_folder(out) as folder:
        with fitz.open(demo / "field-ledger.pdf") as doc:
            page = doc.new_page(pno=2, width=396, height=612)
            page.draw_rect(page.rect, color=None, fill=(.97,.96,.92))
            page.insert_text((28,40), "FIELD LEDGER   /   EDITION TWO", color=(.02,.35,.30), fontsize=10)
            page.insert_text((27,115), "Survey insert", fontname="tibo", fontsize=38, color=(.08,.26,.25))
            page.insert_text((28,154), "A second reading was taken at the gate.", fontname="tiro", fontsize=16)
            page.draw_line((28,184), (368,184), color=(.08,.26,.25))
            page.insert_text((28,211), "Inserted at PDF position 3. Original pages follow.", fontsize=11)
            doc.save(folder / "revised.pdf", garbage=4, deflate=True, no_new_id=True)
        freeze(folder/"revised.pdf", folder/"run", capacity=8, job="MILL CREEK 03 B")
        report = compare_editions(demo/"run", folder/"run", folder/"change", dpi=300)
        assert report["print_sheets"] == report["withdraw_sheets"] == 4
        with fitz.open(folder/"change/ticket.pdf") as doc:
            doc[0].get_pixmap().save(folder/"ticket-preview.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh output folder")
    build(parser.parse_args().output)
