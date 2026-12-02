"""Fold a three-sheet dummy in software, inspecting the PDF after placement."""
from pathlib import Path
import json
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "evidence"
W, H = 595.2756 / 2 * 2**0.5, 595.2756


def run():
    src = pdf.open()
    for folio in range(1, 13):
        page = src.new_page(width=W, height=H)
        page.insert_text((42, 64), f"P{folio:02d}")
    doc = pdf.open()
    for layer in range(3):
        for left, right in [(12 - 2*layer, 1 + 2*layer), (2 + 2*layer, 11 - 2*layer)]:
            page = doc.new_page(width=W*2, height=H)
            for i, number in enumerate((left, right)):
                page.show_pdf_page(pdf.Rect(i*W, 0, (i+1)*W, H), src, number-1,
                                   rotate=180 if number > 6 else 0)
    D.mkdir(exist_ok=True)
    path = D / "V0-dummy.pdf"
    doc.save(path)
    with pdf.open(path) as actual:
        faces = []
        for p in actual:
            labels = []
            for block in p.get_text("dict")["blocks"]:
                for ln in block["lines"]:
                    s = ln["spans"][0]
                    labels.append((s["bbox"][0], int(s["text"][1:]), round(ln["dir"][0])))
            faces.append([(n, direction) for _, n, direction in sorted(labels)])
    # Simulate walking toward the stitch and returning on the backs of the leaves.
    inward = [pair[i % 2 == 0] for i, pair in enumerate(faces)]
    outward = [pair[i % 2 == 1] for i, pair in reversed(list(enumerate(faces)))]
    assert inward == [(i, 1) for i in range(1, 7)]
    assert outward == [(i, -1) for i in range(7, 13)]
    record = {"measured_pdf_sides": faces, "folded_walk": inward + outward,
              "test": "read every label and text direction from actual imposed PDF",
              "limit": "software fold simulation; no physical sheets tested"}
    (D / "V0.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    run()
