"""Render reader proofs with MuPDF and Poppler. Needs Pillow and pdftoppm."""
import math
from pathlib import Path
import subprocess
import tempfile
import fitz
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "edition" / "five-windows.pdf"


def raster(page, scale):
    image = page.get_pixmap(matrix=fitz.Matrix(scale,scale), alpha=False)
    return Image.frombytes("RGB", (image.width,image.height), image.samples)


def main():
    doc = fitz.open(PDF)
    columns = 4 if len(doc) % 4 == 0 else 3
    thumb_w, thumb_h = 320, 455
    sheet = Image.new("RGB", (columns*330+10, math.ceil(len(doc)/columns)*465+10), "#5d605c")
    for i, page in enumerate(doc):
        sheet.paste(raster(page,thumb_w/page.rect.width),(10+i%columns*330,10+i//columns*465))
    sheet.save(ROOT/"evidence"/"print-contact.jpg", quality=89)

    width, height = 730, 438
    compare = Image.new("RGB", (width,height), "#f5f2e9")
    caption = ImageDraw.Draw(compare)
    with tempfile.TemporaryDirectory() as td:
        for n,page_id,box in [(0,2,(28,54,307,118)),(1,6,(35,138,300,240))]:
            base = Path(td)/"reader"
            subprocess.run(["pdftoppm","-f",str(page_id),"-l",str(page_id),"-singlefile","-png","-r","90",
                            str(PDF),str(base)],check=True,stdout=subprocess.DEVNULL)
            left = raster(doc[page_id-1],1.25)
            right = Image.open(base.with_suffix(".png")).convert("RGB")
            box = tuple(round(a*1.25) for a in box)
            y = 38 if n==0 else 189
            for i,(name,img) in enumerate([("MuPDF",left),("Poppler",right)]):
                x = 8+i*361
                caption.text((x,y-21),f"{name} / page {page_id}",fill="#324139")
                compare.paste(img.crop(box),(x,y))
        compare = compare.crop((0,0,width,325))
        compare.save(ROOT/"evidence"/"reader-renderers.png")
    print(f"Rendered {len(doc)} pages and paired A/U excerpts from MuPDF and Poppler.")


if __name__=="__main__":
    main()
