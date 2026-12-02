"""Trace one exported pixel back to its ILBM plane bits and palette bytes."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from plate import MAX_INPUT, FormatError, header, read_plane, scan


def digest(data):
    return hashlib.sha256(data).hexdigest()


def locate_packet(data, start, end, byte_in_row, compressed):
    """Locate the physical value byte supplying one expanded plane byte."""
    if not compressed:
        return "raw", [start,end], start+byte_in_row
    pos, produced = start, 0
    while pos < end:
        packet = pos
        control = int.from_bytes(data[pos:pos+1], "big", signed=True)
        pos += 1
        if control == -128:
            continue
        count = 1+control if control >= 0 else 1-control
        literal = control >= 0
        stop = pos+(count if literal else 1)
        if stop > end:
            raise FormatError(f"packet exceeds verified plane row at {packet}")
        if byte_in_row < produced+count:
            offset = pos+(byte_in_row-produced if literal else 0)
            return "literal" if literal else "repeat", [packet,stop], offset
        produced += count
        pos = stop
    raise FormatError("no packet supplies the selected pixel")


def source_planes(data, props, info, ledger, x, y):
    count = info["planes"]+(info["masking"]==1)
    body = props["BODY"]
    pos = body["data_offset"]
    stop = pos+body["size"]
    compressed = info["compression"]
    width = info["plane_row_bytes"]
    if len(ledger) != info["height"]*count:
        raise FormatError("inconsistent plane row count in ledger")
    # Establish boundaries from the source, even if a recorded offset is wrong.
    if compressed:
        for _ in range(y*count):
            _,pos = read_plane(data,pos,stop,width,True)
    else:
        pos += y*count*width
    result = []
    for p in range(count):
        start = pos
        decoded,pos = read_plane(data,pos,stop,width,compressed)
        role = "color" if p < info["planes"] else "opaque"
        entry = ledger[y*count+p]
        if (entry["start"],entry["end"],entry["y"],entry["plane"],entry["role"],
            entry["decoded_sha256"]) != (start,pos,y,p,role,digest(decoded)):
            raise FormatError(f"ledger disagrees with source row {y} plane {p}")
        kind,span,addr = locate_packet(data,start,pos,x//8,compressed)
        bit_number = 7-(x%8)
        if data[addr] != decoded[x//8]:
            raise FormatError("source packet and decoded row disagree")
        result.append(dict(plane=p, role=role, plane_row_span=[start,pos], kind=kind,
                           packet_span=span, source_byte_offset=addr, source_byte=data[addr],
                           bit_number=bit_number,bit=(data[addr] >> bit_number)&1))
    return result


def exported_pixel(bundle, manifest, w, h, x, y):
    channels = []
    for name,magic,row_width in (("color.ppm","P6",w*3),("opaque.pbm","P4",(w+7)//8)):
        prefix = f"{magic}\n{w} {h}\n".encode()+(b"255\n" if magic=="P6" else b"")
        raw = (bundle/name).read_bytes()
        if digest(raw) != manifest["outputs"][name]:
            raise FormatError(f"{name} digest differs from manifest")
        if not raw.startswith(prefix) or len(raw)!=len(prefix)+h*row_width:
            raise FormatError(f"unexpected {name} dimensions or payload")
        start = len(prefix)+y*row_width
        if magic=="P6":
            channels.append(list(raw[start+3*x:start+3*x+3]))
        else:
            channels.append(bool(raw[start+x//8] & (128 >> (x%8))))
    return tuple(channels)


def trace(source, bundle, x, y):
    with source.open("rb") as stream:
        data = stream.read(MAX_INPUT+1)
    if len(data)>MAX_INPUT:
        raise FormatError("input exceeds size limit")
    manifest = json.loads((bundle/"provenance.json").read_bytes())
    if manifest["schema"] != 1:
        raise FormatError("unsupported provenance schema")
    source_digest = digest(data)
    if source_digest != manifest["source"]["sha256"]:
        raise FormatError("source digest differs from manifest")
    chunks,props = scan(data)
    info = header(data,props)
    if chunks!=manifest["chunks"] or info!=manifest["header"]:
        raise FormatError("source chunk/header metadata disagrees with ledger")
    w,h = info["width"],info["height"]
    if not (0 <= x < w and 0 <= y < h):
        raise FormatError(f"coordinate ({x},{y}) is outside {w}x{h}")
    planes = source_planes(data,props,info,manifest["plane_rows"],x,y)
    index = sum(p["bit"]<<p["plane"] for p in planes if p["role"]=="color")
    cmap = props["CMAP"]
    if 3*index+3 > cmap["size"]:
        raise FormatError(f"palette index {index} exceeds source CMAP")
    address = cmap["data_offset"]+3*index
    rgb = list(data[address:address+3])
    palette = manifest["palette"][index]
    if palette["rgb"]!=rgb or palette["index"]!=index:
        raise FormatError("recorded palette disagrees with source CMAP")
    mask = info["masking"]
    reason = ("no mask","mask plane","transparent index")[mask]
    if mask==1:
        opaque = bool(planes[-1]["bit"])
    elif mask==2:
        opaque = index!=info["transparent_index"]
    else:
        opaque = True
    if exported_pixel(bundle,manifest,w,h,x,y) != (rgb,opaque):
        raise FormatError("exported pixel disagrees with source")
    return dict(x=x,y=y,index=index,rgb=rgb,opaque=opaque,opacity_source=reason,
                transparent_index=info["transparent_index"],palette_byte_offset=address,
                planes=planes,source_sha256=source_digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("bundle",type=Path,help="directory produced by plate.py")
    parser.add_argument("x",type=int,help="zero-based column, from left")
    parser.add_argument("y",type=int,help="zero-based row, from top")
    args = parser.parse_args()
    try:
        record = trace(args.source,args.bundle,args.x,args.y)
    except (KeyError,TypeError,IndexError,ValueError,OSError) as e:
        print(f"ilbm-trace: {e}",file=sys.stderr)
        return 2
    print(json.dumps(record,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
