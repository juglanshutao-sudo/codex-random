"""Construct the demonstration brush and two byte-exact calibration rasters."""
from pathlib import Path
from struct import pack

PALETTE = bytes.fromhex("162442 497693 497693 efb479")
ROWS = ((0,1,2,3)*4+(1,), (3,2,1,0)*4+(2,))
ALPHA = ((1,)*8+(0,)*8+(1,), (0,)*8+(1,)*8+(0,))


def chunk(tag, data):
    return tag + pack(">I", len(data)) + data + bytes(len(data) % 2)


def form(*chunks):
    return chunk(b"FORM", b"ILBM" + b"".join(chunks))


def make(body, width=17, height=2, depth=2, mask=1, compression=0,
         transparent=2, palette=PALETTE, mode=0, extra=b""):
    header = pack(">HHhhBBBBHBBhh", width,height,0,0,depth,mask,compression,0,
                  transparent,1,1,width,height)
    camg = b"" if mode is None else chunk(b"CAMG", pack(">I", mode))
    return form(chunk(b"BMHD",header), chunk(b"CMAP",palette),
                chunk(b"ANNO",b"probe"), camg, extra, chunk(b"BODY",body))


def calibration(mask=1, compression=0):
    # Independently calculated whole-plane rows. Unused bits carry nonzero data.
    rows = [["5555ffff","33337fff","ff0080ff"],["aaaa7fff","ccccffff","00ff7fff"]]
    stream = bytearray()
    for row in rows:
        for item in row[:2+(mask==1)]:
            data=bytes.fromhex(item)
            stream.extend(b"\x80\x03"+data if compression else data)
    return make(bytes(stream),mask=mask,compression=compression)


def lighthouse():
    palette = bytes.fromhex("10213d 1d4263 366d83 6fa1a4 f1bd77 f7d7a7 c86452 273349")
    width,height=81,46
    stream=bytearray()
    for y in range(height):
        indices=[]
        mask=[]
        for x in range(width):
            opaque=((x-40)/39)**2+((y-22)/21)**2 < 1
            color=1 if y<25 else 2
            if y<22 and (x*19+y*29)%157==1: color=5
            if (x-23)**2+(y-13)**2<=32: color=4
            if y>=28 and (x+4*y)%19<4 and y%3==0: color=3
            if y>=35-abs(x-52)//5: color=7
            if 15<=y<=33 and abs(x-52)<=3+(y-15)//8: color=6 if (y//4)%2 else 5
            if 11<=y<=14 and abs(x-52)<=3: color=4
            if 8<=y<=11 and abs(x-52)<=y-8: color=7
            if 14<=y<=15 and abs(x-52)<=5: color=7
            indices.append(color)
            mask.append(opaque)
        for bits in [[(c>>p)&1 for c in indices] for p in range(3)]+[mask]:
            bits.extend([0]*((-width)%16))
            plane=int("".join(str(int(b)) for b in bits),2).to_bytes(len(bits)//8,"big")
            if len(set(plane))==1:
                stream.extend((257-len(plane),plane[0]))
            else:
                stream.append(len(plane)-1)
                stream.extend(plane)
    return make(bytes(stream),width,height,depth=3,mask=1,compression=1,palette=palette)


if __name__ == "__main__":
    here=Path(__file__).resolve().parent
    for name, data in (("calibration-mask.ilbm",calibration()),
                       ("calibration-index.ilbm",calibration(2,1)),
                       ("headland-brush.ilbm",lighthouse())):
        (here/name).write_bytes(data)
