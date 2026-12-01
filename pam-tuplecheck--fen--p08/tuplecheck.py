#!/usr/bin/env python3
"""Inspect or split concatenated Netpbm P7 images without changing their bytes."""
import argparse
from array import array
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

LINE_LIMIT = 65536
HEADER_LIMIT = 1 << 20
CHUNK = 65536
LIMITS = {"WIDTH": 2**63 - 1, "HEIGHT": 2**63 - 1, "DEPTH": 65535, "MAXVAL": 65535}


class PamError(ValueError):
    def __init__(self, frame, offset, reason):
        super().__init__(f"frame {frame}, byte {offset}: {reason}")


def header(stream, frame, start):
    magic = stream.readline(5)
    if not magic:
        if frame == 1:
            raise PamError(frame, start, "empty stream")
        return None
    if magic not in (b"P7\n", b"P7\r\n"):
        raise PamError(frame, start, "expected P7 header")
    raw = bytearray(magic)
    values = {}
    types = []
    while True:
        offset = start + len(raw)
        line = stream.readline(LINE_LIMIT + 1)
        if len(line) > LINE_LIMIT or len(raw) + len(line) > HEADER_LIMIT:
            raise PamError(frame, offset, "header exceeds supported size")
        if not line.endswith(b"\n"):
            raise PamError(frame, offset + len(line), "unexpected end of header")
        if not line.isascii():
            raise PamError(frame, offset, "expected ASCII header")
        raw.extend(line)
        if line.startswith(b"#") or not line.strip():
            continue
        parts = line.strip().split(None, 1)
        key = parts[0].decode("ascii")
        value = parts[1] if len(parts) == 2 else b""
        if key == "ENDHDR" and not value:
            missing = LIMITS.keys() - values.keys()
            if missing:
                raise PamError(frame, offset, "missing " + ", ".join(sorted(missing)))
            return bytes(raw), values, " ".join(types)
        if key == "TUPLTYPE" and value:
            types.append(value.decode("ascii"))
            continue
        if key not in LIMITS:
            raise PamError(frame, offset, f"invalid header field {key!r}")
        if key in values:
            raise PamError(frame, offset, f"duplicate {key}")
        digits = value.lstrip(b"0")
        if not value.isdigit() or not digits or len(digits) > len(str(LIMITS[key])):
            raise PamError(frame, offset, f"expected {key} in 1..{LIMITS[key]}")
        number = int(digits)
        if number > LIMITS[key]:
            raise PamError(frame, offset, f"expected {key} in 1..{LIMITS[key]}")
        values[key] = number


def read_block(stream, size):
    """Support streams and pipes that return a short positive read."""
    data = stream.read(size)
    if len(data) == size or not data:
        return data
    result = bytearray(data)
    while len(result) < size:
        part = stream.read(size - len(result))
        if not part:
            break
        result.extend(part)
    return bytes(result)


def frames(stream, output=None):
    start = 0
    frame = 1
    while info := header(stream, frame, start):
        raw, values, tuple_type = info
        width, height, depth, maximum = (values[k] for k in ("WIDTH", "HEIGHT", "DEPTH", "MAXVAL"))
        sample_size = 1 if maximum < 256 else 2
        raster_start = start + len(raw)
        size = width * height * depth * sample_size
        end = raster_start + size
        lows, highs = [maximum] * depth, [0] * depth
        digest = hashlib.sha256(raw)
        name = f"frame-{frame:06}.pam"
        target = (output / name).open("xb") if output is not None else nullcontext()
        with target as writer:
            if writer:
                writer.write(raw)
            pos = raster_start
            while pos < end:
                requested = min(CHUNK, end - pos)
                block = read_block(stream, requested)
                if len(block) != requested:
                    raise PamError(frame, pos + len(block), f"short raster, expected end at byte {end}")
                if writer:
                    writer.write(block)
                digest.update(block)
                if sample_size == 1:
                    samples = block
                else:
                    samples = array("H")
                    samples.frombytes(block)
                    if sys.byteorder == "little":
                        samples.byteswap()
                base = (pos - raster_start) // sample_size
                if max(samples) > maximum:
                    i = next(i for i, value in enumerate(samples) if value > maximum)
                    plane = (base + i) % depth
                    y, x = divmod((base + i) // depth, width)
                    raise PamError(frame, pos + i * sample_size,
                                   f"sample {samples[i]} exceeds MAXVAL {maximum} at ({x},{y}), plane {plane}")
                for first in range(min(depth, len(samples))):
                    plane = (base + first) % depth
                    group = samples[first::depth]
                    lows[plane] = min(lows[plane], min(group))
                    highs[plane] = max(highs[plane], max(group))
                pos += len(block)
        row = dict(frame=frame, start=start, raster_start=raster_start, end=end, width=width,
                   height=height, depth=depth, maxval=maximum, tuple_type=tuple_type,
                   bytes_per_sample=sample_size, minimum=lows, maximum=highs, sha256=digest.hexdigest())
        if output is not None:
            row["file"] = name
        yield row
        start, frame = end, frame + 1


def report(stream, rows, *, live=False):
    for row in rows:
        print(json.dumps(row, separators=(",", ":")), file=stream, flush=live)


def split(stream, destination):
    if os.path.lexists(destination):
        raise FileExistsError(f"choose a new output directory: {destination}")
    stage = Path(tempfile.mkdtemp(prefix=".tuplecheck-", dir=destination.parent))
    try:
        with (stage / "manifest.jsonl").open("x", encoding="utf-8") as manifest:
            report(manifest, frames(stream, stage))
        stage.rename(destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    inspect = commands.add_parser("inspect", help="write one JSON record per complete frame")
    inspect.add_argument("input", help="PAM file or - for standard input")
    extract = commands.add_parser("split", help="write validated frames and manifest.jsonl")
    extract.add_argument("input", help="PAM file or - for standard input")
    extract.add_argument("directory", type=Path, help="new directory inside an existing parent")
    args = parser.parse_args()
    try:
        source = nullcontext(sys.stdin.buffer) if args.input == "-" else open(args.input, "rb")
        with source as stream:
            if args.action == "split":
                split(stream, args.directory)
            else:
                report(sys.stdout, frames(stream), live=True)
    except (OSError, PamError) as error:
        parser.exit(2, f"tuplecheck: {error}\n")


if __name__ == "__main__":
    main()
