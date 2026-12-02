"""Create the original 'Lantern Shoal' artwork and the small semantic witness."""
from io import BytesIO
import math
from pathlib import Path
import struct
import zlib
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PACK = struct.pack


def record(label, body):
    return PACK(">I", len(body)) + label + body + PACK(">I", zlib.crc32(label + body))


def image_data(im):
    target = BytesIO()
    im.save(target, format="PNG")
    blob = target.getvalue()
    offset = 8
    data = []
    while offset < len(blob):
        n, kind = struct.unpack_from(">I4s", blob, offset)
        if kind == b"IDAT":
            data.append(blob[offset+8:offset+8+n])
        offset += n+12
    return b"".join(data)


def animation(size, frames, poster=None, plays=2):
    """Write explicit tile controls. Each fdAT stream spans two chunks."""
    pieces = [b"\x89PNG\r\n\x1a\n", record(b"IHDR", PACK(">IIBBBBB", *size, 8, 6, 0, 0, 0)),
              record(b"acTL", PACK(">II", len(frames), plays))]
    if poster is not None:
        pieces.append(record(b"IDAT", image_data(poster)))
    sequence = 0
    for i, (im, x, y, n, d, disposal, blend) in enumerate(frames):
        pieces.append(record(b"fcTL", PACK(">5I2H2B", sequence, *im.size, x, y, n, d, disposal, blend)))
        sequence += 1
        data = image_data(im)
        if i == 0 and poster is None:
            pieces.append(record(b"IDAT", data))
        else:
            cut = len(data)//2
            for part in (data[:cut], data[cut:]):
                pieces.append(record(b"fdAT", PACK(">I", sequence) + part))
                sequence += 1
    return b"".join(pieces) + record(b"IEND", b"")


def witness(poster=False):
    pixel = lambda color: Image.new("RGBA", (1, 1), color)
    red = Image.new("RGBA", (3, 1), "red")
    frames = [(red, 0, 0, 1, 3, 0, 0), (pixel((0, 0, 255, 128)), 1, 0, 1, 0, 2, 1),
              (pixel("lime"), 2, 0, 0, 7, 1, 0), (pixel((0, 0, 0, 0)), 0, 0, 1, 6, 0, 0)]
    return animation(red.size, frames, Image.new("RGBA", red.size, "yellow") if poster else None)


def landscape():
    width, height = 240, 136
    sky = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(sky)
    for y in range(85):
        f = y/84
        draw.line((0,y,width,y), fill=tuple(round(a*(1-f)+b*f) for a,b in zip((26,30,65),(223,135,109)))+(255,))
    for x, y in [(22,16), (42,31), (76,21), (109,18), (148,28), (176,13), (202,35), (228,19)]:
        draw.point((x,y), fill="#e5cfb4")
    draw.ellipse((42,31,62,51), fill="#ffe1ae")
    draw.polygon([(0,79),(24,65),(37,72),(68,58),(84,67),(105,61),(136,82),(169,74),(213,84),(239,75),(239,90),(0,90)], fill="#645a74")
    draw.rectangle((0,85,width,height), fill="#364759")
    for y in range(86, height, 3):
        for j in range(7):
            x = (17*j*j+31*y+j*61)%width
            draw.line((x,y,x+3+(x*y)%11,y),fill="#506575")
    draw.polygon([(98,94),(124,87),(153,83),(174,86),(198,95),(207,99),(109,99)],fill="#283443")
    draw.polygon([(144,85),(148,53),(157,53),(161,85)],fill="#f7d9ac")
    draw.polygon([(153,53),(157,53),(161,85),(156,85)],fill="#b78674")
    draw.rectangle((145,51,159,53),fill="#303847")
    draw.rectangle((148,44,156,50),fill="#ffdd85")
    draw.polygon([(144,44),(152,37),(160,44)],fill="#383747")
    draw.line((152,34,152,38),fill="#383747")
    draw.rectangle((151,77,154,84),fill="#38414e")
    return sky


def lantern():
    sky = landscape()
    frames = [(sky, 0, 0, 2, 3, 0, 0)]
    for tilt in (0, 7, 15, 7):
        beam = Image.new("RGBA", (111, 31))
        draw = ImageDraw.Draw(beam)
        draw.polygon([(110,14),(0,tilt),(0,tilt+13)], fill=(255, 224, 151, 64))
        draw.polygon([(110,14),(0,tilt+5),(0,tilt+8)], fill=(255, 224, 151, 96))
        frames.append((beam, 41, 32, 1, 8, 2, 1))
    reflection = sky.crop((125, 101, 171, 118))
    draw = ImageDraw.Draw(reflection)
    for y, span in [(2,8),(6,13),(11,9),(14,5)]:
        draw.line((24-span,y,24+span,y),fill="#dcb591")
    frames.append((reflection, 125, 101, 1, 5, 1, 0))
    frames.append((sky.crop((125, 101, 171, 118)), 125, 101, 1, 4, 0, 0))
    poster = sky.copy()
    draw = ImageDraw.Draw(poster)
    draw.rectangle((0,117,239,135), fill="#252c3b")
    # Block motif marks the fallback poster in static image viewers.
    for x in range(92, 151, 3):
        y = 125-round(4*math.sin(x/5))
        draw.line((x,y,x+1,y),fill="#edc891")
    return animation(sky.size, frames, poster, plays=0)


if __name__ == "__main__":
    (ROOT / "samples" / "lantern-shoal.apng").write_bytes(lantern())
    (ROOT / "samples" / "operations.apng").write_bytes(witness())
    (ROOT / "samples" / "operations-poster.apng").write_bytes(witness(True))
