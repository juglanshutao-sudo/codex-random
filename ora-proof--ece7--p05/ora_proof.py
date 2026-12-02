"""Read-only ORA compositor and flattened-preview comparison for print handoffs."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from io import BytesIO

import numpy as np
from PIL import Image, ImageChops

MAX_PIXELS = 16_000_000
MAX_TOTAL_PIXELS = 96_000_000
MAX_MEMBER = 100_000_000
MODES = {"svg:src-over", "svg:multiply", "svg:screen"}
COMMON = {"name", "opacity", "visibility", "composite-op", "selected", "edit-locked", "alpha-preserve"}

def check(condition, message):
    if not condition:
        raise ValueError(message)

def read_member(archive, name, limit=MAX_MEMBER):
    check(name in archive.namelist(), f"missing archive member {name!r}")
    check(archive.getinfo(name).file_size <= limit, f"member exceeds read limit: {name!r}")
    return archive.read(name)

def png_image(archive, name, warnings):
    check(all(part not in ("", ".", "..") for part in name.split("/")) and "\\" not in name,
          f"expected a relative archive path: {name!r}")
    data = read_member(archive, name)
    check(data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", f"{name!r} is not PNG")
    check(len(data) > 25 and data[24] <= 8, f"{name!r}: only PNG samples up to 8 bits are supported")
    with Image.open(BytesIO(data)) as pic:
        check(pic.width * pic.height <= MAX_PIXELS and pic.n_frames == 1, f"{name!r}: large or animated PNG")
        if any(key in pic.info for key in ("icc_profile", "gamma", "chromaticity")):
            warnings.add("PNG carries colour metadata. Differences are measured in encoded sample values.")
        pic.load()
        return pic.convert("RGBA")

def optional_bounds(box):
    l, t, r, b = box
    return list(box) if r > l and b > t else None

def paint(dest, source, xy, mode, opacity):
    """Clip first. Quantize the effective alpha once at each compositing boundary."""
    x, y = xy
    box = optional_bounds((max(x,0), max(y,0), min(dest.width,x+source.width), min(dest.height,y+source.height)))
    if box is None or opacity == 0:
        return box
    l,t,r,b = box
    tile = source.crop((l-x,t-y,r-x,b-y))
    if opacity < 1:
        tile.putalpha(tile.getchannel("A").point([int(a*opacity+0.5) for a in range(256)]))
    if mode == "svg:src-over":
        dest.alpha_composite(tile, (l,t))
        return box
    # W3C separable blend in straight RGB followed by source-over.
    # Stripes bound the temporary floating-point working set.
    for top in range(t,b,32):
        end = min(b,top+32)
        front = np.asarray(tile.crop((0,top-t,r-l,end-t)), dtype=np.float64) / 255
        back = np.asarray(dest.crop((l,top,r,end)), dtype=np.float64) / 255
        ca, cb = front[:,:,:3], back[:,:,:3]
        aa, ab = front[:,:,3:], back[:,:,3:]
        blend = ca*cb if mode == "svg:multiply" else ca + cb - ca*cb
        alpha = aa + ab*(1-aa)
        mixed = aa*(1-ab)*ca + aa*ab*blend + (1-aa)*ab*cb
        rgb = np.divide(mixed, alpha, out=np.zeros_like(mixed), where=alpha>0)
        pixels = np.concatenate((rgb,alpha),axis=2)
        dest.paste(Image.fromarray(np.floor(np.clip(pixels,0,1)*255+0.5).astype(np.uint8)), (l,top))
    return box

class Document:
    def __init__(self, archive, probe, legacy_groups=None):
        self.legacy_groups = legacy_groups
        self.archive = archive
        self.probe = probe
        self.layers = []
        self.trace = []
        self.warnings = set()
        self.decoded = 0
        names = archive.namelist()
        check(len(names) <= 8192 and len(names) == len(set(names)), "too many or duplicate archive members")
        check(read_member(archive,"mimetype",64) == b"image/openraster", "not an OpenRaster archive")
        raw = read_member(archive, "stack.xml", 2_000_000)
        xml = raw.decode("utf-8-sig")
        check("<!DOCTYPE" not in xml and "<!ENTITY" not in xml, "XML declarations containing DTD/entities are unsupported")
        root = ET.fromstring(xml)
        check(root.tag == "image" and len(root) == 1 and root[0].tag == "stack", "expected image with one root stack")
        self.version = root.get("version","")
        check(self.version in ("", "0.0.1","0.0.2","0.0.3","0.0.4","0.0.5","0.0.6"), "unknown ORA version")
        self.size = (int(root.get("w","0")), int(root.get("h","0")))
        w,h = self.size
        check(w>0 and h>0 and w*h<=MAX_PIXELS, "unsupported canvas dimensions")
        check(not probe or 0<=probe[0]<w and 0<=probe[1]<h, "probe is outside canvas")
        self.stack = root[0]
        check(float(self.stack.get("opacity", "1")) == 1 and self.stack.get("visibility","visible")=="visible"
              and self.stack.get("composite-op","svg:src-over")=="svg:src-over", "non-neutral root stack properties")
        allowed = {"name", "w", "h", "version", "xres", "yres"}
        check(not set(root.attrib)-allowed, f"unsupported image attributes: {sorted(set(root.attrib)-allowed)}")
        self.validate_tree(self.stack)

    def validate_tree(self, elem, depth=0):
        check(depth < 48, "layer stack exceeds depth limit")
        check(elem.tag in ("stack","layer"), f"unsupported node <{elem.tag}>")
        allowed = COMMON | ({"x","y","src"} if elem.tag=="layer" else {"x","y","isolation"})
        check(not set(elem.attrib)-allowed, f"unsupported attributes on {elem.tag}: {sorted(set(elem.attrib)-allowed)}")
        if elem.tag=="layer":
            check(len(elem)==0, "effects and nested layer content are unsupported")
        for child in elem:
            self.validate_tree(child, depth+1)

    def render(self):
        canvas = Image.new("RGBA", self.size)
        self.children(self.stack, canvas,"root",True,1.,1)
        return canvas

    def children(self, stack, dest, path, visible, factor, buffers):
        for idx in reversed(range(len(stack))):
            node = stack[idx]
            key = f"{path}/{idx+1}"
            label = node.get("name", "")
            flag = node.get("visibility","visible")
            check(flag in ("visible","hidden"), f"{key}: bad visibility")
            active = visible and flag == "visible"
            opacity = float(node.get("opacity","1"))
            check(math.isfinite(opacity) and 0<=opacity<=1, f"{key}: invalid opacity")
            mode = node.get("composite-op","svg:src-over")
            info = dict(path=key, name=label, kind=node.tag, visible=active, opacity=opacity, mode=mode)
            self.layers.append(info)
            before = dest.getpixel(self.probe) if self.probe and dest else None
            applied = factor * opacity
            if node.tag == "stack":
                isolation = node.get("isolation")
                if isolation is None:
                    if self.version == "0.0.6":
                        isolation = "isolate"
                    else:
                        check(self.legacy_groups is not None,
                              f"{key}: legacy group needs explicit isolation; select --legacy-groups isolate or auto")
                        isolation = self.legacy_groups
                        self.warnings.add(f"{key}: using user-selected legacy isolation={isolation}")
                check(isolation in ("auto","isolate"), f"{key}: invalid isolation")
                info["isolation"] = isolation
                if node.get("x","0")!="0" or node.get("y","0")!="0":
                    self.warnings.add(f"{key}: group offsets ignored by OpenRaster 0.0.6.")
                if isolation=="auto":
                    self.children(node, dest, key, active, applied, buffers)
                else:
                    check(mode in MODES, f"{key}: unsupported group mode {mode}")
                    check(not active or (buffers+1)*self.size[0]*self.size[1] <= 48_000_000, "isolated group working set too large")
                    layer = Image.new("RGBA",self.size) if active else None
                    self.children(node, layer, key, active, 1., buffers+1)
                    if active:
                        paint(dest, layer, (0,0), mode, applied)
                if self.probe and active:
                    self.trace.append(dict(path=key, scope="group", before=before, after=dest.getpixel(self.probe)))
                continue
            check(mode in MODES, f"{key}: unsupported layer mode {mode}")
            source = node.get("src","")
            pic = png_image(self.archive, source, self.warnings)
            self.decoded += pic.width*pic.height
            check(self.decoded <= MAX_TOTAL_PIXELS,"cumulative layer pixel limit exceeded")
            x,y = int(node.get("x","0")),int(node.get("y","0"))
            info.update(source=source, offset=[x,y], size=list(pic.size))
            bounds = optional_bounds((max(0,x),max(0,y),min(self.size[0],x+pic.width),min(self.size[1],y+pic.height)))
            info["clipped_bounds"] = bounds
            if active and bounds:
                paint(dest,pic,(x,y),mode,applied)
                if self.probe:
                    px,py=self.probe
                    if x<=px<x+pic.width and y<=py<y+pic.height:
                        self.trace.append(dict(path=key, scope="layer", local=[px-x,py-y],
                                               source=pic.getpixel((px-x,py-y)), effective_opacity=applied,
                                               before=before, after=dest.getpixel(self.probe)))

def compare(image, reference, tolerance):
    check(image.size==reference.size, "mergedimage dimensions differ from canvas")
    # Premultiplied RGB makes transparent-colour differences invisible; include alpha itself.
    diff = ImageChops.difference(image.convert("RGBa"), reference.convert("RGBa"))
    channels=diff.split()
    peak=channels[0]
    for channel in channels[1:]:
        peak=ImageChops.lighter(peak,channel)
    tally=peak.histogram()
    mask=peak.point(lambda v:255 if v>tolerance else 0)
    n=sum(tally[tolerance+1:])
    raw = ImageChops.difference(image, reference).split()
    raw_peak = ImageChops.lighter(ImageChops.lighter(raw[0],raw[1]), ImageChops.lighter(raw[2],raw[3]))
    report=dict(status="difference" if n else "match", tolerance=tolerance,
                raw_different_pixels=sum(raw_peak.histogram()[1:]), visible_different_pixels=sum(tally[1:]),
                over_tolerance=n, max_delta=peak.getextrema()[1], bbox=mask.getbbox(),
                metric="maximum 8-bit premultiplied RGB or alpha channel difference")
    if report["max_delta"]:
        highest = peak.point(lambda v: 255 if v == report["max_delta"] else 0)
        top = highest.getbbox()[1]
        left = highest.crop((0, top, image.width, top + 1)).getbbox()[0]
        report["peak_xy"] = [left, top]
    else:
        report["peak_xy"] = None
    heat = Image.new("RGB",image.size,(18,21,28))
    heat.paste((255,96,48), mask=mask)
    return report, heat

def audit(src, output, tolerance, probe, legacy_groups=None, probe_peak=False):
    check(not output.exists() and not output.is_symlink(), "destination already exists")
    with zipfile.ZipFile(src) as archive:
        doc=Document(archive,probe,legacy_groups)
        image=doc.render()
        heat=None
        result=dict(status="no_reference")
        if "mergedimage.png" in archive.namelist():
            ref=png_image(archive, "mergedimage.png",doc.warnings)
            result,heat=compare(image,ref,tolerance)
        if probe_peak and result.get("peak_xy") is not None:
            probe = tuple(result["peak_xy"])
            measured_warnings = doc.warnings.copy()
            doc = Document(archive, probe, legacy_groups)
            doc.render()
            doc.warnings.update(measured_warnings)
        report=dict(ora_version=doc.version or None, canvas=list(doc.size), layers=doc.layers,
                    comparison=result, warnings=sorted(doc.warnings))
        if probe:
            report["probe"]=dict(xy=probe, trace=doc.trace, composite=image.getpixel(probe),
                                 reference=ref.getpixel(probe) if heat else None)
    # Stage complete files out of sight, reserve destination exclusively, then move into it.
    with tempfile.TemporaryDirectory(prefix=".ora-proof-",dir=output.parent) as tmp:
        stage=Path(tmp)
        image.save(stage/"composite.png")
        if heat:
            heat.save(stage/"difference.png")
        (stage/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        output.mkdir()
        try:
            for file in stage.iterdir():
                file.rename(output/file.name)
        except BaseException:
            shutil.rmtree(output)
            raise
    return result

def coordinates(value):
    if not re.fullmatch(r"[0-9]+,[0-9]+",value):
        raise argparse.ArgumentTypeError("expected x,y")
    return tuple(map(int,value.split(",")))

def main():
    p=argparse.ArgumentParser(description="Recompose an OpenRaster file and compare it with its saved preview.")
    p.add_argument("source",type=Path,help="input .ora")
    p.add_argument("output",type=Path,help="new directory for PNGs and report.json")
    p.add_argument("--tolerance",type=int,default=0,metavar="0..255",help="maximum accepted per-channel discrepancy")
    diagnostic = p.add_mutually_exclusive_group()
    diagnostic.add_argument("--probe-peak", action="store_true", help="trace the first worst visible discrepancy")
    diagnostic.add_argument("--probe",type=coordinates,metavar="X,Y",help="trace source and composite values at one pixel")
    p.add_argument("--legacy-groups", choices=("isolate","auto"),
                   help="interpret only legacy groups with missing isolation; recorded per group")
    args=p.parse_args()
    try:
        check(0<=args.tolerance<=255,"tolerance must be between 0 and 255")
        result=audit(args.source,args.output,args.tolerance,args.probe,args.legacy_groups,args.probe_peak)
    except (OSError,ValueError,ET.ParseError,zipfile.BadZipFile,RuntimeError,Image.DecompressionBombError,EOFError) as exc:
        print(f"ora-proof: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=False))
    return {"match":0,"difference":1,"no_reference":3}[result["status"]]

if __name__=="__main__":
    sys.exit(main())
