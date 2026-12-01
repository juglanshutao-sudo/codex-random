"""Print three pinhole views of a miniature estuary inside a triangular mirror tube."""
import argparse
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from chamber import NAMES, camera_rays, mirror_planes, trace
from scenery import scenery

ORDERS = [(244,222,181),(246,172,82),(223,102,64),(170,69,71),(93,61,81),(49,61,84),(42,84,93),(48,111,108),(98,141,113)]
PAPER = "#f2e8d0"
INK = "#20363e"

def number(v):
    return type(v) in (float,int) and math.isfinite(v)

def pair(v, bound=1.5):
    return isinstance(v,list) and len(v)==2 and all(number(x) and abs(x)<=bound for x in v)

def read_scene(path):
    doc=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(doc,dict) or set(doc)!={"seed","mirrors","props","acts"}:
        raise ValueError("expected seed, mirrors, props and acts")
    if type(doc["seed"]) is not int:
        raise ValueError("seed must be an integer")
    tri=doc["mirrors"]
    if not isinstance(tri,list) or len(tri)!=3 or not all(pair(v) for v in tri):
        raise ValueError("provide three mirror vertices inside [-1.5,1.5]")
    a,b,c=np.array(tri)
    u,v=b-a,c-a
    if u[0]*v[1]-u[1]*v[0]<0.6:
        raise ValueError("mirrors need positive counterclockwise double area of at least 0.6")
    props=doc["props"]
    if not isinstance(props,dict) or set(props)!={"heron","lantern","sedges"} or not all(pair(p,1) for p in props.values()):
        raise ValueError("props need an XY shift (±1) for heron, lantern and sedges")
    if not isinstance(doc["acts"],list) or not 1<=len(doc["acts"])<=6:
        raise ValueError("expected one to six acts")
    verts,normals=mirror_planes(tri)
    for act in doc["acts"]:
        if not isinstance(act,dict) or set(act)!={"title","origin","aim","span","roll"}:
            raise ValueError("each act requires title, origin, aim, span and roll")
        if not isinstance(act["title"],str) or not act["title"].strip() or len(act["title"])>32:
            raise ValueError("act title must contain 1–32 characters")
        if not pair(act["aim"],3) or not pair(act["origin"]):
            raise ValueError("invalid aim or origin")
        if min(np.sum((act["origin"]-verts)*normals,axis=1))<=1e-6:
            raise ValueError("camera origin must be strictly inside the mirrors")
        if not number(act["span"]) or not .25<=act["span"]<=9 or not number(act["roll"]) or abs(act["roll"])>360:
            raise ValueError("require .25 ≤ span ≤ 9 and |roll| ≤ 360")
    return doc

def slides_for(doc):
    fields=scenery(doc["seed"],doc["props"])
    return [(z,i,fields[i]) for z,i in [(0.68,3),(0.97,1),(1.27,2),(1.45,0)]]

def render(doc, act, slides, width, height):
    art=np.empty((height,width,3),dtype=np.uint8)
    obj=np.empty((height,width),dtype=np.uint8)
    order=np.empty_like(obj)
    for start in range(0,height,32):
        end=min(height,start+32)
        y,x=np.mgrid[start:end,0:width]
        rays=camera_rays(x.ravel(),y.ravel(),width,height,act)
        ink,ids,depth,_,_,_=trace(act["origin"],rays,doc["mirrors"],slides)
        # Ink density changes with reflection order. Identity and order maps stay exact.
        filter_factor=.97**depth
        ink=ink*filter_factor[:,None]+np.array([16,46,60])*(1-filter_factor[:,None])
        art[start:end]=np.rint(ink).reshape(end-start,width,3)
        obj[start:end]=ids.reshape(end-start,width)
        order[start:end]=depth.reshape(end-start,width)
    return art,obj,order

def witness(doc,act,slides,width,height,x,y):
    slope=camera_rays([x],[y],width,height,act)
    _,ids,depth,end,z,logs=trace(act["origin"],slope,doc["mirrors"],slides,journal=True)
    return {"pixel":[x,y],"origin_xyz":[*act["origin"],0],"slope_xy_per_z":slope[0].tolist(),
            "mirrors":logs[0],"reflection_order":int(depth[0]),"object":NAMES[ids[0]],
            "hit_xyz":[*end[0].tolist(),float(z[0])]}

def font(size):
    # Pillow embeds its scalable Aileron face; no operating-system font lookup.
    return ImageFont.load_default(size=size)

def order_color(k):
    if k<len(ORDERS):
        return ORDERS[k]
    return tuple(100+(k*m)%132 for m in (43,61,87))

def framed(art, act, ix, total, order):
    field=Image.fromarray(art); w,h=field.size
    margin=max(12,round(w*.037)); cap=max(64,round(w*.135)); foot=max(37,round(w*.067))
    sheet=Image.new("RGB",(w+2*margin,h+cap+foot),PAPER)
    draw=ImageDraw.Draw(sheet)
    label=font(max(10,round(w*.018))); title=font(max(22,round(w*.061)))
    draw.text((margin,cap*.16),"THE ESTUARY   /   MIRROR THEATRE",fill=INK,font=label)
    draw.text((margin,cap*.38),act["title"],fill=INK,font=title)
    draw.text((w+margin,cap*.23),f"PLATE {ix:02d} / {total:02d}",fill=INK,font=label,anchor="ra")
    sheet.paste(field,(margin,cap))
    draw.line((margin,cap+h+foot*.31,w+margin,cap+h+foot*.31),fill=INK,width=1)
    draw.text((margin,cap+h+foot*.40),"SALT MARSH   /   THREE REFLECTING WALLS",fill=INK,font=label)
    draw.text((w+margin,cap+h+foot*.40),f"ORDERS  0 - {order.max()}",fill=INK,font=label,anchor="ra")
    return sheet

def export(doc, folder, width):
    height=round(width*.73)
    slides=slides_for(doc)
    report={"width":width,"height":height,"map_key":dict(enumerate(NAMES)),
            "order_map":"unsigned 8-bit grayscale; sample equals completed reflection count","plates":[]}
    views=[]
    for ix,act in enumerate(doc["acts"],1):
        art,obj,order=render(doc,act,slides,width,height)
        sheet=framed(art,act,ix,len(doc["acts"]),order)
        prefix=f"plate-{ix:02d}"
        sheet.save(folder/f"{prefix}.png")
        views.append(sheet)
        Image.fromarray(obj).save(folder/f"{prefix}-object.png")
        Image.fromarray(order).save(folder/f"{prefix}-order.png")
        colors=np.array([order_color(k) for k in range(256)],dtype=np.uint8)
        Image.fromarray(colors[order]).save(folder/f"{prefix}-order-proof.png")
        rays=[]
        for k in np.unique(obj):
            for dep in np.unique(order[obj==k]):
                loc=np.flatnonzero((obj==k)&(order==dep))
                chosen=int(loc[len(loc)//2]); y,x=divmod(chosen,width)
                rays.append(witness(doc,act,slides,width,height,x,y))
        report["plates"].append({"file":prefix,"title":act["title"],
                 "order_counts":np.bincount(order.ravel()).tolist(),
                 "object_counts":{NAMES[k]:int(np.count_nonzero(obj==k)) for k in np.unique(obj)},
                 "witnesses":rays})
    thumbnail_w=min(440,views[0].width)
    thumb_h=round(views[0].height*thumbnail_w/views[0].width)
    overview=Image.new("RGB",(thumbnail_w*len(views),thumb_h))
    for index,v in enumerate(views):
        overview.paste(v.resize((thumbnail_w,thumb_h),Image.Resampling.LANCZOS),(index*thumbnail_w,0))
    overview.save(folder/"edition.png")
    (folder/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",type=Path)
    parser.add_argument("output",type=Path,help="new output directory")
    parser.add_argument("--width",type=int,default=720,help="field width in pixels (160–2400)")
    args=parser.parse_args()
    try:
        if not 160<=args.width<=2400:
            raise ValueError("width must be between 160 and 2400")
        doc=read_scene(args.scene)
        if args.output.exists():
            raise ValueError("choose a new output directory")
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=args.output.parent) as tmp:
            staging=Path(tmp)/"edition"
            staging.mkdir()
            export(doc,staging,args.width)
            staging.rename(args.output)
        print(f"{len(doc['acts'])} plates, {args.width} px, seed {doc['seed']}")
    except (ValueError,OSError,OverflowError) as exc:
        parser.exit(2,f"mirror-chamber: {exc}\n")

if __name__=="__main__":
    main()
