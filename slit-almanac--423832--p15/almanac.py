"""Slit Almanac | make a still photograph from a sequence of instants."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

VERSION = "slit-almanac/1"
FIELDS = ("sweep", "wave", "iris")
COLORS = np.array([[22, 26, 56], [28, 78, 108], [40, 134, 141],
                   [166, 185, 129], [247, 213, 136], [234, 120, 74]], dtype=float)


def numbers(values, count, label):
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"{label} needs {count} numbers")
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
        raise ValueError(f"{label} needs finite numbers")
    return values


def validate(spec):
    if spec["schema"] != VERSION:
        raise ValueError("unsupported recipe schema")
    for name in ("size", "source_size"):
        w, h = numbers(spec[name], 2, name)
        if any(type(i) != int or i < 1 for i in [w, h]):
            raise ValueError(f"{name} needs positive integer dimensions")
    field = spec["field"]
    if field["kind"] not in FIELDS:
        raise ValueError("unknown time field")
    numbers([field["angle"], field["bend"], field["cycles"]], 3, "field")
    if abs(field["bend"]) > 1 or not 0 <= field["cycles"] <= 100:
        raise ValueError("bend must be within ±1 and cycles in [0,100]")
    center = numbers(field["center"], 2, "center")
    if not all(0 <= v <= 1 for v in center):
        raise ValueError("center must be in the image [0,1]")
    drift = numbers(spec["drift_px"], 2, "drift_px")
    if max(map(abs, drift)) > 1000000:
        raise ValueError("drift exceeds a million pixels")
    knots = field["knots"]
    if not isinstance(knots, list) or len(knots) < 2:
        raise ValueError("time curve needs at least two knots")
    for pair in knots:
        if not all(0 <= n <= 1 for n in numbers(pair, 2, "knot")):
            raise ValueError("knot coordinates must be in [0,1]")
    if knots[0][0] != 0 or knots[-1][0] != 1 or any(a[0] >= b[0] for a,b in zip(knots,knots[1:])):
        raise ValueError("knot positions must increase from 0 to 1")
    frames = spec["frames"]
    if not isinstance(frames, list) or len(frames) < 2:
        raise ValueError("sequence needs at least two frames")
    times = numbers([r["seconds"] for r in frames], len(frames), "timestamps")
    if any(a >= b for a,b in zip(times,times[1:])) or not math.isfinite(times[-1]-times[0]):
        raise ValueError("timestamps must increase in CSV order with finite duration")
    for r in frames:
        if not isinstance(r["path"], str) or not r["path"] or not re.fullmatch(r"[0-9a-f]{64}",r["sha256"]):
            raise ValueError("frame needs a path and SHA-256 digest")
    return spec


def make_recipe(manifest, destination, kind, angle, bend, cycles, center, knots, drift, size):
    frames = []
    source_size = None
    with manifest.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if rows.fieldnames != ["seconds", "path"]:
            raise ValueError("expected CSV header seconds,path")
        for row in rows:
            f = manifest.parent / row["path"]
            data = f.read_bytes()
            with Image.open(io.BytesIO(data)) as im:
                if source_size is None:
                    source_size = list(im.size)
                if list(im.size) != source_size:
                    raise ValueError(f"frame size differs: {f}")
                im.load()
            frames.append(dict(seconds=float(row["seconds"]), path=os.path.relpath(f,destination.parent),
                               sha256=hashlib.sha256(data).hexdigest()))
    if source_size is None:
        raise ValueError("empty manifest")
    spec = validate(dict(schema=VERSION, frames=frames, source_size=source_size, size=size or source_size,
                         field=dict(kind=kind, angle=angle, bend=bend, cycles=cycles,
                                    center=center, knots=knots), drift_px=drift))
    with destination.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(spec, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    return spec


def axes(n):
    return np.linspace(0., 1., n) if n > 1 else np.array([.5])


def field_array(spec):
    w,h = spec["size"]
    f = spec["field"]
    x,y = np.meshgrid(axes(w), axes(h))
    # Coordinates in square pixel units, with the center of the raster as origin.
    dx,dy = (x-.5)*max(1,w-1), (y-.5)*max(1,h-1)
    angle = math.radians(f["angle"] % 360)
    co,si = math.cos(angle), math.sin(angle)
    if abs(co)<1e-14: co=0.
    if abs(si)<1e-14: si=0.
    if f["kind"] == "iris":
        cx,cy = f["center"]
        sx,sy = max(1,w-1), max(1,h-1)
        radius = math.hypot(max(cx,1-cx)*sx, max(cy,1-cy)*sy)
        pos = np.hypot((x-cx)*sx, (y-cy)*sy)/radius
    else:
        extent = max(1,w-1)*abs(co) + max(1,h-1)*abs(si)
        pos = .5+(co*dx+si*dy)/extent
        if f["kind"] == "wave":
            cross = .5+(-si*dx+co*dy)/(max(1,w-1)*abs(si)+max(1,h-1)*abs(co))
            pos += f["bend"]*np.sin(np.pi*pos)*np.sin(2*np.pi*f["cycles"]*cross)
    knots = np.array(f["knots"]).T
    return x, y, np.interp(pos, *knots)


def srgb_decode(c):
    return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


def srgb_encode(c):
    return np.where(c <= .0031308, 12.92*c, 1.055*np.maximum(c,0)**(1/2.4)-.055)


def load_frame(base, row, expected_size):
    data = (base/row["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"source digest changed: {row['path']}")
    with Image.open(io.BytesIO(data)) as img:
        if list(img.size) != expected_size:
            raise ValueError(f"source dimensions differ: {row['path']}")
        rgba = np.asarray(img.convert("RGBA"),dtype=np.float32)/255
    rgba[:,:,:3] = srgb_decode(rgba[:,:,:3])*rgba[:,:,3:4]
    return rgba


def bilinear(im, x, y):
    h,w = im.shape[:2]
    u,v = np.clip(x,0,w-1),np.clip(y,0,h-1)
    a,b = u.astype(np.intp),v.astype(np.intp)
    c,d = np.minimum(a+1,w-1),np.minimum(b+1,h-1)
    fx,fy = (u-a)[:,None],(v-b)[:,None]
    return ((1-fx)*im[b,a]+fx*im[b,c])*(1-fy) + ((1-fx)*im[d,a]+fx*im[d,c])*fy


def composite(spec, base):
    validate(spec)
    w,h = spec["source_size"]
    x,y,t = field_array(spec)
    tx = t.ravel()
    times = np.array([r["seconds"] for r in spec["frames"]],dtype=float)
    # Work in elapsed seconds to avoid adding small offsets back to a large origin.
    elapsed = times-times[0]
    target = tx*elapsed[-1]
    left = np.clip(np.searchsorted(elapsed,target,side="right")-1,0,len(times)-2)
    order = np.argsort(left, kind="stable")
    boundaries = np.searchsorted(left[order], np.arange(len(times)))
    alpha = (target-elapsed[left])/(elapsed[left+1]-elapsed[left])
    u = x.ravel()*(w-1) + (tx-.5)*spec["drift_px"][0]
    v = y.ravel()*(h-1) + (tx-.5)*spec["drift_px"][1]
    out = np.empty((tx.size,4),dtype=np.float64)
    prev = load_frame(base,spec["frames"][0],spec["source_size"])
    for i,row in enumerate(spec["frames"][1:]):
        current = load_frame(base,row,spec["source_size"])
        sel = order[boundaries[i]:boundaries[i+1]]
        if sel.size:
            mix = alpha[sel,None]
            out[sel] = bilinear(prev,u[sel],v[sel])*(1-mix) + bilinear(current,u[sel],v[sel])*mix
        prev = current
    out[:,:3] = srgb_encode(np.divide(out[:,:3],out[:,3:],out=np.zeros_like(out[:,:3]),where=out[:,3:]>0))
    return Image.fromarray(np.round(np.clip(out,0,1)*255).astype("uint8").reshape((*t.shape,4))),t


def palette(t):
    i = np.clip(t,0,1)*(len(COLORS)-1)
    k = np.minimum(i.astype(int),len(COLORS)-2)
    f = (i-k)[...,None]
    return ((1-f)*COLORS[k]+f*COLORS[k+1]).round().astype("uint8")


def atlas_map(t, spec):
    # Keep the map legible even when a small analytical test uses a few pixels.
    preview = Image.fromarray(palette(t))
    preview.thumbnail((1120,720),Image.Resampling.BOX)
    w = max(preview.width,420)
    sheet = Image.new("RGB",(w,preview.height+87),(246,240,222))
    sheet.paste(preview,((w-preview.width)//2,0))
    pen = ImageDraw.Draw(sheet)
    y = preview.height
    f = ImageFont.load_default(size=15)
    small = ImageFont.load_default(size=12)
    pen.text((16,y+7),"TIME OF EXPOSURE",fill="#172e37",font=f)
    first,last = (spec["frames"][i]["seconds"] for i in (0,-1))
    strip = np.repeat(palette(np.linspace(0,1,w-32))[None,:,:],10,axis=0)
    sheet.paste(Image.fromarray(strip),(16,y+36))
    for n in (0,.25,.5,.75,1):
        at = 16+round(n*(w-33))
        pen.line((at,y+47,at,y+52),fill="#17323a")
        pen.text((at,y+55),f"{first+n*(last-first):.5g} s",fill="#172e37",font=small,
                 anchor=("lt" if n==0 else "rt" if n==1 else "mt"))
    return sheet


def export(recipe, destination):
    spec = validate(json.loads(recipe.read_text(encoding="utf-8")))
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        folder = Path(tmp)/"edition"
        folder.mkdir()
        plate,t = composite(spec,recipe.parent)
        plate.save(folder/"plate.png")
        Image.fromarray((t*65535).round().astype("uint16")).save(folder/"time-16.png")
        atlas_map(t,spec).save(folder/"time-key.png")
        folder.rename(destination)
    return hashlib.sha256((destination/"plate.png").read_bytes()).hexdigest()


def parser():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command", required=True)
    init=sub.add_parser("init",help="seal a timestamped CSV sequence into an editable JSON recipe")
    init.add_argument("manifest",type=Path)
    init.add_argument("recipe",type=Path)
    init.add_argument("--field",choices=FIELDS,default="sweep")
    init.add_argument("--angle",type=float,default=0,help="degrees clockwise from left-to-right")
    init.add_argument("--bend",type=float,default=.22,help="wave displacement, relative to frame")
    init.add_argument("--cycles",type=float,default=1.5,help="wave cycles along the transverse axis")
    init.add_argument("--center",nargs=2,type=float,default=[.5,.5],metavar=("X","Y"),help="normalized iris focus")
    init.add_argument("--knots",default="0:0,1:1",help="position:time pairs in [0,1], e.g. 0:1,0.3:0,1:1")
    init.add_argument("--drift",nargs=2,type=float,default=[0,0],metavar=("DX","DY"),help="source-pixel drift across the recording")
    init.add_argument("--size",nargs=2,type=int,metavar=("W","H"),help="export raster size")
    run=sub.add_parser("render",help="verify all original frames and export a plate, 16-bit map and key")
    run.add_argument("recipe",type=Path)
    run.add_argument("destination",type=Path,help="new directory for this edition")
    return ap


def main():
    ap=parser()
    a=ap.parse_args()
    try:
        if a.command=="init":
            knots = [[float(n) for n in pair.split(":")] for pair in a.knots.split(",")]
            spec=make_recipe(a.manifest,a.recipe,a.field,a.angle,a.bend,a.cycles,a.center,knots,a.drift,a.size)
            print(f"Sealed {len(spec['frames'])} frames in {a.recipe}")
        else:
            print(f"{a.destination}   {export(a.recipe,a.destination)}")
    except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:
        ap.exit(2,f"slit-almanac: {exc}\n")


if __name__=="__main__":
    main()
