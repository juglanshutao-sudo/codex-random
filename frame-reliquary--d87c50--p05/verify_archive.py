#!/usr/bin/env python3
"""Audit one Frame Reliquary export against its APNG using FFmpeg's independent decoder."""
import argparse
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from PIL import Image
import reliquary as fr


def read_limited(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    fr.require(len(data) <= limit, f"{path.name} exceeds audit size limit")
    return data


def match(field, actual, expected):
    # JSON booleans and numbers are distinct types.
    same = type(actual) is type(expected) and actual == expected
    fr.require(same, f"{field}: expected {expected!r}, got {actual!r}")


def audit_rows(blob, manifest):
    """Read the original control bytes, independently of the exporter's timeline."""
    rows = manifest.get("frames")
    fr.require(isinstance(rows, list), "missing frames list")
    elapsed, index, seen_idat = Fraction(), 0, False
    for offset, kind, data in fr.chunks(blob):
        if kind == b"acTL":
            total, plays = struct.unpack(">II", data)
            match("frame count", len(rows), total)
            match("plays", manifest.get("plays"), plays)
        elif kind == b"IDAT":
            seen_idat = True
        elif kind == b"fcTL":
            if index == 0:
                match("separate_poster", manifest.get("separate_poster"), seen_idat)
            seq, w, h, x, y, n, d, disposal, blend = struct.unpack(">5I2H2B", data)
            duration = Fraction(n, d or 100)
            expected = {"file": f"frame-{index+1:05}.png", "index": index, "sequence": seq,
                        "fctl_offset": offset, "rect_xywh": [x, y, w, h],
                        "dispose": ("NONE","BACKGROUND","PREVIOUS")[disposal],
                        "blend": ("SOURCE","OVER")[blend], "delay_raw": [n,d],
                        "start_s": str(elapsed), "delay_s": str(duration)}
            row = rows[index]
            fr.require(isinstance(row, dict), f"frame {index}: expected object")
            for key, value in expected.items():
                match(f"frame {index} {key}", row.get(key), value)
            elapsed += duration
            index += 1
    match("cycle_s", manifest.get("cycle_s"), str(elapsed))
    return rows


def stored_frame(directory, row, anim):
    path = directory / row["file"]
    fr.require(path.is_file() and not path.is_symlink(), f"expected regular file {path.name}")
    raw = read_limited(path, fr.MAX_BYTES + 2_000_000)
    match(path.name + " SHA-256", row.get("sha256"), sha256(raw).hexdigest())
    fields = [(kind, bytes(data)) for _, kind, data in fr.chunks(raw)
              if kind in fr.COLOR_FIELDS or kind in (b"acTL", b"fcTL", b"fdAT")]
    match(path.name + " color/physical metadata", fields,
          [(k,v) for k,v in anim.metadata.items() if k in fr.COLOR_FIELDS])
    with Image.open(BytesIO(raw)) as im:
        match(path.name + " format", im.format, "PNG")
        match(path.name + " canvas", im.size, (anim.width,anim.height))
        match(path.name + " model", im.mode, "LA" if anim.settings[1] in (0,4) else "RGBA")
        return im.convert("RGBA").tobytes()


def compare_frames(blob, directory, rows, anim):
    # Pass an immutable input snapshot and consume only one displayed frame at a time.
    with tempfile.TemporaryDirectory() as scratch, tempfile.TemporaryFile() as diagnostics:
        snapshot = Path(scratch) / "source.apng"
        snapshot.write_bytes(blob)
        command = ["ffmpeg","-nostdin","-v","error","-f","apng","-ignore_loop","1",
                   "-i",str(snapshot),"-vf","setpts=N/TB","-fps_mode","passthrough",
                   "-threads","1","-pix_fmt","rgba","-f","rawvideo","pipe:1"]
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=diagnostics) as decoder:
            try:
                for row in rows:
                    actual = stored_frame(directory, row, anim)
                    expected = decoder.stdout.read(4 * anim.width * anim.height)
                    fr.require(len(expected) == len(actual), f"{row['file']}: FFmpeg returned an incomplete frame")
                    if actual != expected:
                        at = next(i for i,(a,b) in enumerate(zip(actual, expected)) if a != b)
                        y, x = divmod(at // 4, anim.width)
                        channel = "RGBA"[at % 4]
                        raise fr.Invalid(f"{row['file']} at ({x},{y}) {channel}: archive {actual[at]}, FFmpeg {expected[at]}")
                fr.require(not decoder.stdout.read(1), "FFmpeg decoded extra frames")
                if decoder.wait():
                    diagnostics.seek(0)
                    raise fr.Invalid("FFmpeg failed: " + diagnostics.read(2048).decode(errors="replace"))
            finally:
                if decoder.poll() is None:
                    decoder.kill()


def verify(source, directory):
    blob = read_limited(source, fr.MAX_BYTES)
    anim = fr.parse(blob)  # enforce the same supported input and resource bounds
    manifest_path = directory / "manifest.json"
    fr.require(not manifest_path.is_symlink(), "expected regular manifest")
    m = json.loads(read_limited(manifest_path, 16 * 1024 * 1024))
    fr.require(isinstance(m, dict), "manifest must be an object")
    for key, expected in {"schema":1, "source":source.name, "source_sha256":sha256(blob).hexdigest(),
                          "canvas":[anim.width,anim.height], "input_bit_depth":anim.settings[0]}.items():
        match(key, m.get(key), expected)
    rows = audit_rows(blob, m)
    expected_names = {"manifest.json", *(row["file"] for row in rows)}
    fr.require({p.name for p in directory.iterdir()} == expected_names, "missing or unexpected archive member")
    compare_frames(blob, directory, rows, anim)
    return len(rows), len(rows) * anim.width * anim.height, m["cycle_s"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        frames, pixels, seconds = verify(args.source, args.directory)
    except (OSError, ValueError, struct.error, zlib.error, SyntaxError) as error:
        parser.exit(2, f"audit: {error}\n")
    print(f"Verified {frames} frames, {pixels:,} RGBA pixels and {seconds} seconds against source controls and FFmpeg.")
