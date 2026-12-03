"""Render four alternative arrangements from the same three recipe rows."""
from pathlib import Path
import sys
import tempfile

import fitz
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from coil import read_rows
from sheet import Page, draw_coil, pdf, pages_for, GREEN, DARK, fmt

rows=read_rows(ROOT/"examples/bench.csv")
pages=[]
for mode in ("One-coil card","Radial board","Parallel lanes"):
    p=Page(210,297)
    p.text(15,18,"QUILLING  /  BENCH TRIAL",4,"bold",GREEN)
    p.text(15,38,mode,11,"serif")
    if mode=="One-coil card":
        r=rows[2]
        p.text(15,70,r.name,7,"bold")
        p.text(15,91,f"{fmt(r.coil.length)} mm",12,"serif")
        draw_coil(p,r,105,147)
        p.line(30,204,180,204)
        p.text(30,214,"150 mm",4)
        p.text(15,254,"2 strips     /     11.878 turns",5)
    elif mode=="Radial board":
        for r,(x,y) in zip(rows,[(62,103),(146,148),(60,191)]):
            draw_coil(p,r,x,y)
            p.text(x-16,y+18,r.name,4,"bold")
            p.text(x-16,y+26,f"{fmt(r.coil.length)} mm",4)
        p.line(30,255,180,255)
        p.text(30,263,"150 mm",4)
    else:
        for i,r in enumerate(rows):
            x=15+i*61
            p.line(x,61,x,230,GREEN)
            p.text(x+4,76,r.name,4,"bold")
            p.text(x+4,94,f"{fmt(r.coil.length)} mm",7,"serif")
            draw_coil(p,r,x+27,149)
            p.text(x+4,208,f"{r.qty} strips",4)
        p.line(30,255,180,255)
        p.text(30,263,"150 mm",4)
    pages.append(p)
pages.append(pages_for(rows,"A4",(210,297))[0])
out=Image.new("RGB",(1232,490),"#d9dfdb")
draw=ImageDraw.Draw(out)
font=ImageFont.truetype("DejaVuSans.ttf",16)
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)/"trials.pdf"
    pdf(pages,path)
    doc=fitz.open(path)
    for i,p in enumerate(doc):
        pix=p.get_pixmap(matrix=fitz.Matrix(.49,.49),alpha=False)
        out.paste(Image.frombytes("RGB",(pix.width,pix.height),pix.samples),(9+i*305,15))
        draw.text((10+i*305,446),["A   Individual card","B   Radial board","C   Parallel lanes","D   Cutting register"][i],font=font,fill="#19372d")
out.save(ROOT/"evidence/layout-trials.png")
