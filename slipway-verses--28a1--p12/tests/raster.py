"""Compare the visible ink of all 24 rendered lines against independent source-font masks."""
import argparse, json, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import fitz

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("pdf",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc")
args=parser.parse_args()
args.output.mkdir(exist_ok=True,parents=True)
data=json.loads((root/"corpus.json").read_text())
font=ImageFont.truetype(args.font,36,index=2)
dots_per_mm=144/25.4
pdf=fitz.open(args.pdf)
failed=[]
def mask(im):
    return im.convert("L").point(lambda x: 255 if x<195 else 0)
def ink(im):
    return im.histogram()[255]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["pdftoppm","-r","144","-png",str(args.pdf),tmp+"/leaf"],check=True)
    for leaf,page in enumerate(pdf):
        poppler=Image.open(Path(tmp)/f"leaf-{leaf+1}.png").convert("L")
        preview=poppler.copy()
        preview.thumbnail((820,1000)); preview.save(args.output/f"leaf-{leaf+1}.png")
        pix=page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
        mupdf=Image.frombytes("L",(pix.width,pix.height),pix.samples)
        for row,text in enumerate(data["leaves"][leaf]["lines"]):
            baseline=round((49.5*row+31)*dots_per_mm)
            left=round(29*dots_per_mm)
            box=(left-2,baseline-43,left+len(text)*36+2,baseline+12)
            expected=Image.new("L",(box[2]-box[0],55),255)
            ImageDraw.Draw(expected).text((2,43),text,anchor="ls",font=font,fill=40)
            target=mask(expected)
            for name,image in [("poppler",poppler),("mupdf",mupdf)]:
                painted=mask(image.crop(box))
                # A two-pixel tolerance covers rasterizer hinting of the same 18pt outlines.
                observed=ink(ImageChops.darker(painted,target.filter(ImageFilter.MaxFilter(5))))/max(1,ink(painted))
                recovered=ink(ImageChops.darker(target,painted.filter(ImageFilter.MaxFilter(5))))/ink(target)
                print(f"leaf {leaf+1} row {row+1} {name:7} painted={ink(painted):5} precision={observed:.4f} recall={recovered:.4f} {text}")
                if min(observed,recovered)<.94:
                    failed.append((leaf+1,row+1,name))
print("Mismatched line renders:",len(failed),"of 48")
raise SystemExit(bool(failed))
