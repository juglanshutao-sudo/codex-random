#!/usr/bin/env python3
"""Audit, explain, and render static Amiga HAM6 IFF ILBM images."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib


class FormatError(ValueError):
    """The file is damaged or outside the supported static HAM6 profile."""


OPS = ("palette", "blue", "red", "green")
COMPONENT = (None, 2, 0, 1)
MAX_FILE = 64 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_CHUNKS = 65_536
DYNAMIC = {b"SHAM", b"PCHG", b"CTBL", b"BEAM", b"PLTP", b"CLUT", b"DCOL", b"DEST", b"DRNG", b"CCRT"}


@dataclass(frozen=True)
class Chunk:
    tag: bytes
    start: int
    size: int

    @property
    def end(self):
        return self.start + self.size


class Image:
    def __init__(self, data, palette="file"):
        self.data = data
        if palette not in ("file", "ocs"):
            raise ValueError("unknown palette policy")
        self.palette_policy = palette
        if len(data) > MAX_FILE:
            raise FormatError("file exceeds 64 MiB input limit")
        if len(data) < 12 or data[:4] != b"FORM" or data[8:12] != b"ILBM":
            raise FormatError("expected a standalone FORM ILBM")
        if int.from_bytes(data[4:8], "big") + 8 != len(data):
            raise FormatError("FORM size differs from file length")
        pos = 12
        self.chunks = []
        required = {b"BMHD", b"CMAP", b"CAMG", b"BODY"}
        known = {}
        while pos < len(data):
            if len(self.chunks) >= MAX_CHUNKS:
                raise FormatError("chunk count exceeds 65536")
            if pos + 8 > len(data):
                raise FormatError(f"incomplete chunk header at byte {pos}")
            tag, size = struct.unpack_from(">4sI", data, pos)
            chunk = Chunk(tag, pos + 8, size)
            pos = chunk.end + size % 2
            if pos > len(data):
                raise FormatError(f"{tag!r} data or padding exceeds FORM at byte {chunk.start}")
            if tag == b"CRNG":
                if size != 8:
                    raise FormatError(f"invalid CRNG length at byte {chunk.start - 8}")
                flags = struct.unpack_from(">H", data, chunk.start + 4)[0]
                if flags & 1:
                    raise FormatError(f"active CRNG color cycle outside static HAM6 at byte {chunk.start - 8}")
            if tag in DYNAMIC:
                raise FormatError(f"unsupported rendering extension {tag!r} at byte {chunk.start - 8}")
            if tag in required:
                if tag in known:
                    raise FormatError(f"duplicate {tag!r} at byte {chunk.start - 8}")
                if b"BODY" in known:
                    raise FormatError(f"required property {tag!r} follows BODY")
                known[tag] = chunk
            self.chunks.append(chunk)
        missing = sorted(required - known.keys())
        if missing:
            raise FormatError(f"missing required chunk(s) {missing!r}")
        bm, camg, self.cmap, self.body = (known[k] for k in (b"BMHD", b"CAMG", b"CMAP", b"BODY"))
        if bm.size != 20 or camg.size != 4:
            raise FormatError("expected 20-byte BMHD and 4-byte CAMG")
        (self.width, self.height, self.x, self.y, depth, self.masking, self.compression, _,
         self.transparent, self.x_aspect, self.y_aspect, _, _) = struct.unpack_from(">HHhhBBBBHBBhh", data, bm.start)
        self.mode = struct.unpack_from(">I", data, camg.start)[0]
        if depth != 6 or not self.mode & 0x0800 or self.mode & 0x0080:
            raise FormatError(f"expected HAM6 (planes={depth}, CAMG=0x{self.mode:08x})")
        if not self.width or not self.height or self.width * self.height > MAX_PIXELS:
            raise FormatError("empty image or 16 megapixel pixel limit exceeded")
        if self.masking not in (0, 1) or self.compression not in (0, 1):
            raise FormatError(f"unsupported masking={self.masking} or compression={self.compression}")
        if not 3 <= self.cmap.size <= 768 or self.cmap.size % 3:
            raise FormatError("CMAP must contain 1–256 RGB triples")
        self.colors = [tuple(data[i:i+3]) for i in range(self.cmap.start, self.cmap.end, 3)]
        if palette == "ocs":
            self.colors = [tuple((v >> 4) * 17 for v in rgb) for rgb in self.colors]
        self.row_bytes = 2 * ((self.width + 15) // 16)

    def _plane(self, pos, where, mapping):
        size, limit, data = self.row_bytes, self.body.end, self.data
        if not self.compression:
            if pos + size > limit:
                raise FormatError(f"{where}: short raw plane at byte {pos}")
            sources = [(None, offset) for offset in range(pos, pos + size)] if mapping else None
            return data[pos:pos+size], sources, pos + size
        row = bytearray()
        sources = [] if mapping else None
        while len(row) < size:
            packet = pos
            if pos >= limit:
                raise FormatError(f"{where}: missing ByteRun1 control at byte {pos}")
            control = data[pos]
            pos += 1
            if control == 128:
                continue
            literal = control < 128
            count = control + 1 if literal else 257 - control
            consumed = count if literal else 1
            if len(row) + count > size:
                raise FormatError(f"{where}: ByteRun1 packet at byte {packet} crosses plane-row boundary")
            if pos + consumed > limit:
                raise FormatError(f"{where}: truncated ByteRun1 packet at byte {packet}")
            if literal:
                row.extend(data[pos:pos+count])
            else:
                row.extend(bytes([data[pos]]) * count)
            if mapping:
                sources.extend((packet, pos + i if literal else pos) for i in range(count))
            pos += consumed
        return row, sources, pos

    def rows(self, trace_y=None):
        pos = self.body.start
        for y in range(self.height):
            planes, maps = [], []
            for index in range(6 + self.masking):
                data, sources, pos = self._plane(pos, f"row {y} plane {index}", trace_y == y)
                planes.append(data)
                maps.append(sources)
            yield y, planes, maps
        # The BODY contains exactly the encoded rows. A final run of no-ops
        # emits no pixels and is legal with ByteRun1.
        if pos != self.body.end and not (self.compression and all(v == 128 for v in self.data[pos:self.body.end])):
            raise FormatError(f"unconsumed BODY data at byte {pos}")

    @staticmethod
    def bits(maps, x):
        bit = 7 - (x & 7)
        return [dict(plane=p, packet_offset=m[x//8][0], data_offset=m[x//8][1], bit=bit)
                for p, m in enumerate(maps)]

    def origin(self, channel, x, y, code, maps):
        name = "RGB"[channel]
        if x is None:
            return dict(kind="row-start", register=0, cmap_offset=self.cmap.start+channel, channel=name, y=y)
        info = dict(kind=OPS[code >> 4], channel=name, x=x, y=y, code=code,
                    planes=self.bits(maps[:6], x))
        if code < 16:
            info.update(register=code, cmap_offset=self.cmap.start + 3*code + channel)
        return info

    def decode(self, point=None, sink=None):
        if point and not (0 <= point[0] < self.width and 0 <= point[1] < self.height):
            raise FormatError(f"coordinate {point} outside {self.width}x{self.height}")
        rgb_hash, rgba_hash = sha256(), sha256()
        histogram = [0] * 4
        transparent_pixels = 0
        trace = None
        for y, planes, maps in self.rows(point[1] if point else None):
            watch = bool(point and point[1] == y)
            color = list(self.colors[0])
            writers = [(None, 0)] * 3
            rgba = bytearray()
            for x in range(self.width):
                byte, shift = x // 8, 7 - x % 8
                code = sum(((planes[p][byte] >> shift) & 1) << p for p in range(6))
                op, value = divmod(code, 16)
                histogram[op] += 1
                if watch and trace is not None:
                    # A write ends the preceding channel's provenance, even
                    # when both writes encode the same display value.
                    overwritten = range(3) if op == 0 else (COMPONENT[op],)
                    for channel in overwritten:
                        end = trace["holds_through"]
                        name = "RGB"[channel]
                        if end[name] == self.width - 1:
                            end[name] = x - 1
                if op == 0:
                    if value >= len(self.colors):
                        raise FormatError(f"row {y} x {x}: absent CMAP register {value}")
                    color[:] = self.colors[value]
                    if watch:
                        writers = [(x, code)] * 3
                else:
                    channel = COMPONENT[op]
                    color[channel] = 17 * value
                    if watch:
                        writers[channel] = (x, code)
                visible = not self.masking or ((planes[6][byte] >> shift) & 1)
                transparent_pixels += not visible
                rgba.extend(color)
                rgba.append(255 if visible else 0)
                if watch and x == point[0]:
                    trace = dict(x=x, y=y, code=code, op=OPS[op], nibble=value,
                                 rgba=[*color, rgba[-1]], plane_bits=self.bits(maps, x),
                                 holds_through=dict.fromkeys("RGB", self.width-1),
                                 sources={ch: self.origin(i, writers[i][0], y, writers[i][1], maps)
                                          for i, ch in enumerate("RGB")})
            rgba_hash.update(rgba)
            rgb = bytearray(3 * self.width)
            for channel in range(3):
                rgb[channel::3] = rgba[channel::4]
            rgb_hash.update(rgb)
            if sink:
                sink(rgba)
        return dict(width=self.width, height=self.height, camg=f"0x{self.mode:08x}", planes=6,
                    plane_row_bytes=self.row_bytes, masking=self.masking, compression=self.compression,
                    palette_policy=self.palette_policy, aspect=[self.x_aspect,self.y_aspect],
                    palette_entries=len(self.colors), operations=dict(zip(OPS, histogram)),
                    transparent_pixels=transparent_pixels, source_sha256=sha256(self.data).hexdigest(),
                    rgb_sha256=rgb_hash.hexdigest(), rgba_sha256=rgba_hash.hexdigest(),
                    chunks=[dict(id=c.tag.decode("ascii","backslashreplace"), offset=c.start-8, size=c.size)
                            for c in self.chunks], pixel=trace)


def png_chunk(file, tag, data):
    file.write(struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data)))


def export_png(image, dest):
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as stage:
        temp = Path(stage.name)
    try:
        with temp.open("wb") as out:
            out.write(b"\x89PNG\r\n\x1a\n")
            png_chunk(out, b"IHDR", struct.pack(">IIBBBBB", image.width, image.height, 8, 6, 0, 0, 0))
            stream = zlib.compressobj()
            def add_row(rgba):
                data = stream.compress(b"\0" + rgba)
                if data:
                    png_chunk(out, b"IDAT", data)
            report = image.decode(sink=add_row)
            png_chunk(out, b"IDAT", stream.flush())
            png_chunk(out, b"IEND", b"")
        os.replace(temp, dest)
        return report
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("inspect", "trace", "export"):
        item = sub.add_parser(cmd)
        item.add_argument("input", type=Path)
        item.add_argument("--palette", choices=("file","ocs"), default="file")
        if cmd == "trace":
            item.add_argument("x", type=int)
            item.add_argument("y", type=int)
        elif cmd == "export":
            item.add_argument("png", type=Path)
    opt = parser.parse_args(argv)
    try:
        with opt.input.open("rb") as src:
            data = src.read(MAX_FILE+1)
        image = Image(data, opt.palette)
        if opt.command == "export":
            if opt.png.exists() and opt.input.samefile(opt.png):
                raise FormatError("output path resolves to input")
            report = export_png(image,opt.png)
            result = dict(path=str(opt.png), width=image.width, height=image.height,
                          rgba_sha256=report["rgba_sha256"])
        elif opt.command == "trace":
            result = image.decode((opt.x,opt.y))["pixel"]
        else:
            result = image.decode()
            del result["pixel"]
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError) as err:
        print(f"ham-lantern: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
