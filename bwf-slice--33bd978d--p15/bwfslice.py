#!/usr/bin/env python3
"""Sample-exact cue splitting and byte-exact restoration for PCM Broadcast WAVE."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

BLOCK = 1024 * 1024
MAX_FIELD = 8 * BLOCK
MAX_CUES = 65535
MAX_REFERENCE = (1 << 64) - 1
SCHEMA = "bwf-slice/1"
PCM_SUBFORMAT = bytes.fromhex("01000000 0000 1000 8000 00aa00389b71")


class FormatError(ValueError):
    """Unsupported, inconsistent or damaged BWF/package."""


def require(condition, message):
    if not condition:
        raise FormatError(message)


def read_exact(handle, count):
    data = handle.read(count)
    require(len(data) == count, "unexpected end of file")
    return data


def transfer(source, length, target=None, hashes=()):
    while length:
        data = read_exact(source, min(length, BLOCK))
        if target is not None:
            target.write(data)
        for digest in hashes:
            digest.update(data)
        length -= len(data)


def at(source, position, length):
    require(length <= MAX_FIELD, "metadata field exceeds the 8 MiB inspection limit")
    source.seek(position)
    return read_exact(source, length)


def chunks(source, start, stop):
    while start < stop:
        require(stop - start >= 8, "partial RIFF chunk header")
        tag, size = struct.unpack("<4sI", at(source, start, 8))
        body = start + 8
        start = body + size + (size & 1)
        require(start <= stop, "chunk or alignment byte outside RIFF bounds")
        yield tag, body, size


@dataclass
class Recording:
    fmt: bytes
    bext: bytes
    rate: int
    channels: int
    bits: int
    align: int
    data_at: int
    data_size: int
    file_size: int
    reference: int
    markers: dict

    @property
    def frames(self):
        return self.data_size // self.align


def read_recording(source):
    length = source.seek(0, os.SEEK_END)
    tag, size, form = struct.unpack("<4sI4s", at(source, 0, 12))
    require(tag == b"RIFF" and form == b"WAVE", "expected little-endian RIFF/WAVE")
    require(size + 8 == length, "RIFF size disagrees with file length")
    fields, points, labels = {}, {}, {}
    for tag, pos, size in chunks(source, 12, length):
        if tag in (b"fmt ", b"bext", b"data", b"cue "):
            require(tag not in fields, f"duplicate {tag!r} chunk")
            fields[tag] = (pos, size)
        if tag == b"cue ":
            require(size >= 4, "short cue table")
            number, = struct.unpack("<I", at(source, pos, 4))
            require(number <= MAX_CUES and size == 4 + 24 * number, "invalid cue table size/count")
            entries = at(source, pos + 4, size - 4)
            for cid, _, linked, base, block, frame in struct.iter_unpack("<II4sIII", entries):
                require(linked == b"data" and base == block == 0, "cue references a non-flat data layout")
                require(cid not in points, "duplicate cue identifier")
                points[cid] = frame
        if tag == b"LIST" and size >= 4 and at(source, pos, 4) == b"adtl":
            for sub, offset, length2 in chunks(source, pos + 4, pos + size):
                if sub == b"labl":
                    require(4 <= length2 <= 65536, "invalid label size")
                    value = at(source, offset, length2)
                    cid, = struct.unpack_from("<I", value)
                    require(cid not in labels and len(labels) < MAX_CUES, "duplicate or excess labels")
                    labels[cid] = value[4:].partition(b"\0")[0].decode("utf-8", errors="replace")
    require(all(k in fields for k in (b"fmt ", b"bext", b"data")), "missing fmt, bext or data chunk")
    fmt = at(source, *fields[b"fmt "])
    require(len(fmt) >= 16, "short PCM format")
    codec, channels, rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", fmt)
    if codec == 0xfffe:
        require(len(fmt) >= 40, "short WAVEFORMATEXTENSIBLE record")
        extra, valid, mask = struct.unpack_from("<HHI", fmt, 16)
        require(extra >= 22 and len(fmt) == 18 + extra, "invalid format extension size")
        require(fmt[24:40] == PCM_SUBFORMAT, "extended WAVE subformat is not integer PCM")
        require(0 < valid <= bits, "invalid PCM precision for sample container")
        require(mask == 0 or mask.bit_count() == channels, "channel mask disagrees with channel count")
    else:
        require(codec == 1, "expected integer PCM or extensible PCM")
        require(len(fmt) == 16 or (len(fmt) >= 18 and
                struct.unpack_from("<H", fmt, 16)[0] == len(fmt) - 18), "invalid PCM format length")
    require(channels > 0 and rate > 0 and bits in (8, 16, 24, 32), "unsupported PCM dimensions")
    require(align == channels * (bits // 8) and byte_rate == rate * align, "inconsistent PCM frame size/rate")
    bext = at(source, *fields[b"bext"])
    require(len(bext) >= 602, "short bext")
    require(struct.unpack_from("<H", bext, 346)[0] <= 2, "unsupported BWF version")
    reference, = struct.unpack_from("<Q", bext, 338)
    data_at, data_size = fields[b"data"]
    require(data_size and data_size % align == 0, "empty or partial PCM frame")
    frames = data_size // align
    require(all(frame <= frames for frame in points.values()), "cue past end of audio")
    require(labels.keys() <= points.keys(), "label references absent cue")
    markers = {}
    for cid, frame in sorted(points.items(), key=lambda item: (item[1], item[0])):
        markers.setdefault(frame, []).append({"id": cid, "label": labels.get(cid, "")})
    return Recording(fmt, bext, rate, channels, bits, align, data_at, data_size, length, reference, markers)


def intervals(record):
    bounds = sorted({0, record.frames, *record.markers})
    return zip(bounds, bounds[1:])


def packed(tag, data):
    return tag + struct.pack("<I", len(data)) + data + bytes(len(data) % 2)


def header(record, start, end):
    stamp = record.reference + start
    require(stamp <= MAX_REFERENCE, "64-bit TimeReference overflow")
    bext = bytearray(record.bext)
    struct.pack_into("<Q", bext, 338, stamp)
    if end - start < record.frames:
        version, = struct.unpack_from("<H", bext, 346)
        if version >= 1:
            bext[348:412] = bytes(64)  # A derivative does not retain the source's material ID.
        if version == 2:
            bext[412:422] = struct.pack("<5H", *([0x7fff] * 5))  # Whole-reel loudness is inapplicable.
    body = b"WAVE" + packed(b"fmt ", record.fmt) + packed(b"bext", bext)
    size = (end - start) * record.align
    length = len(body) + 8 + size + (size & 1)
    require(length <= 0xffffffff, "slice exceeds RIFF size limit")
    return b"RIFF" + struct.pack("<I", length) + body + b"data" + struct.pack("<I", size)


def part_name(index):
    return f"take-{index:04d}.wav"


def summary(record):
    details = {"frames": record.frames, "rate": record.rate, "channels": record.channels,
            "container_bits": record.bits, "time_reference": str(record.reference),
            "markers": [{"frame": f, "cues": rows} for f, rows in record.markers.items()]}
    if struct.unpack_from("<H", record.fmt)[0] == 0xfffe:
        valid, mask = struct.unpack_from("<HI", record.fmt, 18)
        details.update(valid_bits=valid, channel_mask_hex=f"0x{mask:08x}")
    return details


def split(source_path, out):
    with source_path.open("rb") as source:
        rec = read_recording(source)
        require(rec.markers, "source contains no cue marks")
        # Exclusive mkdir reserves the output. The manifest is the last file published.
        out.mkdir()
        created = []
        def new_file(name):
            path = out / name
            handle = path.open("xb")
            created.append(path)
            return handle
        try:
            pcm_sha, src_sha = hashlib.sha256(), hashlib.sha256()
            rows = []
            source.seek(0)
            with new_file("layout.bin") as layout:
                transfer(source, rec.data_at, layout, (src_sha,))
                for i, (start, end) in enumerate(intervals(rec), 1):
                    digest = hashlib.sha256()
                    count = (end - start) * rec.align
                    name = part_name(i)
                    with new_file(name) as target:
                        target.write(header(rec, start, end))
                        transfer(source, count, target, (digest, pcm_sha, src_sha))
                        target.write(bytes(count % 2))
                    rows.append({"file": name, "start": start, "end": end,
                                 "time_reference": str(rec.reference + start),
                                 "cues": rec.markers.get(start, []), "pcm_sha256": digest.hexdigest()})
                transfer(source, rec.file_size - rec.data_at - rec.data_size, layout, (src_sha,))
            manifest = {"schema": SCHEMA, "source": source_path.name, **summary(rec),
                        "prefix_bytes": rec.data_at, "source_sha256": src_sha.hexdigest(),
                        "pcm_sha256": pcm_sha.hexdigest(), "segments": rows}
            with new_file("manifest.json") as output:
                output.write(json.dumps(manifest, indent=2, ensure_ascii=False).encode() + b"\n")
        except BaseException:
            for path in reversed(created):
                path.unlink(missing_ok=True)
            out.rmdir()
            raise
    return manifest


@contextmanager
def package_file(root, name):
    path = root / name
    require(path.is_file() and not path.is_symlink(), f"missing or linked package file: {name}")
    with path.open("rb") as handle:
        yield handle


class MetadataView:
    """Seekable original RIFF metadata over the saved prefix/suffix, skipping its PCM hole."""
    def __init__(self, layout, prefix, layout_size):
        self.layout = layout
        self.prefix = prefix
        layout.seek(4)
        self.length = struct.unpack("<I", read_exact(layout, 4))[0] + 8
        self.hole = self.length - layout_size
        require(self.hole > 0, "inconsistent original RIFF length in layout")
        self.position = 0

    def seek(self, offset, whence=os.SEEK_SET):
        self.position = self.length + offset if whence == os.SEEK_END else offset
        return self.position

    def read(self, count):
        pos = self.position
        require(pos >= 0 and (pos + count <= self.prefix or pos >= self.prefix + self.hole),
                "metadata overlaps omitted PCM in layout")
        self.layout.seek(pos if pos < self.prefix else pos - self.hole)
        self.position += count
        return self.layout.read(count)


def restore(root, target):
    with package_file(root, "manifest.json") as f:
        m = json.load(f)
    require(isinstance(m, dict) and m.get("schema") == SCHEMA, "unsupported package manifest")
    entries = m.get("segments")
    require(isinstance(entries, list) and 0 < len(entries) <= MAX_CUES + 1, "invalid segment list")
    pcm_sha, total_sha = hashlib.sha256(), hashlib.sha256()
    with package_file(root, "layout.bin") as layout:
        size = layout.seek(0, os.SEEK_END)
        prefix = m.get("prefix_bytes")
        require(type(prefix) is int and 20 <= prefix <= size, "invalid layout prefix")
        view = MetadataView(layout, prefix, size)
        original = read_recording(view)
        require(original.data_at == prefix and original.data_size == view.hole, "original data layout mismatch")
        require(all(m.get(key) == value for key, value in summary(original).items()),
                "source format, time reference or cue sheet disagrees with original metadata")
        bounds = list(intervals(original))
        require(len(bounds) == len(entries), "segment count disagrees with source cues")
        layout.seek(0)
        transfer(layout, prefix, target, (total_sha,))
        for index, ((start, end), row) in enumerate(zip(bounds, entries), 1):
            name = part_name(index)
            require(isinstance(row, dict) and row.get("file") == name, "invalid segment order or filename")
            require((row.get("start"), row.get("end"), row.get("time_reference"), row.get("cues")) ==
                    (start, end, str(original.reference + start), original.markers.get(start, [])),
                    f"{name}: manifest timing or cues disagree with original")
            with package_file(root, name) as part:
                expected = header(original, start, end)
                require(read_exact(part, len(expected)) == expected, f"{name}: derivative BWF metadata mismatch")
                count = (end - start) * original.align
                digest = hashlib.sha256()
                transfer(part, count, target, (digest, pcm_sha, total_sha))
                require(part.read(2) == bytes(count % 2), f"{name}: invalid padding or trailing data")
                require(digest.hexdigest() == row.get("pcm_sha256"), f"{name}: PCM checksum mismatch")
        transfer(layout, size - prefix, target, (total_sha,))
    require(pcm_sha.hexdigest() == m.get("pcm_sha256"), "combined PCM mismatch")
    require(total_sha.hexdigest() == m.get("source_sha256"), "restored source checksum mismatch")
    return {"verified_frames": original.frames, "segments": len(entries), "source_sha256": total_sha.hexdigest()}


def join(root, output):
    if os.path.lexists(output):
        raise FileExistsError(f"destination already exists: {output}")
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".bwf-join-") as staged:
        result = restore(root, staged)
        staged.flush()
        os.link(staged.name, output)  # Atomic no-clobber publication on the same filesystem.
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inspect", help="show format, sample reference and ordered cue labels").add_argument("source", type=Path)
    cut = commands.add_parser("split", help="write cue-delimited BWFs into a new directory")
    cut.add_argument("source", type=Path)
    cut.add_argument("directory", type=Path)
    commands.add_parser("verify", help="reconstruct and check all PCM and source hashes").add_argument("directory", type=Path)
    assemble = commands.add_parser("join", help="restore the original RIFF file into a new file")
    assemble.add_argument("directory", type=Path)
    assemble.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            with args.source.open("rb") as source:
                result = summary(read_recording(source))
        elif args.command == "split":
            m = split(args.source, args.directory)
            result = {"manifest": str(args.directory / "manifest.json"), "segments": len(m["segments"]), "frames": m["frames"]}
        elif args.command == "verify":
            result = restore(args.directory, None)
        else:
            result = join(args.directory, args.output)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(2, f"bwf-slice: {error}\n")


if __name__ == "__main__":
    main()
