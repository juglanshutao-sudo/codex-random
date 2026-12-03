"""Rebuild the A4 original, then make folded witnesses solely from its PDF pages."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.dont_write_bytecode = True
import fitz
from PIL import Image
from plates import A, B, H, W, plate
from practice import guide_svg, add_clock_clips

ROOT = Path(__file__).resolve().parent
PT = 72 / 25.4


def image_of(page, scale=4):
    pix = page.get_pixmap(matrix=fitz.Matrix(scale/PT, scale/PT), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def build(dest):
    art = dest / "art"
    ev = dest / "evidence"
    art.mkdir(parents=True, exist_ok=True)
    ev.mkdir(parents=True, exist_ok=True)
    if not shutil.which("inkscape"):
        raise SystemExit("Install Inkscape to render the print master.")
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        env = dict(os.environ, XDG_CONFIG_HOME=str(tmp), XDG_CACHE_HOME=str(tmp))
        original = fitz.open()
        for n in range(3):
            src = tmp / f"leaf-{n+1}.svg"
            src.write_text(plate(n), encoding="utf-8")
            pdf = src.with_suffix(".pdf")
            subprocess.run(["inkscape", str(src), f"--export-filename={pdf}"], check=True, env=env)
            with fitz.open(pdf) as doc:
                original.insert_pdf(doc)
        original.set_metadata({"title":"折起站台 / The Folded Platform","subject":"Three single-sided A4 landscape fold-in prints"})
        original.save(art/"platform-a4.pdf", garbage=4, deflate=True)
        original.close()
        guidesrc = tmp / "practice.svg"
        guidesrc.write_text(guide_svg(), encoding="utf-8")
        guidepdf = tmp / "practice.pdf"
        subprocess.run(["inkscape",str(guidesrc),f"--export-filename={guidepdf}"],check=True,env=env)
        with fitz.open(guidepdf) as guide, fitz.open(art/"platform-a4.pdf") as actual:
            add_clock_clips(guide[0],actual)
            guide.set_metadata({"title":"折起站台 / 试折单","subject":"A4 registration rehearsal with actual-size clock samples"})
            guide.save(art/"practice-a4.pdf",garbage=4,deflate=True)
        with fitz.open(art/"practice-a4.pdf") as done:
            guide_image=image_of(done[0])
            guide_image.save(ev/"practice-open.png")
            folded_guide=Image.new("RGB",(720,840))
            folded_guide.paste(guide_image.crop((0,0,360,840)),(0,0))
            folded_guide.paste(guide_image.crop((828,0,1188,840)),(360,0))
            folded_guide.save(ev/"practice-folded.png")

    # Both states must come from the exported master. There is no second drawing.
    with fitz.open(art/"platform-a4.pdf") as full:
        closed = fitz.open()
        tiles=[]
        for i,page in enumerate(full):
            rect = page.rect
            mmx, mmy = rect.width/W, rect.height/H
            folded_page = closed.new_page(width=(W-(B-A))*mmx,height=rect.height)
            for start,end,x in ((0,A,0),(B,W,A)):
                source = fitz.Rect(start*mmx,0,end*mmx,H*mmy)
                target = fitz.Rect(x*mmx,0,(x+end-start)*mmx,H*mmy)
                folded_page.show_pdf_page(target,full,i,clip=source)
            full_pic=image_of(page)
            closed_pic=image_of(folded_page)
            full_pic.save(ev/f"open-{i+1}.png")
            closed_pic.save(ev/f"folded-{i+1}.png")
            tiles.append((full_pic, closed_pic))
        closed.set_metadata({"title":"折起站台 / 理想折态见证","subject":"Direct vector clips from platform-a4.pdf"})
        closed.save(art/"folded-witness.pdf",garbage=4,deflate=True)
        closed.close()
    board=Image.new("RGB",(1000,3*420+4*16),"#dee0d6")
    for i,(left,right) in enumerate(tiles):
        y=16+i*436
        for x,pic in ((16,left),(630,right)):
            pic=pic.resize((round(pic.width*420/pic.height),420),Image.Resampling.LANCZOS)
            board.paste(pic,(x,y))
    board.save(ev/"sequence.jpg",quality=90,subsampling=0)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT)
    build(parser.parse_args().out)
