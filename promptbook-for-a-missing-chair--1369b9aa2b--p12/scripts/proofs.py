"""Rasterize representative physical role pages and a landscape folded spread."""
from pathlib import Path
import argparse
import pymupdf as fitz
from PIL import Image,ImageOps
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=root/'evidence/v3')
out=parser.parse_args().out
out.mkdir(exist_ok=True,parents=True)
def page(file,n):
    with fitz.open(root/'books'/file) as doc:
        pix=doc[n].get_pixmap(matrix=fitz.Matrix(1,1))
        return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
views=[page(file,n) for file,n in [('editor.pdf',3),('mechanic.pdf',5),('listener.pdf',5)]]
canvas=Image.new('RGB',(sum(i.width+12 for i in views)+12,max(i.height for i in views)+24),'#9a9a93')
x=12
for view in views:
    canvas.paste(view,(x,12))
    x+=view.width+12
canvas.save(out/'paper-proof.png',optimize=True)
page('listener-fold.pdf',0).save(out/'fold-proof.png',optimize=True)
