"""Measure continuous red ink on the two sides of an actual PDF cut, without SVG input."""
import argparse
from functools import lru_cache
import itertools
import json
from pathlib import Path

import fitz
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parent
PPM=12
MM=72/25.4
FOLDER=ROOT/"evidence/seams"
# Read a 12 mm wide strip centred on each physical cut. Its vertical window
# surrounds the route but excludes the text and the legend.
SEAMS=((70,194.6),(140,178.4))


def raster(page):
    pix=page.get_pixmap(matrix=fitz.Matrix(PPM/MM,PPM/MM))
    return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)


def run(pdf_path,label,require_connected):
    with fitz.open(pdf_path) as pdf:
        pages=[raster(p) for p in pdf]
        opened=pages[0].crop((0,149*PPM,210*PPM,223*PPM))
        closed=pages[1].crop((0,223*PPM,210*PPM,297*PPM)).rotate(180)
    @lru_cache(None)
    def piece(seam_index,side,is_closed,dx,dy):
        x,anchor=SEAMS[seam_index]
        # The crop is fixed on the physical paper after moving the ink. Thus
        # horizontal print error samples ink from across the nominal cut.
        cx=(x-dx)*PPM
        cy=round((anchor-149-dy)*PPM)
        start=cx-6*PPM if side==0 else cx
        return (closed if is_closed else opened).crop((start,cy-7*PPM,start+6*PPM,cy+7*PPM))

    def local(seam_index,bits,dx,dy,crease):
        image=Image.new("RGB",(12*PPM,14*PPM))
        for side,b in enumerate(bits):
            is_closed=b=="0"
            part=piece(seam_index,side,is_closed,dx if is_closed else 0,
                       dy+2*crease[side] if is_closed else 0)
            image.paste(part,(side*6*PPM,0))
        return image

    def red_pixels(image):
        return [255 if (r-170)**2+(g-67)**2+(b-39)**2<40**2 else 0
                for r,g,b in image.get_flattened_data()]

    def check(image):
        mask=Image.new("L",image.size)
        vals=red_pixels(image)
        mask.putdata(vals)
        w,h=image.size
        a,b=6*PPM-1,6*PPM
        overlaps=[y for y in range(h) if vals[y*w+a] and vals[y*w+b]]
        longest=max((sum(1 for _ in group) for present,group in itertools.groupby(range(h),lambda y:y in overlaps) if present),default=0)
        # A common row alone can be an isolated fleck. Require a connected
        # red component to reach both actual approach lines 6 mm from the cut.
        seeds=[y for y in range(h) if vals[y*w]]
        for y in seeds:
            if mask.getpixel((0,y))==255:
                ImageDraw.floodfill(mask,(0,y),128)
        continuous=128 in list(mask.crop((w-1,0,w,h)).get_flattened_data())
        return {"ink_connected":continuous,"continuous_shared_edge_mm":round(longest/PPM,3)}

    samples=[]
    contact=Image.new("RGB",(4*12*PPM,2*14*PPM+42),"#e7e0c9")
    for j,(x,_) in enumerate(SEAMS):
        for bits in ("00","01","10","11"):
            choices=[(-.5,0,.5) if ch=="0" else (0,) for ch in bits]
            offsets=(-2,0,2) if "0" in bits else (0,)
            for dx,dy in itertools.product(offsets,repeat=2):
                for crease in itertools.product(*choices):
                    image=local(j,bits,dx,dy,crease)
                    samples.append(dict(seam=x,bits=bits,dx=dx,dy=dy,crease=crease,**check(image)))
        mixed="10" if j==0 else "01"  # the reviewer's 101 configuration
        for col,(dx,dy,fc) in enumerate(((0,0,0),(0,2,.5),(2,2,.5),(-2,-2,-.5))):
            image=local(j,mixed,dx,dy,(fc,fc))
            contact.paste(image,(col*12*PPM,j*(14*PPM+21)+21))
            ImageDraw.Draw(contact).text((col*12*PPM+2,j*(14*PPM+21)+3),f"{x} / {dx:+}x {dy+2*fc:+}y",fill="#243c34")
    FOLDER.mkdir(exist_ok=True)
    contact.save(FOLDER/(label+"-cuts.png"))
    failures=[s for s in samples if not s["ink_connected"]]
    summary={"trials":len(samples),"connected":len(samples)-len(failures),
             "min_shared_edge_mm":min(s["continuous_shared_edge_mm"] for s in samples)}
    (FOLDER/(label+".json")).write_text(json.dumps({"px_per_mm":PPM,"summary":summary,"samples":samples},separators=(",",":"))+"\n")
    print(label,summary)
    if require_connected and (failures or summary["min_shared_edge_mm"]<.5):
        raise SystemExit("Ink path fails to reach opposite approach or shared edge below 0.5 mm")
    return summary


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--pdf",type=Path,default=ROOT/"river-book.pdf")
    ap.add_argument("--label",default="v3")
    ap.add_argument("--observe",action="store_true",help="record a historical negative control without enforcing the V3 threshold")
    args=ap.parse_args()
    run(args.pdf,args.label,not args.observe)
