#!/usr/bin/env python3
"""Reconstruct the displayed stills from one APNG playback cycle."""
import argparse
from dataclasses import dataclass, field
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zlib

from PIL import Image

SIGNATURE = b"\x89PNG\r\n\x1a\n"
DISPOSE = ("NONE", "BACKGROUND", "PREVIOUS")
BLEND = ("SOURCE", "OVER")
COLOR_FIELDS = {b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"pHYs", b"cICP", b"mDCV", b"cLLI"}
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
ADAM7 = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
         (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
MAX_BYTES = 128 * 1024 * 1024
MAX_PIXELS = 32_000_000
MAX_CYCLE_PIXELS = 1_000_000_000
MAX_FRAMES = 10_000


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)))


def chunks(blob):
    require(blob.startswith(SIGNATURE), "expected PNG signature")
    at = len(SIGNATURE)
    while at < len(blob):
        require(len(blob) - at >= 12, f"truncated chunk at {at}")
        n, kind = struct.unpack_from(">I4s", blob, at)
        end = at + 12 + n
        require(end <= len(blob), f"truncated {kind!r} at {at}")
        data = memoryview(blob)[at+8:end-4]
        expected, = struct.unpack_from(">I", blob, end-4)
        require(zlib.crc32(data, zlib.crc32(kind)) == expected, f"CRC mismatch in {kind!r} at {at}")
        yield at, kind, data
        at = end


@dataclass
class Tile:
    seq: int
    width: int
    height: int
    x: int
    y: int
    num: int
    den: int
    disposal: int
    blend: int
    offset: int
    data: list = field(default_factory=list)


@dataclass
class Animation:
    width: int
    height: int
    settings: bytes
    plays: int
    frames: list
    poster: list
    metadata: dict


def validate_metadata(kind, part, model, depth, previous):
    label = kind.decode("ascii")
    require(kind not in previous, f"duplicate {label}")
    if kind not in (b"pHYs", b"PLTE", b"tRNS"):
        require(b"PLTE" not in previous, f"{label} after PLTE")
    if kind == b"PLTE":
        entries, remainder = divmod(len(part), 3)
        require(model not in (0, 4), "PLTE prohibited for grayscale")
        require(b"tRNS" not in previous, "PLTE after tRNS")
        limit = 1 << depth if model == 3 else 256
        require(not remainder and 0 < entries <= limit, "invalid PLTE entry count")
    elif kind == b"tRNS":
        require(model in (0, 2, 3), "tRNS prohibited with an alpha channel")
        if model == 3:
            require(b"PLTE" in previous and 0 < len(part) <= len(previous[b"PLTE"]) // 3,
                    "indexed tRNS requires matching palette entries")
        else:
            channels = 1 if model == 0 else 3
            require(len(part) == channels * 2, "invalid tRNS length")
            require(all(key < 1 << depth for key, in struct.iter_unpack(">H", part)),
                    "tRNS key outside sample range")
    elif kind == b"iCCP":
        validate_profile(bytes(part), model)
    else:
        lengths = {b"gAMA": 4, b"cHRM": 32, b"sRGB": 1, b"pHYs": 9,
                   b"cICP": 4, b"mDCV": 24, b"cLLI": 8}
        require(len(part) == lengths[kind], f"invalid {label} length")
        if kind == b"gAMA":
            require(int.from_bytes(part, "big") > 0, "gAMA must be positive")
        elif kind == b"sRGB":
            require(part[0] < 4, "invalid sRGB rendering intent")
        elif kind == b"pHYs":
            require(part[8] < 2, "invalid pHYs unit")
        elif kind == b"cICP":
            require(part[2] == 0 and part[3] < 2, "invalid cICP matrix or range")


def validate_profile(part, model):
    name, separator, stream = part.partition(b"\0")
    require(separator and 0 < len(name) <= 79 and stream[:1] == b"\0", "invalid iCCP header")
    require(name == name.strip(b" ") and b"  " not in name and
            all(32 <= c <= 126 or 161 <= c <= 255 for c in name), "invalid iCCP profile name")
    # Match Pillow's standard one-MiB ancillary decompression bound.
    decoder = zlib.decompressobj()
    profile = decoder.decompress(stream[1:], 1_048_577)
    require(len(profile) <= 1_048_576 and decoder.eof and not decoder.unused_data,
            "invalid or excessive iCCP compressed profile")
    require(len(profile) >= 132 and profile[36:40] == b"acsp" and
            int.from_bytes(profile[:4], "big") == len(profile), "invalid ICC profile header")
    space = b"GRAY" if model in (0, 4) else b"RGB "
    require(profile[16:20] == space, "ICC color space differs from PNG")
    count = int.from_bytes(profile[128:132], "big")
    end = 132 + count * 12
    require(end <= len(profile), "invalid ICC tag table")
    for _, offset, length in struct.iter_unpack(">4sII", profile[132:end]):
        require(end <= offset and offset + length <= len(profile), "invalid ICC tag bounds")


def parse(blob):
    seq = 0
    frames, poster, metadata = [], [], {}
    header = controls = None
    seen_idat = closed_idat = ended = False
    for at, kind, part in chunks(blob):
        require(not ended, "data after IEND")
        if header is None:
            require(kind == b"IHDR" and len(part) == 13, "first chunk must be 13-byte IHDR")
            width, height, depth, model, compression, filtering, interlace = struct.unpack(">2I5B", part)
            require(0 < width * height <= MAX_PIXELS, "invalid or excessive canvas dimensions")
            require(depth in DEPTHS.get(model, ()), "invalid PNG color type / bit depth")
            require(depth <= 8, "16-bit samples require high-precision decoding; this build supports 1/2/4/8-bit PNG")
            require(not compression and not filtering and interlace <= 1, "unknown PNG encoding")
            header = bytes(part[8:])
            continue
        if seen_idat and kind != b"IDAT":
            closed_idat = True
        if kind == b"acTL":
            require(controls is None and not seen_idat and len(part) == 8, "invalid or misplaced acTL")
            controls = struct.unpack(">II", part)
            count, plays = controls
            require(0 < count <= MAX_FRAMES and count * width * height <= MAX_CYCLE_PIXELS, "invalid or excessive cycle size")
        elif kind == b"fcTL":
            require(controls and len(part) == 26, "invalid or misplaced fcTL")
            require(len(frames) < controls[0], "more frames than declared")
            require(not frames or frames[-1].data, "frame lacks image data")
            tile = Tile(*struct.unpack(">5I2H2B", part), offset=at)
            require(tile.seq == seq, f"expected sequence {seq} at {at}")
            seq += 1
            require(0 < tile.width <= width-tile.x and 0 < tile.height <= height-tile.y, "frame rectangle outside canvas")
            require(tile.disposal < 3 and tile.blend < 2, "invalid blend or disposal operation")
            require(seen_idat or (tile.width, tile.height) == (width, height), "IDAT animation frame must fill canvas")
            frames.append(tile)
        elif kind == b"IDAT":
            require(controls, "static PNG or missing acTL before IDAT")
            require(not closed_idat, "nonconsecutive IDAT")
            seen_idat = True
            (frames[0].data if frames else poster).append(part)
        elif kind == b"fdAT":
            require(seen_idat and frames and len(part) >= 4, "invalid or misplaced fdAT")
            require(len(frames) > 1 or poster, "fdAT in IDAT frame")
            require(struct.unpack_from(">I", part)[0] == seq, f"expected sequence {seq} at {at}")
            seq += 1
            frames[-1].data.append(part[4:])
        elif kind == b"IEND":
            require(not len(part), "invalid IEND")
            ended = True
        elif kind in COLOR_FIELDS or kind in (b"PLTE", b"tRNS"):
            require(not seen_idat, f"{kind!r} after IDAT")
            validate_metadata(kind, part, model, depth, metadata)
            metadata[kind] = bytes(part)
        elif not kind[0] & 32:
            raise Invalid(f"unknown or misplaced critical chunk {kind!r}")
    require(ended and controls and seen_idat, "incomplete APNG")
    require(len(frames) == controls[0] and frames[-1].data, "animation frame count or data mismatch")
    require(model != 3 or b"PLTE" in metadata, "indexed PNG lacks palette")
    return Animation(width, height, header, plays, frames, poster, metadata)


def scanline_bytes(w, h, settings):
    depth, model, _, _, interlace = settings
    total = 0
    for x, y, dx, dy in ADAM7 if interlace else [(0, 0, 1, 1)]:
        columns = (w - x + dx - 1) // dx
        rows = (h - y + dy - 1) // dy
        if columns > 0 and rows > 0:
            total += rows * (1 + (columns * CHANNELS[model] * depth + 7) // 8)
    return total


def decode_tile(anim, width, height, data):
    compressed = b"".join(data)
    expected = scanline_bytes(width, height, anim.settings)
    decoder = zlib.decompressobj()
    # Bound the validator's temporary buffer, including for highly compressible artwork.
    size = 0
    for pos in range(0, len(compressed), 65536):
        pending = compressed[pos:pos+65536]
        while pending:
            size += len(decoder.decompress(pending, min(65536, expected - size + 1)))
            require(size <= expected, "image expands past declared dimensions")
            pending = decoder.unconsumed_tail
    require(decoder.eof and not decoder.unused_data and size == expected, "incomplete or trailing PNG scanline data")
    header = struct.pack(">II", width, height) + anim.settings
    ancillary = b"".join(chunk(kind, value) for kind, value in anim.metadata.items() if kind in (b"PLTE", b"tRNS"))
    png = SIGNATURE + chunk(b"IHDR", header) + ancillary + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    with Image.open(BytesIO(png)) as im:
        depth, model = anim.settings[:2]
        if model == 3:
            require(im.getextrema()[1] < len(anim.metadata[b"PLTE"]) // 3, "pixel index outside palette")
        if model == 0 and depth in (2, 4) and b"tRNS" in anim.metadata:
            key, = struct.unpack(">H", anim.metadata[b"tRNS"])
            im.info["transparency"] = key * 255 // ((1 << depth) - 1)
        return im.convert("RGBA")


def write_still(path, canvas, anim):
    encoded = BytesIO()
    # A grayscale profile remains valid on a grayscale/alpha output.
    still = canvas.convert("LA") if anim.settings[1] in (0, 4) else canvas
    still.save(encoded, format="PNG")
    # IHDR always ends at offset 33. The retained fields describe the entire canvas.
    raw = encoded.getvalue()
    metadata = b"".join(chunk(k, v) for k, v in anim.metadata.items() if k in COLOR_FIELDS)
    raw = raw[:33] + metadata + raw[33:]
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


def export(source, target):
    require(not os.path.lexists(target), f"output already exists: {target}")
    with source.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES, "input exceeds 128 MiB")
    anim = parse(blob)
    if anim.poster:
        decode_tile(anim, anim.width, anim.height, anim.poster)
    canvas = Image.new("RGBA", (anim.width, anim.height))
    cursor = Fraction(0)
    manifest = {"schema": 1, "source": source.name, "source_sha256": sha256(blob).hexdigest(),
                "canvas": [anim.width, anim.height], "input_bit_depth": anim.settings[0],
                "plays": anim.plays, "separate_poster": bool(anim.poster), "frames": []}
    stage = Path(tempfile.mkdtemp(prefix=".reliquary-", dir=target.parent))
    try:
        for index, frame in enumerate(anim.frames):
            tile = decode_tile(anim, frame.width, frame.height, frame.data)
            origin = (frame.x, frame.y)
            box = (*origin, frame.x + frame.width, frame.y + frame.height)
            restore = canvas.crop(box) if frame.disposal == 2 and index else None
            if frame.blend:
                canvas.alpha_composite(tile, dest=origin)
            else:
                canvas.paste(tile, origin)
            name = f"frame-{index+1:05}.png"
            delay = Fraction(frame.num, frame.den or 100)
            manifest["frames"].append({
                "file": name, "sha256": write_still(stage / name, canvas, anim),
                "index": index, "fctl_offset": frame.offset, "sequence": frame.seq,
                "rect_xywh": [frame.x, frame.y, frame.width, frame.height],
                "blend": BLEND[frame.blend], "dispose": DISPOSE[frame.disposal],
                "delay_raw": [frame.num, frame.den], "delay_s": str(delay), "start_s": str(cursor)})
            cursor += delay
            if restore is not None:
                canvas.paste(restore, origin)
            elif frame.disposal:
                canvas.paste((0, 0, 0, 0), box)
        manifest["cycle_s"] = str(cursor)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        require(not os.path.lexists(target), f"output already exists: {target}")
        stage.rename(target)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="animated PNG")
    parser.add_argument("output", type=Path, help="new output directory under an existing parent")
    args = parser.parse_args()
    try:
        manifest = export(args.source, args.output)
    except (OSError, ValueError, struct.error, zlib.error, SyntaxError) as error:
        parser.exit(2, f"reliquary: {error}\n")
    print(f"{len(manifest['frames'])} displayed frames, {manifest['cycle_s']} s per play → {args.output}")


if __name__ == "__main__":
    main()
