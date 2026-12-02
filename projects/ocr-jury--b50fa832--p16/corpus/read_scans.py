"""Generate original controlled scans and collect three real, correlated Tesseract outputs."""
import argparse
import csv
import hashlib
import random
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
FONTS=("LiberationSerif-Regular.ttf","LiberationMono-Regular.ttf","LiberationSans-Regular.ttf")
SOURCES=("gray","binary","unsharp")
def scan(line, doc, row, fonts):
    rng=random.Random(65439+doc*31+row)
    font=ImageFont.truetype(str(fonts/FONTS[(doc+row)%3]), 30)
    page=Image.new("L",(int(font.getlength(line))+34,59),238)
    ImageDraw.Draw(page).text((14,6),line,fill=40,font=font)
    # Controlled low-resolution acquisition, row texture, light and dark speckle.
    ratio=(0.38,0.43,0.51,0.46)[(doc+row)%4]
    page=page.resize((round(page.width*ratio),round(page.height*ratio)),Image.Resampling.LANCZOS)
    size=page.size; pixels=bytearray(page.tobytes())
    for y in range(size[1]):
        row_bias=rng.uniform(-12,12)
        for x in range(size[0]):
            i=y*size[0]+x
            pixels[i]=max(0,min(255,round(pixels[i]+row_bias+rng.gauss(0,15))))
    return Image.frombytes("L",size,bytes(pixels))

def collect(fonts):
    samples=(HERE/"originals.txt").read_text().strip().split("\n\n")
    with (HERE/"transcripts.tsv").open("w",newline="") as f, tempfile.TemporaryDirectory() as temp:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(["document","split","line","truth",*SOURCES])
        for d,page in enumerate(samples):
            split="train" if d<7 else "calibration" if d<9 else "test"
            for r,line in enumerate(page.splitlines()):
                small=scan(line,d,r,fonts)
                big=small.resize((small.width*4,small.height*4),Image.Resampling.BICUBIC)
                variants=[big,big.point(lambda x:255 if x>=153 else 0),
                          ImageOps.autocontrast(big).filter(ImageFilter.UnsharpMask(2,160,3))]
                hypotheses=[]
                for v in variants:
                    image=Path(temp)/"line.png";v.save(image)
                    out=subprocess.run(["tesseract",str(image),"stdout","-l","eng","--psm","7"],
                                       capture_output=True,check=True,text=True)
                    hypotheses.append(out.stdout.strip())
                writer.writerow([f"D{d+1:02}",split,r+1,line,*hypotheses])
                if d in (0,10) and r==0:
                    small.save(HERE/f"example-D{d+1:02}-line1.png")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--fonts",type=Path,default=Path("/usr/share/fonts/truetype/liberation"))
    collect(p.parse_args().fonts)
