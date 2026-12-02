"""Draw an original night harbor, then greedily approximate each scanline with HAM6."""
from pathlib import Path
import math
import struct


def chunk(tag, data):
    return tag + struct.pack(">I", len(data)) + data + bytes(len(data) % 2)


PALETTE = [(1,1,3),(2,2,5),(2,3,6),(3,4,7),(4,5,8),(5,6,9),(6,8,10),
           (9,8,9),(14,11,7),(15,14,10),(15,12,5),(7,5,5),(3,3,4),(1,2,3),(3,5,6),(7,7,6)]
W, H = 193, 104


def target(x, y):
    glow = math.exp(-((x-129)/39)**2 - ((y-47)/19)**2)
    if y < 69:
        k = y/69
        rgb = (1.1+4.6*k+7*glow, 1.0+4.2*k+4*glow, 3.1+4.4*k+glow)
        if y < 40 and (x*19+y*89+x*y*7) % 283 == 9:
            rgb = (9,9,10)
    else:
        wave = math.sin(x*.43 + y*2.8 + math.sin(y*1.8)*2)
        light = math.exp(-((x-130)/(4+(y-69)*.52))**2)
        rgb = (1.8 + light*(4+4*wave), 2.4 + light*(3+2.6*wave), 4+wave*.6+light)
    ridge = 64 - 6*math.sin(x*.039) - 3*math.sin(x*.14)
    if ridge < y < 71 and not 107 < x < 149:
        rgb = (2,3,4)
    if 59 < y < 76 and abs(x-130) < (y-51)*.18:
        rgb = (7,6,6) if x<131 else (3,3,4)
    if 51 <= y <= 59 and abs(x-130) <= 4:
        rgb = (15,13,7) if 52 < y < 58 and x % 4 else (3,3,4)
    if 47 <= y <= 51 and abs(x-130) <= y-46:
        rgb = (2,2,3)
    if y == 75 and 100 < x < 162 or 75 < y < 81 and x in (107,153):
        rgb = (2,2,3)
    return rgb


def save(out):
    body = bytearray()
    for y in range(H):
        row = [bytearray(2*((W+15)//16)) for _ in range(6)]
        prev = PALETTE[0]
        for x in range(W):
            desired = target(x,y)
            choices = list(enumerate(PALETTE))
            for op, ch in ((1,2),(2,0),(3,1)):
                changed = list(prev)
                changed[ch] = max(0,min(15,round(desired[ch])))
                choices.append((op*16+changed[ch],tuple(changed)))
            code, prev = min(choices,key=lambda item: sum((a-b)**2 for a,b in zip(item[1],desired)))
            for p in range(6):
                row[p][x//8] |= ((code >> p)&1) << (7-x%8)
        for plane in row:
            body.extend(bytes([len(plane)-1])+plane)
    bm = struct.pack(">HHhhBBBBHBBhh", W,H,0,0,6,0,1,0,0,1,1,W,H)
    cmap = bytes(v*17 for c in PALETTE for v in c)
    out.write_bytes(chunk(b"FORM", b"ILBM"+chunk(b"BMHD",bm)+chunk(b"CAMG",struct.pack(">I",0x800))+
                          chunk(b"CMAP",cmap)+chunk(b"BODY",bytes(body))))


if __name__ == "__main__":
    save(Path(__file__).with_name("harbor.iff"))
