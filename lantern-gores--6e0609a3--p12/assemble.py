"""Place the opaque, trimmed PDF sheets in order and test the assembled cutting line."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import fitz
from PIL import Image, ImageChops, ImageDraw

PIXELS_PER_MM = 4
PREVIEW_SCALE = 1.5


def dark_cut_ink(image):
    """Isolate the dark blue outline; the green frame and rust folds use other inks."""
    red,green,blue = image.split()
    darkness = ImageChops.darker(red.point(lambda p:255 if p<=108 else 0),
                                  green.point(lambda p:255 if p<=108 else 0))
    blue_tint = ImageChops.subtract(green,blue).point(lambda p:255 if p==0 else 0)
    return ImageChops.darker(darkness,blue_tint)


def sample_outline(directory):
    root = ET.parse(directory/"master.svg")
    cut, = [p for p in root.iter("{http://www.w3.org/2000/svg}polyline") if p.get("class")=="cut"]
    vertices = [tuple(map(float,p.split(","))) for p in cut.attrib["points"].split()]
    # Densify long segments so one gap cannot hide between consecutive vertices.
    for a,b in zip(vertices,vertices[1:]):
        steps = max(1,math.ceil(math.dist(a,b)/0.4))
        for j in range(steps):
            f=j/steps
            yield a[0]+f*(b[0]-a[0]), a[1]+f*(b[1]-a[1])


def assemble(directory, shifts=None, leave_edges=None, preview=None):
    shifts = shifts or {}
    leave_edges = leave_edges or {}
    layout = json.loads((directory/"layout.json").read_text())
    tiles = layout["tiles"]
    ids = {t["id"] for t in tiles}
    if (set(shifts)|set(leave_edges))-ids:
        raise ValueError("unknown tile ID")
    if any(len(s)!=2 or not all(math.isfinite(v) and abs(v)<=100 for v in s) for s in shifts.values()):
        raise ValueError("sheet shift must be finite and within +/-100 mm")
    w,h=layout["master_mm"]
    ink = Image.new("L", (math.ceil(w*PIXELS_PER_MM),math.ceil(h*PIXELS_PER_MM)),0)
    proof = Image.new("RGB",(math.ceil(w*PREVIEW_SCALE),math.ceil(h*PREVIEW_SCALE)),"white") if preview else None
    owners=[]
    with fitz.open(directory/"pattern.pdf") as pdf:
        if len(pdf)!=len(tiles)+1:
            raise ValueError("PDF has wrong number of pages")
        for page,tile in zip(list(pdf)[1:],tiles):
            ox,oy = tile["origin_master_mm"]
            fx,fy,_,_ = tile["page_frame_mm"]
            dx,dy = shifts.get(tile["id"],(0,0))
            omit=set(leave_edges.get(tile["id"],[]))
            edges=set(tile["trim_edges"])
            if not omit.issubset(edges):
                raise ValueError(f"{tile['id']}: only a marked trim edge can be left in place")
            edges-=omit
            px_mm=PIXELS_PER_MM
            lt=round(fx*px_mm) if "left" in edges else 0
            tp=round(fy*px_mm) if "top" in edges else 0
            m=px_mm*25.4/72
            pix=page.get_pixmap(matrix=fitz.Matrix(m,m),alpha=False)
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples).crop((lt,tp,pix.width,pix.height))
            x=round((ox-fx+dx)*px_mm)+lt
            y=round((oy-fy+dy)*px_mm)+tp
            ink.paste(dark_cut_ink(im),(x,y))  # White paper obscures previous sheets.
            owners.append((x,y,x+im.width,y+im.height,tile["id"]))
            if proof is not None:
                ratio=PREVIEW_SCALE/px_mm
                reduced=im.resize((round(im.width*ratio),round(im.height*ratio)),Image.Resampling.LANCZOS)
                proof.paste(reduced,(round(x*ratio),round(y*ratio)))
    retained=0
    absent=[]
    covering=Counter()
    for gx,gy in sample_outline(directory):
        px,py=round(gx*PIXELS_PER_MM),round(gy*PIXELS_PER_MM)
        if ink.crop((px-2,py-2,px+3,py+3)).getbbox():
            retained+=1
            continue
        absent.append((gx,gy))
        owner=next((name for x0,y0,x1,y1,name in reversed(owners) if x0<=px<x1 and y0<=py<y1),"uncovered")
        covering[owner]+=1
    if proof is not None:
        draw=ImageDraw.Draw(proof)
        for gx,gy in absent:
            x,y=gx*PREVIEW_SCALE,gy*PREVIEW_SCALE
            draw.ellipse((x-1.3,y-1.3,x+1.3,y+1.3),fill="#de3045")
        proof.save(preview,"PNG",optimize=True)
    return {"passed":not absent,"pdf_tiles":len(tiles),"pixels_per_mm":PIXELS_PER_MM,
            "master_samples":retained+len(absent),"retained":retained,"absent":len(absent),
            "first_gap_master_mm":list(map(lambda x:round(x,3),absent[0])) if absent else None,
            "gap_samples_by_covering_sheet":dict(covering)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,help="a generated pattern directory")
    parser.add_argument("--preview",type=Path,help="save the composite as a PNG, gaps in red")
    parser.add_argument("--shift",nargs=3,metavar=("TILE","DX_MM","DY_MM"),action="append",default=[])
    parser.add_argument("--leave-edge",nargs=2,metavar=("TILE","SIDE"),action="append",default=[])
    args=parser.parse_args()
    try:
        if args.preview and (args.preview.suffix.lower()!=".png" or args.preview.exists()):
            raise ValueError("choose a new .png path for the preview")
        shifts={tile:(float(dx),float(dy)) for tile,dx,dy in args.shift}
        omissions={}
        for tile,side in args.leave_edge:
            omissions.setdefault(tile,[]).append(side)
        report=assemble(args.directory,shifts,omissions,args.preview)
    except (OSError,ValueError) as exc:
        parser.exit(2,f"assemble: {exc}\n")
    print(json.dumps(report,indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
