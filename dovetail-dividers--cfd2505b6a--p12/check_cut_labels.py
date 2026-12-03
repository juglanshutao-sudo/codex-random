"""Recover identity and orientation from the paper that remains after cutting."""
import json
from pathlib import Path
import tempfile

import fitz

from geometry import Stock, assess, layout
from sheets import export_pages


def check(spec, n, folder):
    stock = Stock.load(spec)
    row = assess(stock, n)
    assert not row["issues"]
    job = layout(stock, row)
    folder.mkdir()
    export_pages(job, folder)
    results = []
    with fitz.open(folder / "pair.pdf") as doc:
        for i, (face, end) in enumerate([(stock.pin_thickness, stock.tail_thickness),
                                          (stock.tail_thickness, stock.pin_thickness)]):
            y = 106 - (2 * face + end) / 2
            # This rectangle is wholly inside the retained handle, excluding all page margins.
            crop = fitz.Rect(148.5-34, y-10, 148.5+34, y-2) * (72 / 25.4)
            text = "".join(doc[i].get_text(clip=crop).split())
            for label in (job["id"], ("尾板", "针板")[i], ("A在左", "A在右")[i], "外面", "端面", "内面"):
                assert label in text, (label, text)
            results.append(text)
            if folder.name == "asymmetric":
                doc[i].get_pixmap(matrix=fitz.Matrix(3, 3), clip=crop).save(f"evidence/v2-cut-{i+1}.png")
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        example = json.loads(Path("examples/drawer.json").read_text())
        medium = dict(example, width=137.5, tail_thickness=11.5, pin_thickness=19, edge_a=6.5, edge_b=10, chisel=4)
        narrow = dict(example, width=10, tail_thickness=2, pin_thickness=2, edge_a=0.6, edge_b=0.8, chisel=0.5)
        cases = [("asymmetric", medium, 5), ("narrow", narrow, 1)]
        print(json.dumps({name: check(spec, n, Path(tmp)/name) for name, spec, n in cases}, ensure_ascii=False, indent=2))
