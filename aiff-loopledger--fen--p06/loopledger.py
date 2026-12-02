#!/usr/bin/env python3
"""Inspect an AIFF sampler instrument, extract a region, or audition its loop."""
import argparse
import hashlib
import json
import os
from fractions import Fraction
from pathlib import Path
import struct
import sys
import tempfile
import wave


class FormatError(ValueError):
    pass


def read_exact(stream, count, context):
    raw = stream.read(count)
    if len(raw) != count:
        raise FormatError(f"truncated {context}")
    return raw


def scan_chunks(stream):
    length = stream.seek(0, os.SEEK_END)
    stream.seek(0)
    tag, size, kind = struct.unpack(">4sI4s", read_exact(stream, 12, "FORM header"))
    if tag != b"FORM" or kind != b"AIFF":
        raise FormatError("expected uncompressed FORM AIFF")
    if size + 8 != length:
        raise FormatError("FORM size differs from file length")
    chunks = {}
    while stream.tell() < length:
        tag, size = struct.unpack(">4sI", read_exact(stream, 8, "chunk header"))
        start = stream.tell()
        next_pos = start + size + size % 2
        if next_pos > length:
            raise FormatError(f"chunk {tag!r} crosses FORM boundary")
        if tag in (b"COMM", b"SSND", b"MARK", b"INST"):
            if tag in chunks:
                raise FormatError(f"duplicate {tag.decode()} chunk")
            chunks[tag] = (start, size)
        stream.seek(next_pos)
    return chunks


def sample_rate(raw):
    exponent, significand = struct.unpack(">HQ", raw)
    if not 0 < exponent < 0x7fff or significand < 1 << 63:
        raise FormatError("invalid positive normalized COMM sample rate")
    rate = Fraction(significand) * Fraction(2) ** (exponent - 16383 - 63)
    if not 1 <= rate <= 0xffffffff:
        raise FormatError("COMM rate outside supported range")
    return rate


def read_markers(stream, chunk, frames):
    if chunk is None:
        return {}
    start, size = chunk
    stream.seek(start)
    end = start + size

    def field(n):
        if stream.tell() + n > end:
            raise FormatError("truncated MARK record")
        return read_exact(stream, n, "MARK record")

    count, = struct.unpack(">H", field(2))
    markers = {}
    for _ in range(count):
        number, position, name_length = struct.unpack(">hIB", field(7))
        name = field(name_length)
        field((name_length + 1) % 2)
        if number <= 0 or number in markers:
            raise FormatError(f"nonpositive or duplicate MARK id {number}")
        if position > frames:
            raise FormatError(f"MARK {number} frame {position} exceeds COMM length {frames}")
        markers[number] = {"id": number, "frame": position, "name": name.decode("mac_roman")}
    if stream.tell() != end:
        raise FormatError("trailing data inside MARK")
    return markers


def resolve_loop(raw, markers, role):
    mode, begin, end = struct.unpack(">3h", raw)
    if mode == 0:
        return {"mode": "off"}
    if mode not in (1, 2):
        raise FormatError(f"{role}: unknown loop mode {mode}")
    for mid in (begin, end):
        if mid not in markers:
            raise FormatError(f"{role}: missing MARK id {mid}")
    a, b = markers[begin]["frame"], markers[end]["frame"]
    if a >= b:
        raise FormatError(f"{role}: empty or reversed interval [{a}, {b})")
    return {"mode": "forward" if mode == 1 else "alternating",
            "begin_id": begin, "end_id": end, "start": a, "end": b, "frames": b-a}


def instrument_warnings(instrument):
    if instrument is None:
        return []
    warnings = []
    for field, lower, upper in (
        ("base_note", 0, 127), ("detune_cents", -50, 50),
        ("low_note", 0, 127), ("high_note", 0, 127),
        ("low_velocity", 1, 127), ("high_velocity", 1, 127),
    ):
        value = instrument[field]
        if not lower <= value <= upper:
            warnings.append({"field": field, "value": value,
                             "message": f"INST {field} must be in [{lower}, {upper}]"})
    for low, high in (("low_note", "high_note"), ("low_velocity", "high_velocity")):
        if instrument[low] > instrument[high]:
            warnings.append({"field": low, "value": instrument[low],
                             "message": f"INST {low} exceeds {high} ({instrument[high]})"})
    return warnings


def inspect(stream):
    chunks = scan_chunks(stream)
    if b"COMM" not in chunks or chunks[b"COMM"][1] != 18:
        raise FormatError("expected one 18-byte COMM chunk")
    stream.seek(chunks[b"COMM"][0])
    channels, frames, bits = struct.unpack(">hIh", read_exact(stream, 8, "COMM"))
    rate = sample_rate(read_exact(stream, 10, "COMM rate"))
    if channels not in (1, 2) or bits not in (8, 16, 24, 32):
        raise FormatError("supported PCM: mono/stereo, 8/16/24/32 bits")
    offset = block_size = 0
    pcm_at = None
    if b"SSND" in chunks:
        start, size = chunks[b"SSND"]
        stream.seek(start)
        if size < 8:
            raise FormatError("missing SSND descriptor")
        offset, block_size = struct.unpack(">II", read_exact(stream, 8, "SSND"))
        pcm_at = start + 8 + offset
        if 8 + offset + frames * channels * (bits//8) > size:
            raise FormatError("declared PCM extends beyond SSND")
    elif frames:
        raise FormatError("missing SSND for nonempty COMM")
    markers = read_markers(stream, chunks.get(b"MARK"), frames)
    loops, instrument = {}, None
    if b"INST" in chunks:
        start, size = chunks[b"INST"]
        if size != 20:
            raise FormatError("INST must have 20 bytes")
        stream.seek(start)
        raw = read_exact(stream, size, "INST")
        keys = ("base_note", "detune_cents", "low_note", "high_note", "low_velocity", "high_velocity", "gain_db")
        instrument = dict(zip(keys, struct.unpack(">6bh", raw[:8])))
        loops = {role: resolve_loop(part, markers, role) for role, part in
                 (("sustain", raw[8:14]), ("release", raw[14:20]))}
    return {"format": "AIFF", "channels": channels, "bits": bits, "frames": frames, "rate_hz": str(rate),
            "pcm_byte_offset": pcm_at, "ssnd_offset": offset, "ssnd_block_size": block_size,
            "markers": list(markers.values()), "instrument": instrument, "loops": loops,
            "warnings": instrument_warnings(instrument)}


def blocks(stream, info, start, end, backward=False):
    width = info["bits"] // 8
    stride = width * info["channels"]
    while end > start:
        count = min(end-start, 16384)
        first = end - count if backward else start
        stream.seek(info["pcm_byte_offset"] + first * stride)
        raw = read_exact(stream, count * stride, "PCM sample frames")
        if backward:
            raw = b"".join(raw[i:i+stride] for i in range(len(raw)-stride, -1, -stride))
            end -= count
        else:
            start += count
        if width == 1:
            yield raw.translate(BIAS_8)
        else:
            out = bytearray(len(raw))
            for i in range(width):
                out[i::width] = raw[width-i-1::width]
            yield out


BIAS_8 = bytes(i ^ 128 for i in range(256))


def render(stream, info, role, output, cycles, play):
    loop = info["loops"].get(role, {})
    if loop.get("mode", "off") == "off":
        raise FormatError(f"no active {role} loop")
    rate = Fraction(info["rate_hz"])
    if rate.denominator != 1:
        raise FormatError(f"WAV needs an integer sample rate (source is {rate} Hz)")
    if cycles < 1:
        raise FormatError("cycles must be a positive integer")
    if os.path.lexists(output):
        raise FormatError(f"destination already exists: {output}")
    a, b = loop["start"], loop["end"]
    bounce = play and loop["mode"] == "alternating"
    frames = cycles * (b-a + (max(0, b-a-2) if bounce else 0))
    channels, width = info["channels"], info["bits"]//8
    size = frames * channels * width
    if size + size%2 + 36 > 0xffffffff or rate * channels * width > 0xffffffff:
        raise FormatError("output exceeds RIFF/WAV integer fields")
    expected = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".loopledger-", delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        with wave.open(str(temp_path), "wb") as dest:
            dest.setparams((channels, width, int(rate), frames, "NONE", "not compressed"))
            for _ in range(cycles):
                ranges = [(a, b, False)]
                if bounce and b-a > 2:
                    ranges.append((a+1, b-1, True))
                for start, end, backward in ranges:
                    for block in blocks(stream, info, start, end, backward):
                        dest.writeframesraw(block)
                        expected.update(block)
        if size % 2:
            with temp_path.open("r+b") as out:
                out.seek(0, os.SEEK_END)
                out.write(b"\0")
                out.seek(4)
                out.write(struct.pack("<I", 36 + size + 1))
        actual = hashlib.sha256()
        with wave.open(str(temp_path), "rb") as result:
            if (result.getnframes(), result.getframerate(), result.getnchannels(), result.getsampwidth()) != (frames, int(rate), channels, width):
                raise FormatError("reopened WAV header differs from planned output")
            while chunk := result.readframes(16384):
                actual.update(chunk)
        if expected.digest() != actual.digest():
            raise FormatError("reopened WAV PCM differs from rendered bytes")
        os.link(temp_path, output)
    finally:
        temp_path.unlink(missing_ok=True)
    return {"file": output.name, "frames": frames, "role": role, "cycles": cycles,
            "pcm_sha256": actual.hexdigest(), "start": a, "end": b, "warnings": info["warnings"]}


def catalog(root, target):
    """Walk patch files without loading their PCM and retain individual failures."""
    if not root.is_dir():
        raise FormatError(f"catalog needs a directory: {root}")
    rows = []
    scan_errors = []

    def record_scan_error(error):
        relative = os.path.relpath(error.filename, root)
        scan_errors.append({"directory": relative, "error": error.strerror})

    for directory, dirs, names in os.walk(root, onerror=record_scan_error):
        dirs.sort()
        for name in sorted(names):
            path = Path(directory, name)
            if path.suffix.lower() not in {".aiff", ".aif", ".aifc"} or path.is_symlink():
                continue
            row = {"path": path.relative_to(root).as_posix()}
            rows.append(row)
            try:
                if not path.is_file():
                    raise FormatError("expected a regular file")
                with path.open("rb") as src:
                    info = inspect(src)
            except (ValueError, OSError) as err:
                row.update(status="error", error=str(err))
                continue
            active = {role: loop for role, loop in info["loops"].items() if loop["mode"] != "off"}
            playback = []
            if target == "trinity-pbs":
                if "release" in active:
                    playback.append({"role": "release", "effect": "release loop ignored"})
                if active.get("sustain", {}).get("mode") == "alternating":
                    playback.append({"role": "sustain", "effect": "alternating loop played forward"})
            row.update(status="review" if info["warnings"] or playback else "ok",
                       active_loops=active, instrument=info["instrument"],
                       warnings=info["warnings"], playback_differences=playback)
    rows.sort(key=lambda row: row["path"])
    totals = {status: sum(row["status"] == status for row in rows)
              for status in ("ok", "review", "error")}
    return {"format": "loopledger.catalog.v1", "target": target, "files": len(rows),
            "totals": totals, "scan_errors": scan_errors, "entries": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action, help_text in (("inspect", "print instrument, markers and resolved ranges as JSON"),
                              ("extract", "write the source region once in its original order"),
                              ("audition", "write repeated cycles in the instrument's playback order")):
        cmd = sub.add_parser(action, help=help_text)
        cmd.add_argument("source", type=Path)
        if action != "inspect":
            cmd.add_argument("role", choices=["sustain", "release"])
            cmd.add_argument("output", type=Path, help="new WAV file")
        if action == "audition":
            cmd.add_argument("--cycles", type=int, default=3)
    cat = sub.add_parser("catalog", help="audit an entire patch library and report unreadable files")
    cat.add_argument("directory", type=Path)
    cat.add_argument("--target", choices=["source", "trinity-pbs"], default="source",
                     help="include documented Korg Trinity PBS loop playback differences")
    args = parser.parse_args(argv)
    try:
        if args.command == "catalog":
            result = catalog(args.directory, args.target)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return int(bool(result["totals"]["review"] or result["totals"]["error"] or result["scan_errors"]))
        with args.source.open("rb") as src:
            info = inspect(src)
            result = info if args.command == "inspect" else render(
                src, info, args.role, args.output, getattr(args, "cycles", 1), args.command == "audition")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, wave.Error) as err:
        parser.exit(2, f"loopledger: {err}\n")


if __name__ == "__main__":
    sys.exit(main())
