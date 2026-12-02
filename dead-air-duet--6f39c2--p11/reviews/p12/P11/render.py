"""Render each page from an immutable packet to a labelled contact sheet."""
from pathlib import Path
import sys
import fitz
from PIL import Image,ImageDraw
files = [Path(x) for x in sys.argv[1:]]
sheets=[]
for file in files:
    doc=fitz.open(file)
    for i,page in enumerate(doc):
        pix=page.get_pixmap(matrix=fitz.Matrix(.73,.73),alpha=False)
        image=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        cell=Image.new("RGB",(image.width,image.height+25),"white");cell.paste(image,(0,25))
        ImageDraw.Draw(cell).text((4,4),file.name+" "+str(i+1),fill="black")
        sheets.append(cell)
cols=min(3,len(sheets)); rows=(len(sheets)+cols-1)//cols
w=max(s.width for s in sheets);h=max(s.height for s in sheets)
all=Image.new("RGB",(w*cols,h*rows),"#d3d3d3")
for i,s in enumerate(sheets):all.paste(s,((i%cols)*w,(i//cols)*h))
all.save("/tmp/review-p12/P11/paper.png")
