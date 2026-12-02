#!/usr/bin/env python3
"""Inspect and reconcile RIFF/WAVE cue sheets on an immutable source copy."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import mmap
import os
from pathlib import Path
import struct
import sys
import tempfile

HEADER = struct.Struct("<4sI")
POINT = struct.Struct("<II4sIII")
U32 = struct.Struct("<I")
UINT_MAX = (1 << 32) - 1
MAX_CUES = 20000
MAX_CHUNKS = 100000
MAX_LABEL = 65536
MAX_TEXT = 8 * 1024 * 1024
MAX_SHEET = 64 * 1024 * 1024
SCHEMA = "runfold.cues/1"
RECEIPT = "runfold.receipt/1"


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


@dataclass(frozen=True)
class Chunk:
    tag: bytes
    start: int
    size: int

    @property
    def body(self):
        return self.start + 8

    @property
    def end(self):
        return self.body + self.size + (self.size & 1)


def scan(buf, start, end, budget):
    out = []
    while start < end:
        require(start + 8 <= end, f"truncated chunk header at byte {start}")
        tag, size = HEADER.unpack_from(buf, start)
        c = Chunk(tag, start, size)
        require(c.end <= end, f"{tag!r} at byte {start} exceeds its container")
        budget[0] -= 1
        require(budget[0] >= 0, "chunk count exceeds supported limit")
        out.append(c)
        start = c.end
    return out


def packed(tag, data):
    require(len(data) <= UINT_MAX, "chunk exceeds RIFF32 size")
    return HEADER.pack(tag, len(data)) + data + (b"\0" if len(data) & 1 else b"")


def digest(buf, start, end):
    with memoryview(buf)[start:end] as view:
        return hashlib.sha256(view).hexdigest()


class Wave:
    def __init__(self, buf):
        self.buf = buf
        require(len(buf) >= 12 and buf[:4] == b"RIFF" and buf[8:12] == b"WAVE",
                "expected little-endian RIFF/WAVE (RF64 and RIFX unsupported)")
        require(U32.unpack_from(buf, 4)[0] + 8 == len(buf), "RIFF length disagrees with file length")
        budget = [MAX_CHUNKS]
        self.top = scan(buf, 12, len(buf), budget)
        self.groups = {}
        for c in self.top:
            self.groups.setdefault(c.tag, []).append(c)
        for tag in (b"fmt ", b"data"):
            require(len(self.groups.get(tag, [])) == 1, f"expected exactly one {tag!r} chunk")
        for tag in (b"cue ", b"CSET"):
            require(len(self.groups.get(tag, [])) <= 1, f"multiple {tag!r} chunks")
        require(b"plst" not in self.groups, "playlist cue coordinates unsupported")
        f = self.groups[b"fmt "][0]
        require(f.size >= 16, "short fmt chunk")
        kind, self.channels, self.rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", buf, f.body)
        require(kind == 1 and bits in (8, 16, 24, 32), "expected 8/16/24/32-bit integer PCM")
        require(self.channels and self.rate and align == self.channels * (bits // 8)
                and byte_rate == self.rate * align, "inconsistent PCM format geometry")
        self.data = self.groups[b"data"][0]
        require(self.data.size % align == 0, "audio ends within a sample frame")
        self.frames = self.data.size // align
        self.sampler_loops = 0
        for c in self.groups.get(b"smpl", []):
            require(c.size >= 36, "short smpl header")
            loops, sampler_data = struct.unpack_from("<II", buf, c.body + 28)
            required_size = 36 + loops * 24 + sampler_data
            require(required_size <= c.size, "smpl loop table or sampler data exceeds chunk")
            self.sampler_loops += loops
        self.codec = "latin-1"
        if b"CSET" in self.groups:
            c = self.groups[b"CSET"][0]
            require(c.size >= 8, "short CSET chunk")
            cp = struct.unpack_from("<H", buf, c.body)[0]
            codecs = {0: "latin-1", 28591: "latin-1", 1252: "cp1252", 65001: "utf-8", 20127: "ascii"}
            require(cp in codecs, f"unsupported CSET code page {cp}")
            self.codec = codecs[cp]

        self.points = {}
        self.labels = {}
        self.regions = {}
        self.references = set()
        self.lists = {}
        self.label_chunks = {}
        self.cue = self.groups.get(b"cue ", [None])[0]
        if self.cue:
            self._read_points()
        total_text = 0
        for c in self.groups.get(b"LIST", []):
            require(c.size >= 4, "short LIST type")
            kind = buf[c.body:c.body + 4]
            require(kind != b"wavl", "wave lists unsupported")
            if kind != b"adtl":
                continue
            children = scan(buf, c.body + 4, c.body + c.size, budget)
            self.lists[c] = children
            for sub in children:
                if sub.tag not in (b"labl", b"ltxt", b"note"):
                    continue
                require(sub.size >= 4, f"short {sub.tag!r} chunk")
                cid = U32.unpack_from(buf, sub.body)[0]
                self.references.add(cid)
                if sub.tag == b"ltxt":
                    require(sub.size >= 20, f"short ltxt for cue {cid}")
                    length = U32.unpack_from(buf, sub.body + 4)[0]
                    self.regions[cid] = max(length, self.regions.get(cid, 0))
                if sub.tag == b"labl":
                    total_text += sub.size
                    require(sub.size <= MAX_LABEL and total_text <= MAX_TEXT, "label limit exceeded")
                    require(cid not in self.labels, f"duplicate label for cue {cid}")
                    raw = buf[sub.body + 4:sub.body + sub.size]
                    require(raw.endswith(b"\0") and b"\0" not in raw.rstrip(b"\0"),
                            f"invalid NUL-terminated label for cue {cid}")
                    self.labels[cid] = raw.rstrip(b"\0").decode(self.codec)
                    self.label_chunks[sub] = cid
        missing = self.references - self.points.keys()
        require(not missing, f"orphan adtl reference(s): {sorted(missing)[:8]}")
        for cid, record in self.points.items():
            self.check_frame(cid, record[-1])

    def _read_points(self):
        c = self.cue
        require(c.size >= 4, "short cue count")
        count = U32.unpack_from(self.buf, c.body)[0]
        require(count <= MAX_CUES and c.size == 4 + count * POINT.size,
                "invalid cue count or cue chunk size")
        for i in range(count):
            rec = POINT.unpack_from(self.buf, c.body + 4 + i * POINT.size)
            cid, pos, tag, chunk_start, block_start, frame = rec
            require(cid not in self.points, f"duplicate cue ID {cid}")
            require(tag == b"data" and chunk_start == block_start == 0 and pos in (0, frame),
                    f"unsupported coordinates for cue {cid}")
            self.points[cid] = rec

    def check_frame(self, cid, frame):
        require(0 <= frame < self.frames, f"cue {cid} frame {frame} outside [0, {self.frames})")
        require(frame + self.regions.get(cid, 0) <= self.frames, f"cue {cid} region exceeds audio end")

    def rows(self):
        return [{"id": k, "frame": r[-1], "label": self.labels.get(k)} for k, r in self.points.items()]

    def sheet(self):
        return {"schema": SCHEMA, "source_sha256": digest(self.buf, 0, len(self.buf)), "cues": self.rows()}

    def inventory(self):
        return {"channels": self.channels, "sample_rate": self.rate, "frames": self.frames,
                "label_encoding": self.codec, "sampler_loops": self.sampler_loops,
                "audio_sha256": digest(self.buf, self.data.body, self.data.body + self.data.size),
                "chunks": [{"tag": c.tag.decode("latin-1"), "offset": c.start, "bytes": c.size}
                           for c in self.top], "cues": self.rows()}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_sheet(path, wave):
    with path.open("rb") as stream:
        raw = stream.read(MAX_SHEET + 1)
    require(len(raw) <= MAX_SHEET, "cue sheet exceeds 64 MiB")
    sheet = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    require(type(sheet) is dict and set(sheet) == {"schema", "source_sha256", "cues"}
            and sheet["schema"] == SCHEMA, "invalid cue sheet schema")
    source_hash = digest(wave.buf, 0, len(wave.buf))
    require(sheet["source_sha256"] == source_hash, "source SHA-256 mismatch")
    rows = sheet["cues"]
    require(type(rows) is list and len(rows) <= MAX_CUES, "invalid cue list")
    target = {}
    before = {row["id"]: row for row in wave.rows()}
    label_bytes = 0
    for row in rows:
        require(type(row) is dict and set(row) == {"id", "frame", "label"}, "invalid cue columns")
        cid, frame, label = row["id"], row["frame"], row["label"]
        require(type(cid) is int and 0 <= cid <= UINT_MAX and cid not in target, f"invalid or duplicate cue ID {cid!r}")
        require(type(frame) is int, f"cue {cid} requires an integer frame")
        wave.check_frame(cid, frame)
        require(label is None or type(label) is str and "\0" not in label, f"invalid label for cue {cid}")
        if label is not None:
            size = len(label.encode(wave.codec)) + 5
            label_bytes += size
            require(size <= MAX_LABEL and label_bytes <= MAX_TEXT, f"label size limit at cue {cid}")
        if cid in before and frame != before[cid]["frame"]:
            require(wave.sampler_loops == 0, "moving cues with sampler loops is unsupported")
        target[cid] = row
    missing = before.keys() - target.keys()
    require(not missing, f"sheet omits existing cues {sorted(missing)[:8]}; keep all existing IDs")
    return target, source_hash


def changes(wave, target):
    before = {row["id"]: row for row in wave.rows()}
    return [{"id": cid, "before": before.get(cid), "after": row}
            for cid, row in target.items() if before.get(cid) != row]


def label_chunk(cid, value, codec):
    return packed(b"labl", U32.pack(cid) + value.encode(codec) + b"\0")


def copy_span(out, buf, start, end):
    with memoryview(buf)[start:end] as view:
        out.write(view)


def write_wave(out, wave, target):
    buf = wave.buf
    ordered_ids = list(wave.points) + [cid for cid in target if cid not in wave.points]
    records = []
    for cid in ordered_ids:
        frame = target[cid]["frame"]
        record = wave.points.get(cid)
        if record is None:
            record = (cid, 0, b"data", 0, 0, frame)
        elif frame != record[-1]:
            record = (cid, frame if record[1] else 0, b"data", 0, 0, frame)
        records.append(POINT.pack(*record))
    cue_bytes = packed(b"cue ", U32.pack(len(records)) + b"".join(records))
    additions = [label_chunk(cid, target[cid]["label"], wave.codec) for cid in ordered_ids
                 if cid not in wave.labels and target[cid]["label"] is not None]
    last_list = next(reversed(wave.lists), None)
    out.write(b"RIFF\0\0\0\0WAVE")
    for c in wave.top:
        if c == wave.cue:
            out.write(cue_bytes)
        elif c in wave.lists:
            start = out.tell()
            out.write(b"LIST\0\0\0\0adtl")
            if c == last_list:
                out.writelines(additions)
            for sub in wave.lists[c]:
                cid = wave.label_chunks.get(sub)
                if cid is None or target[cid]["label"] == wave.labels[cid]:
                    copy_span(out, buf, sub.start, sub.end)
                elif target[cid]["label"] is not None:
                    out.write(label_chunk(cid, target[cid]["label"], wave.codec))
            fix_size(out, start)
        else:
            copy_span(out, buf, c.start, c.end)
    if wave.cue is None and records:
        out.write(cue_bytes)
    if last_list is None and additions:
        out.write(packed(b"LIST", b"adtl" + b"".join(additions)))
    fix_size(out, 0)


def fix_size(out, start):
    end = out.tell()
    require(end - start - 8 <= UINT_MAX, "output exceeds RIFF32 limit")
    out.seek(start + 4)
    out.write(U32.pack(end - start - 8))
    out.seek(end)


@contextmanager
def atomic_new(path):
    require(not os.path.lexists(path), f"destination already exists: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".runfold-", delete=False) as out:
        tmp = Path(out.name)
        try:
            yield out
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def verify_receipt(path, wave, source):
    with path.open("rb") as stream:
        raw = stream.read(131073)
    require(len(raw) <= 131072, "invalid receipt size")
    receipt = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    hashes = ("output_sha256", "audio_sha256", "source_sha256")
    require(type(receipt) is dict and receipt.get("schema") == RECEIPT, "invalid receipt schema")
    for key in hashes:
        value = receipt.get(key)
        require(type(value) is str and len(value) == 64
                and all(c in "0123456789abcdef" for c in value), f"invalid receipt {key}")
    audio_hash = digest(wave.buf, wave.data.body, wave.data.body + wave.data.size)
    require(audio_hash == receipt["audio_sha256"], "audio SHA-256 differs from receipt")
    output_hash = digest(wave.buf, 0, len(wave.buf))
    require(output_hash == receipt["output_sha256"], "whole-file SHA-256 differs; audio matches")
    verified = ["whole_file", "audio"]
    if source is not None:
        h = hashlib.sha256()
        with source.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        require(h.hexdigest() == receipt["source_sha256"], "source SHA-256 differs from receipt")
        verified.append("source")
    return {"verified": verified, "output_sha256": output_hash, "audio_sha256": audio_hash}


def command(args):
    with args.wave.open("rb") as src:
        before = os.fstat(src.fileno())
        require(12 <= before.st_size <= UINT_MAX + 8, "file size outside RIFF32 limits")
        with mmap.mmap(src.fileno(), 0, access=mmap.ACCESS_READ) as buf:
            wave = Wave(buf)
            if args.cmd == "verify":
                return verify_receipt(args.receipt, wave, args.source)
            if args.cmd == "inspect":
                return wave.inventory()
            if args.cmd == "export":
                result = wave.sheet()
                if args.output is None:
                    return result
                with atomic_new(args.output) as out:
                    out.write(json_bytes(result))
                return {"sheet": str(args.output), "cues": len(wave.points)}
            target, source_hash = load_sheet(args.sheet, wave)
            diff = changes(wave, target)
            if args.cmd == "diff":
                return {"changes": diff}
            with atomic_new(args.output) as out:
                write_wave(out, wave, target)
                out.flush()
                with mmap.mmap(out.fileno(), 0, access=mmap.ACCESS_READ) as result:
                    saved = Wave(result)
                    require({r["id"]: r for r in saved.rows()} == target, "cue verification failed")
                    orig = digest(buf, wave.data.body, wave.data.body + wave.data.size)
                    sample_hash = digest(result, saved.data.body, saved.data.body + saved.data.size)
                    require(orig == sample_hash, "saved audio SHA-256 differs")
                    output_hash = digest(result, 0, len(result))
                after = os.fstat(src.fileno())
                require((before.st_mtime_ns, before.st_ctime_ns, before.st_size)
                        == (after.st_mtime_ns, after.st_ctime_ns, after.st_size), "source changed while reading")
            return {"schema": RECEIPT, "output": str(args.output), "changed_cues": len(diff),
                    "source_sha256": source_hash, "output_sha256": output_hash, "audio_sha256": sample_hash}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    for name, detail in (("inspect", "read chunk inventory, sample hash and markers"),
                         ("export", "write an editable JSON cue sheet"),
                         ("diff", "preview changes to a matching source"),
                         ("apply", "write a new WAVE derivative and print its handoff receipt"),
                         ("verify", "check a delivered WAVE against its receipt")):
        sub = subs.add_parser(name, help=detail)
        sub.add_argument("wave", type=Path)
        if name in ("diff", "apply"):
            sub.add_argument("sheet", type=Path)
        if name == "verify":
            sub.add_argument("receipt", type=Path)
            sub.add_argument("--source", type=Path, help="also verify the supplied original file")
        if name == "apply":
            sub.add_argument("output", type=Path)
        if name == "export":
            sub.add_argument("-o", "--output", type=Path)
    try:
        result = command(parser.parse_args(argv))
        sys.stdout.buffer.write(json_bytes(result))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"runfold: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
