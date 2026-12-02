"""Export one indexed IFF ILBM and its source-byte ledger. Python 3.10+."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

MAX_INPUT = 128 * 1024 * 1024
MAX_PIXELS = 20_000_000
MAX_PLANE_ROWS = 200_000
SINGLETON = {"BMHD", "CMAP", "CAMG", "BODY"}
UNSUPPORTED = {"PCHG", "SHAM", "CTBL", "DYCP", "BEAM", "DCOL", "DGBL", "DLTA",
               "ANHD", "DEST", "CLUT", "DPEL"}


class FormatError(ValueError):
    pass


def scan(data):
    if len(data) < 12 or data[:4] != b"FORM" or data[8:12] != b"ILBM":
        raise FormatError("expected standalone FORM ILBM")
    if 8 + int.from_bytes(data[4:8], "big") != len(data):
        raise FormatError("FORM size disagrees with file length")
    chunks, props = [], {}
    offset = 12
    while offset < len(data):
        if len(data) - offset < 8:
            raise FormatError(f"truncated chunk header at {offset}")
        ident = data[offset:offset+4].decode("latin1")
        size = int.from_bytes(data[offset+4:offset+8], "big")
        start, end = offset+8, offset+8+size
        next_offset = end + size % 2
        if next_offset > len(data):
            raise FormatError(f"truncated {ident} payload or alignment byte at {offset}")
        entry = dict(id=ident, offset=offset, data_offset=start, size=size,
                     pad_bytes=size % 2)
        chunks.append(entry)
        if ident in UNSUPPORTED:
            raise FormatError(f"unsupported interpretation-changing chunk {ident} at {offset}")
        if ident in SINGLETON:
            if ident in props:
                raise FormatError(f"duplicate {ident} at {offset}")
            if "BODY" in props:
                raise FormatError(f"{ident} property follows BODY at {offset}")
            props[ident] = entry
        offset = next_offset
    missing = sorted({"BMHD", "CMAP", "BODY"} - props.keys())
    if missing:
        raise FormatError("required chunks missing: " + ", ".join(missing))
    return chunks, props


def header(data, props):
    bmhd = props["BMHD"]
    if bmhd["size"] != 20:
        raise FormatError("BMHD should contain 20 bytes")
    w,h,x,y,n,mask,comp,_pad,key,xa,ya,pw,ph = struct.unpack_from(
        ">HHhhBBBBHBBhh", data, bmhd["data_offset"])
    mode = None
    if "CAMG" in props:
        camg = props["CAMG"]
        if camg["size"] != 4:
            raise FormatError("CAMG should contain four bytes")
        mode = struct.unpack_from(">I", data, camg["data_offset"])[0]
        for flag, label in ((0x800, f"HAM{n}"), (0x80, "EHB"), (0x400, "dual playfield")):
            if mode & flag:
                raise FormatError(f"unsupported CAMG display mode: {label}")
    elif n == 6:
        raise FormatError("ambiguous 6-plane ILBM without CAMG (possible HAM6 or EHB)")
    if not 1 <= n <= 8:
        raise FormatError(f"unsupported depth {n}; expected 1..8 indexed planes")
    if mask not in (0,1,2):
        raise FormatError(f"unsupported masking {mask} (3 = lasso)")
    if comp not in (0,1):
        raise FormatError(f"unsupported compression {comp}")
    if not w or not h or w*h > MAX_PIXELS or h*(n+(mask==1)) > MAX_PLANE_ROWS:
        raise FormatError("invalid dimensions or image exceeds export limits")
    if mask == 2 and key >= 1 << n:
        raise FormatError("transparent index exceeds color plane capacity")
    return dict(width=w, height=h, planes=n, masking=mask, compression=comp,
                transparent_index=key if mask==2 else None, camg=mode,
                origin=[x,y], pixel_aspect=[xa,ya], page=[pw,ph],
                plane_row_bytes=2*((w+15)//16))


def read_plane(data, pos, stop, count, compressed):
    if not compressed:
        if pos+count > stop:
            raise FormatError(f"truncated raw plane row at {pos}")
        return data[pos:pos+count], pos+count
    out = bytearray()
    while len(out) < count:
        if pos >= stop:
            raise FormatError(f"truncated ByteRun1 control at {pos}")
        control = data[pos]
        pos += 1
        if control == 128:
            continue
        length = control+1 if control < 128 else 257-control
        if len(out)+length > count:
            raise FormatError(f"ByteRun1 packet at {pos-1} crosses plane row boundary")
        source_length = length if control < 128 else 1
        if pos+source_length > stop:
            raise FormatError(f"truncated ByteRun1 payload at {pos}")
        if control < 128:
            out.extend(data[pos:pos+length])
        else:
            out.extend([data[pos]]*length)
        pos += source_length
    return out, pos


def decode(data):
    chunks, props = scan(data)
    info = header(data, props)
    cmap = props["CMAP"]
    if not 3 <= cmap["size"] <= 768 or cmap["size"] % 3:
        raise FormatError("CMAP should contain 1..256 RGB triplets")
    palette = [data[p:p+3] for p in range(cmap["data_offset"],cmap["data_offset"]+cmap["size"],3)]
    w,h,n,mask = (info[k] for k in ("width","height","planes","masking"))
    body = props["BODY"]
    pos = body["data_offset"]
    stop = pos+body["size"]
    spans, histogram, opaque = [], [0]*len(palette), 0
    ppm = bytearray(f"P6\n{w} {h}\n255\n".encode())
    pbm = bytearray(f"P4\n{w} {h}\n".encode())
    for y in range(h):
        planes = []
        for p in range(n+(mask==1)):
            start = pos
            try:
                plane,pos = read_plane(data,pos,stop,info["plane_row_bytes"],info["compression"])
            except FormatError as e:
                raise FormatError(f"row {y} plane {p}: {e}") from e
            spans.append(dict(y=y, plane=p, role="opaque" if p==n else "color",
                              start=start, end=pos, decoded_sha256=hashlib.sha256(plane).hexdigest()))
            planes.append(plane)
        bits = bytearray((w+7)//8)
        for x in range(w):
            b, significance = x//8, 128 >> (x%8)
            index = sum(1<<p for p in range(n) if planes[p][b] & significance)
            if index >= len(palette):
                raise FormatError(f"missing CMAP palette index {index} at ({x},{y})")
            histogram[index] += 1
            ppm.extend(palette[index])
            visible = (mask==0 or mask==2 and index!=info["transparent_index"]
                       or mask==1 and bool(planes[n][b] & significance))
            if visible:
                bits[b] |= significance
                opaque += 1
        pbm.extend(bits)
    if pos != stop:
        raise FormatError(f"{stop-pos} trailing BODY byte(s) at {pos}")
    report = dict(schema=1, header=info, chunks=chunks, plane_rows=spans,
                  offset_convention="absolute file offsets, [start,end), zero-based row and plane",
                  mask_convention="PBM 1 (black) = opaque; 0 (white) = transparent",
                  palette=[dict(index=i,rgb=list(c),pixels=histogram[i]) for i,c in enumerate(palette)],
                  opaque_pixels=opaque, transparent_pixels=w*h-opaque)
    return ppm,pbm,report


def export(source, dest):
    if dest.exists():
        raise FormatError(f"output already exists: {dest}")
    with source.open("rb") as stream:
        data = stream.read(MAX_INPUT+1)
    if len(data)>MAX_INPUT:
        raise FormatError(f"input exceeds {MAX_INPUT} bytes")
    ppm,pbm,report = decode(data)
    report["source"] = dict(name=source.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    files = {"color.ppm": ppm, "opaque.pbm": pbm}
    report["outputs"] = {name:hashlib.sha256(content).hexdigest() for name,content in files.items()}
    staging = Path(tempfile.mkdtemp(prefix=".ilbm-", dir=dest.parent))
    try:
        for name,content in files.items():
            (staging/name).write_bytes(content)
        (staging/"provenance.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        os.rename(staging,dest)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path,help="one standalone indexed FORM ILBM")
    parser.add_argument("destination",type=Path,help="a new directory in an existing parent")
    args = parser.parse_args()
    try:
        r = export(args.source,args.destination)
    except (ValueError,OSError) as e:
        print(f"ilbm-plate: {e}",file=sys.stderr)
        return 2
    h = r["header"]
    print(f'{h["width"]}x{h["height"]}, {h["planes"]} color planes, '
          f'{r["opaque_pixels"]} opaque; wrote {args.destination}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
