"""Rebuild sample PDFs from checked-in stage and call pages."""
from pathlib import Path
import sys

import pymupdf

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from print_packet import render_pdf


def main():
    evidence = PROJECT/"evidence"
    for name in ("exchange","reblocked","circle"):
        packet = evidence/name
        pages = sorted(packet.glob("plate-*.svg")) + sorted(packet.glob("calls-*.svg"))
        render_pdf(pages, evidence/f"{name}.pdf")
        with pymupdf.open(evidence/f"{name}.pdf") as pdf:
            assert len(pdf) == len(pages)
            assert all(841 < p.rect.width < 843 and 595 < p.rect.height < 596 for p in pdf)
            print(f"{name}.pdf · {len(pdf)} A4 landscape pages")
            if name == "exchange":
                pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.1,1.1)).save(evidence/"preview.png")
            if name == "reblocked":
                pdf[2].get_pixmap(matrix=pymupdf.Matrix(1.1,1.1)).save(evidence/"call-preview.png")


if __name__ == "__main__":
    main()
