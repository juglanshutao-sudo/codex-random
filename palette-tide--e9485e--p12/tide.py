"""Palette Tide. Edit and render named palette cycles from an indexed PNG."""
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

from PIL import Image


def integer(value, label, lo=None, hi=None):
    if type(value) is not int or (lo is not None and value < lo) or (hi is not None and value > hi):
        raise ValueError(f"invalid integer for {label}: {value}")


def source(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "P" or image.n_frames != 1:
            raise ValueError("source must be a single indexed (P) PNG")
        if "transparency" in image.info:
            raise ValueError("source needs an opaque palette (remove the tRNS chunk)")
        if image.width*image.height > 4_000_000:
            raise ValueError("source exceeds 4 million pixels")
        palette = bytes(image.getpalette("RGB"))
        # Start a new canvas: PNG author notes must not become GIF control extensions.
        raster = Image.frombytes("P", image.size, image.tobytes())
        raster.putpalette(palette)
    if raster.getextrema()[1] >= len(palette)//3:
        raise ValueError("pixel index outside the PNG palette")
    return raster, palette


def validate(doc, palette):
    if (not isinstance(doc, dict) or set(doc) != {"version","image","title","tick_cs","bands"}
            or type(doc["version"]) is not int or doc["version"] != 1):
        raise ValueError("expected a Palette Tide version 1 project")
    for field in ("image","title"):
        if not isinstance(doc[field], str) or not doc[field].strip():
            raise ValueError(f"missing {field}")
    integer(doc["tick_cs"], "tick_cs (1..65535)", 1, 65535)
    if not isinstance(doc["bands"],list):
        raise ValueError("bands must be an array")
    occupied, names = set(), set()
    for b in doc["bands"]:
        if not isinstance(b,dict) or set(b) != {"name","first","last","step","every","phase"}:
            raise ValueError("band needs name, first, last, step, every, phase")
        name = b["name"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise ValueError("band names must be nonempty and unique")
        names.add(name)
        integer(b["first"],"first",0,len(palette)//3-1)
        integer(b["last"],"last",b["first"]+1,len(palette)//3-1)
        integer(b["every"],"every",1)
        integer(b["step"],"step")
        integer(b["phase"],"phase")
        indices = set(range(b["first"],b["last"]+1))
        if occupied & indices:
            raise ValueError(f"overlapping bands at {name}")
        occupied |= indices


def load(path):
    doc=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc,dict) or not isinstance(doc.get("image"),str):
        raise ValueError("project needs an image path")
    img_path=path.parent/doc["image"]
    raster,palette=source(img_path)
    validate(doc,palette)
    return doc,img_path,raster,palette


def band_period(b):
    length=b["last"]-b["first"]+1
    moves=length//math.gcd(length,b["step"])
    return 1 if moves==1 else moves*b["every"]


def summary(doc,raster,palette):
    periods=[band_period(b) for b in doc["bands"]]
    period=math.lcm(*periods)
    return {"title":doc["title"],"size":list(raster.size),"colors":len(palette)//3,
            "index_sha256":hashlib.sha256(raster.tobytes()).hexdigest(),
            "bands":[dict(b,period_ticks=p) for b,p in zip(doc["bands"],periods)],
            "period_ticks":period,"tick_cs":doc["tick_cs"],"duration_cs":period*doc["tick_cs"]}


def colors_at(palette,bands,tick):
    result=bytearray(palette)
    for b in bands:
        first,last=b["first"],b["last"]
        n=last-first+1
        offset=(b["phase"] + b["step"]*(tick//b["every"]))%n
        start,cut,end=3*first,3*(last+1-offset),3*(last+1)
        result[start:end]=palette[cut:end]+palette[start:cut]
    return bytes(result)


def styled(raster,colors):
    image=raster.copy()
    image.putpalette(colors)
    return image


def write_new(path, writer):
    # Publish a finished single file atomically without replacing an existing revision.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        stage=Path(file.name)
    try:
        writer(stage)
        os.link(stage,path)
    finally:
        stage.unlink(missing_ok=True)


def save(doc,img_path,palette,path):
    revised=dict(doc,image=os.path.relpath(img_path.resolve(),path.parent.resolve()))
    validate(revised,palette)
    write_new(path,lambda stage: stage.write_text(
        json.dumps(revised,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"))


def compressed_indices(raster):
    # Ask Pillow for a single LZW-compressed full-frame raster, without quantization.
    grey=bytes(channel for n in range(256) for channel in (n,n,n))
    data=io.BytesIO()
    styled(raster,grey).save(data,format="GIF",optimize=False,interlace=False)
    blob=data.getvalue()
    table_size=3*(2 << (blob[10]&7))
    offset=13+table_size
    if blob[offset]!=44 or blob[offset+9]!=0 or blob[-1]!=59:
        raise ValueError("unexpected standalone GIF image descriptor")
    return blob[offset+10:-1]


def export(doc,raster,palette,target):
    if max(raster.size) > 65535:
        raise ValueError("GIF width and height must each be <= 65535; use frame for single PNG output")
    manifest=summary(doc,raster,palette)
    period=manifest["period_ticks"]
    if period>4096 or period*raster.width*raster.height>180_000_000:
        raise ValueError(f"cycle of {period} ticks exceeds export budget (4096 ticks / 180M pixel-ticks)")
    if os.path.lexists(target):
        raise ValueError(f"destination already exists: {target}")
    stage=Path(tempfile.mkdtemp(prefix=".palette-tide-",dir=target.parent))
    try:
        pngs=stage/"frames"
        pngs.mkdir()
        payload=compressed_indices(raster)
        bits=max(1,(len(palette)//3-1).bit_length())
        table_size=3*(1<<bits)
        width,height=raster.size
        with (stage/"loop.gif").open("wb") as gif:
            gif.write(b"GIF89a"+struct.pack("<HHBBB",width,height,0xF0|(bits-1),0,0))
            gif.write(palette.ljust(table_size,b"\0"))
            gif.write(b"!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00")
            for tick in range(period):
                colors=colors_at(palette,doc["bands"],tick)
                styled(raster,colors).save(pngs/f"{tick:04}.png")
                gif.write(b"!\xf9\x04\x04"+struct.pack("<H",doc["tick_cs"])+b"\0\0")
                gif.write(b","+struct.pack("<HHHHB",0,0,width,height,0x80|(bits-1)))
                gif.write(colors.ljust(table_size,b"\0"))
                gif.write(payload)
            gif.write(b";")
        (stage/"cycle.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return manifest


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_identity(folder, doc, raster, palette):
    return {
        "schema": "palette-tide-handoff-v1",
        "score_sha256": file_digest(folder / "score.json"),
        "source_file_sha256": file_digest(folder / "source.png"),
        "palette_sha256": hashlib.sha256(palette).hexdigest(),
        "index_sha256": hashlib.sha256(raster.tobytes()).hexdigest(),
        "size": list(raster.size),
        "period_ticks": math.lcm(*(band_period(b) for b in doc["bands"])),
    }


def pack(doc, raster, palette, destination):
    if os.path.lexists(destination):
        raise ValueError(f"destination already exists: {destination}")
    stage = Path(tempfile.mkdtemp(prefix=".palette-handoff-", dir=destination.parent))
    try:
        # A normalized local PNG makes the score portable even when the original is elsewhere.
        styled(raster, palette).save(stage / "source.png")
        bundled = dict(doc, image="source.png")
        write_json(stage / "score.json", bundled)
        identity = package_identity(stage, bundled, raster, palette)
        write_json(stage / "identity.json", identity)
        stage.rename(destination)
        return identity
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def check_package(folder):
    saved = json.loads((folder / "identity.json").read_text(encoding="utf-8"))
    if not isinstance(saved, dict) or saved.get("schema") != "palette-tide-handoff-v1":
        raise ValueError("unknown handoff manifest")
    doc = json.loads((folder / "score.json").read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("image") != "source.png":
        raise ValueError("bundled score must reference its local source.png")
    raster, palette = source(folder / "source.png")
    validate(doc, palette)
    current = package_identity(folder, doc, raster, palette)
    changed = [field for field, value in current.items() if saved.get(field) != value]
    if changed:
        raise ValueError("handoff mismatch: " + ", ".join(changed))
    return dict(current, verified=True, title=doc["title"])


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    new=sub.add_parser("new",help="start an empty score referencing an indexed PNG")
    new.add_argument("image",type=Path)
    new.add_argument("output",type=Path)
    new.add_argument("--title",required=True)
    new.add_argument("--tick-cs",type=int,default=8)
    check = sub.add_parser("check",help="verify a received handoff directory against its identity manifest")
    check.add_argument("folder",type=Path)
    for action in ("show","band","frame","export","pack"):
        s=sub.add_parser(action)
        s.add_argument("project",type=Path)
        if action!="show":
            s.add_argument("output",type=Path)
        if action=="band":
            s.add_argument("name")
            for field in ("first","last","step","every","phase"):
                s.add_argument("--"+field,type=int)
        if action=="frame":
            s.add_argument("tick",type=int)
    return p


def main():
    args=parser().parse_args()
    if args.action=="check":
        print(json.dumps(check_package(args.folder),ensure_ascii=False,indent=2))
        return
    if args.action=="new":
        _,palette=source(args.image)
        save({"title":args.title,"version":1,"bands":[],"tick_cs":args.tick_cs},args.image,palette,args.output)
        return
    doc,img_path,raster,palette=load(args.project)
    if args.action=="pack":
        result=pack(doc,raster,palette,args.output)
    elif args.action=="show":
        result=summary(doc,raster,palette)
    elif args.action=="band":
        band=next((b for b in doc["bands"] if b["name"]==args.name),None)
        if band is None:
            band={"name":args.name,"step":1,"every":1,"phase":0}
            doc["bands"].append(band)
        for key in ("first","last","step","every","phase"):
            if getattr(args,key) is not None:
                band[key]=getattr(args,key)
        save(doc,img_path,palette,args.output)
        return
    elif args.action=="frame":
        img=styled(raster,colors_at(palette,doc["bands"],args.tick))
        write_new(args.output,lambda stage: img.save(stage,format="PNG"))
        return
    else:
        result=export(doc,raster,palette,args.output)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,OverflowError,Image.DecompressionBombError,RecursionError) as exc:
        sys.exit(f"Palette Tide: {exc}")
