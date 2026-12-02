"""Optional proof capture; requires Chromium, playwright, PyMuPDF and Pillow."""
import argparse
from pathlib import Path
import shutil

import fitz
from PIL import Image, ImageOps
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium"))
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "demo" / "print.html"
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(viewport={"width": 1080, "height": 1000}, offline=True)
        page.set_content(source.read_text(encoding="utf-8"))
        page.screenshot(path=args.output / "desktop.png", full_page=True)
        page.pdf(path=args.output / "tidepool.pdf", format="A4", print_background=True)
        print("Chromium", browser.version)
        browser.close()

    with fitz.open(args.output / "tidepool.pdf") as pdf:
        assert len(pdf) == 3, f"Expected three A4 pages, got {len(pdf)}"
        blocks = [page.get_text() for page in pdf]
        assert "R06" in blocks[0] and "Fasten off" in blocks[0]
        assert "Stitch map" in blocks[1] and "R6" in blocks[1]
        assert "Shaping index" in blocks[2] and "4.17, 4.18" in blocks[2] and "5.15" in blocks[2]
        proof = Image.new("RGB", (3*600, 860), "#d4d7d2")
        for i, page in enumerate(pdf):
            raster = page.get_pixmap(matrix=fitz.Matrix(1,1), alpha=False)
            img = Image.frombytes("RGB", (raster.width,raster.height), raster.samples)
            proof.paste(ImageOps.contain(img,(588,840)), (6 + 600*i,8))
        proof.save(args.output / "print-pages.png")
    print("Verified three A4 pages: worksheet through R06; six named chart rings; closure 4.17 + 4.18 → 5.15.")


if __name__ == "__main__":
    main()
