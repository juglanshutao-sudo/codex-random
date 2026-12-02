#!/usr/bin/env python3
"""Read-only Blorb resource-index preflight. Python 3.10+."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import NamedTemporaryFile


TYPES = {
    "Pict": {"PNG ", "JPEG", "Rect"},
    "Snd ": {"FORM/AIFF", "MP3 ", "OGGV", "MOD ", "SONG"},
    "Data": {"BINA", "TEXT"},
    "Exec": {"ZCOD", "GLUL", "TAD2", "TAD3", "HUGO", "ALAN", "ADRI", "LEVE",
             "AGT ", "MAGS", "ADVS", "EXEC"},
}
METADATA = {"RIdx", "Fspc", "IFmd", "IFhd", "Plte", "RelN", "Reso", "APal",
            "Loop", "RDes", "AUTH", "ANNO", "(c) ", "SNam"}
KNOWN = METADATA.union(*TYPES.values())
MAX_CHUNKS = 100_000
MAX_ROWS = 100_000


def tag(raw):
    return raw.decode("latin-1")


@dataclass(frozen=True)
class Chunk:
    ordinal: int
    kind: str
    header: int
    size: int
    subtype: str | None = None

    @property
    def end(self):
        return self.header + 8 + self.size

    @property
    def label(self):
        return self.kind if self.subtype is None else self.kind + "/" + self.subtype

    def record(self):
        return dict(**asdict(self), payload_start=self.header + 8, payload_end=self.end,
                    pad_at=self.end if self.size % 2 else None)


class Atlas:
    def __init__(self, stream):
        self.stream = stream
        self.size = stream.seek(0, 2)
        self.form_end = None
        self.chunks = []
        self.offsets = []
        self.resources = []
        self.issues = []
        self.keys = defaultdict(list)
        self.aliases = []
        self.cover = None
        self.index_ready = False
        self.scan()

    def read(self, pos, n):
        self.stream.seek(pos)
        data = self.stream.read(n)
        if len(data) != n:
            raise OSError("Input changed during inspection")
        return data

    def issue(self, code, offset, message, severity="error"):
        self.issues.append(dict(code=code, offset=offset, message=message, severity=severity))

    def scan(self):
        if self.size < 12:
            self.issue("short_form", self.size, "File ends before the 12-byte FORM header")
            return
        kind, length, subtype = struct.unpack(">4sI4s", self.read(0, 12))
        if kind != b"FORM" or subtype != b"IFRS":
            self.issue("not_blorb", 0 if kind != b"FORM" else 8, "Expected FORM with type IFRS")
            return
        self.form_end = 8 + length
        if length < 4:
            self.issue("form_too_short", 4, "Declared FORM omits part of the IFRS type")
            return
        if self.form_end != self.size:
            self.issue("form_size", 4, f"FORM ends at {self.form_end}, file ends at {self.size}")
        end = min(self.size, self.form_end)
        pos = 12
        while pos < end:
            if len(self.chunks) == MAX_CHUNKS:
                self.issue("chunk_limit", pos, f"Inspection limit of {MAX_CHUNKS} chunks reached")
                break
            if end - pos < 8:
                self.issue("short_header", pos, f"Incomplete chunk header before {end}")
                break
            code, n = struct.unpack(">4sI", self.read(pos, 8))
            next_pos = pos + 8 + n
            if next_pos > end:
                self.issue("chunk_overrun", pos + 4, f"Chunk at {pos} ends at {next_pos}, available end {end}")
                break
            formtype = None
            if code == b"FORM":
                if n < 4:
                    self.issue("short_subtype", pos + 8, "Nested FORM has no complete subtype")
                else:
                    formtype = tag(self.read(pos + 8, 4))
            chunk = Chunk(len(self.chunks), tag(code), pos, n, formtype)
            self.chunks.append(chunk)
            self.offsets.append(pos)
            if n % 2:
                if next_pos == end:
                    self.issue("missing_pad", next_pos, "Odd-length chunk requires one zero padding byte")
                    break
                if self.read(next_pos, 1) != b"\0":
                    self.issue("nonzero_pad", next_pos, "Odd-length chunk has a nonzero pad byte")
                next_pos += 1
            pos = next_pos
        self.read_index()
        self.read_cover()

    def locate(self, target):
        """Identify the physical region, independent of the logical directory."""
        if target >= self.size:
            return "outside_file", None
        if target >= self.form_end:
            return "outside_form", None
        if target < 12:
            return "form_header", None
        i = bisect_right(self.offsets, target) - 1
        if i >= 0:
            chunk = self.chunks[i]
            if target == chunk.header:
                return "chunk_start", chunk
            if target < chunk.header + 8:
                return "chunk_header", chunk
            if target < chunk.end:
                return "payload", chunk
            if chunk.size % 2 and target == chunk.end:
                return "padding", chunk
        return "unparsed", None

    def read_index(self):
        indices = [c for c in self.chunks if c.kind == "RIdx"]
        if len(indices) != 1:
            self.issue("index_count", indices[1].header if len(indices) > 1 else 12,
                       f"Expected one RIdx, found {len(indices)} complete chunks")
            return
        index = indices[0]
        if index.header != 12:
            self.issue("index_position", index.header, "RIdx must be the first chunk")
            return
        if index.size < 4:
            self.issue("index_short", index.header + 8, "Resource count needs four bytes")
            return
        count, = struct.unpack(">I", self.read(index.header + 8, 4))
        if index.size != 4 + 12 * count:
            self.issue("index_length", index.header + 8, f"Count {count} disagrees with index size {index.size}")
            return
        if count > MAX_ROWS:
            self.issue("row_limit", index.header + 8, f"Index exceeds {MAX_ROWS} rows")
            return
        self.index_ready = True
        start = index.header + 12
        shared = defaultdict(set)
        raw = self.read(start, count * 12)
        for i, (usage, number, target) in enumerate(struct.iter_unpack(">4sII", raw)):
            row = self.resolve(tag(usage), number, target, start + 12 * i)
            self.resources.append(row)
            self.keys[(row["usage"], number)].append(row)
            if row["region"] == "chunk_start":
                shared[target].add((row["usage"], number))
        if ("Exec", 0) not in self.keys:
            executable = next((row for row in self.resources if row["usage"] == "Exec"), None)
            if executable:
                self.issue("missing_exec_zero", executable["row_at"] + 4,
                           "Executable resources require a portable entry point at Exec 0")
        for (usage, number), rows in self.keys.items():
            if len(rows) > 1:
                for row in rows:
                    row["status"] = "ambiguous"
                self.issue("duplicate_key", rows[1]["row_at"],
                           f"{ascii(usage)} {number} appears in rows at " +
                           ", ".join(str(row["row_at"]) for row in rows))
        self.aliases = [dict(target=target, keys=sorted(keys)) for target, keys in shared.items() if len(keys) > 1]

    def resolve(self, usage, number, target, row_at):
        region, chunk = self.locate(target)
        row = dict(usage=usage, number=number, row_at=row_at, start_field_at=row_at + 8,
                   target=target, region=region, status="resolved", chunk=chunk.record() if chunk else None)
        if region != "chunk_start":
            row["status"] = "invalid"
            owner = f" of {ascii(chunk.label)} at {chunk.header}" if chunk else ""
            self.issue("bad_target", row_at + 8, f"Offset {target} points to {region}{owner}")
        elif usage not in TYPES or chunk.label not in KNOWN and chunk.kind != "FORM":
            row["status"] = "unknown"
            self.issue("unknown_type", row_at, f"Unrecognized mapping {ascii(usage)} to {ascii(chunk.label)}", "warning")
        elif chunk.label not in TYPES[usage]:
            row["status"] = "invalid"
            self.issue("wrong_type", row_at + 8, f"{ascii(chunk.label)} cannot serve {ascii(usage)}")
        elif chunk.kind == "Rect" and chunk.size != 8:
            row["status"] = "invalid"
            self.issue("rect_size", chunk.header + 4, "Rect requires two 32-bit dimensions")
        if usage == "Exec" and number != 0:
            self.issue("exec_number", row_at + 4, "Portable story entry point is Exec 0", "warning")
        return row

    def read_cover(self):
        covers = [c for c in self.chunks if c.kind == "Fspc"]
        if not covers:
            return
        owner = covers[0]
        self.cover = dict(header=owner.header, field_at=owner.header + 8, status="invalid")
        if len(covers) > 1:
            self.issue("duplicate_cover", covers[1].header, "Multiple Fspc chunks claim the cover")
            return
        if owner.size != 4:
            self.issue("cover_size", owner.header + 4, "Fspc needs exactly four bytes")
            return
        number, = struct.unpack(">I", self.read(owner.header + 8, 4))
        self.cover["number"] = number
        rows = self.keys.get(("Pict", number), [])
        self.cover["rows"] = [r["row_at"] for r in rows]
        if not self.index_ready:
            self.issue("cover_no_index", owner.header + 8, "Cannot resolve cover without a usable RIdx")
        elif len(rows) != 1 or rows[0]["status"] in ("invalid", "ambiguous"):
            self.issue("cover_target", owner.header + 8, f"Pict {number} is missing, invalid or ambiguous")
        else:
            row = rows[0]
            self.cover["target"] = row["target"]
            if row["chunk"]["kind"] == "Rect":
                self.issue("cover_rectangle", owner.header + 8, "Fspc cannot use a placeholder Rect")
            else:
                self.cover["status"] = row["status"]

    def report(self, key=None):
        result = dict(schema=1, bytes=self.size, form_end=self.form_end, index_ready=self.index_ready,
                      issues=self.issues, cover=self.cover)
        if key is None:
            result.update(chunks=[c.record() for c in self.chunks], resources=self.resources, aliases=self.aliases)
        else:
            rows = self.keys.get(key, [])
            result["lookup"] = dict(usage=key[0], number=key[1], rows=rows,
                                    status=rows[0]["status"] if rows else "missing" if self.index_ready else "unavailable")
        return result


def result_code(report):
    if any(item["severity"] == "error" for item in report["issues"]):
        return 1
    if "lookup" in report and report["lookup"]["status"] != "resolved":
        return 3
    return 0


def file_state(source):
    st = os.fstat(source.fileno())
    return st.st_size, st.st_mtime_ns, st.st_ctime_ns


def export_resource(source, state, row, destination):
    """Publish a complete native resource without overwriting another file."""
    if os.path.lexists(destination):
        raise FileExistsError(f"Destination already exists: {destination}")
    c = row["chunk"]
    includes_header = c["kind"] == "FORM" and c["subtype"] == "AIFF"
    start = c["header"] if includes_header else c["payload_start"]
    end = c["payload_end"]
    digest = hashlib.sha256()
    source.seek(start)
    temp_path = None
    try:
        with NamedTemporaryFile(dir=destination.parent, prefix=".blorb-atlas-", delete=False) as temp:
            temp_path = Path(temp.name)
            remaining = end - start
            while remaining:
                block = source.read(min(remaining, 1024 * 1024))
                if not block:
                    raise OSError("Input ended during resource export")
                temp.write(block)
                digest.update(block)
                remaining -= len(block)
            temp.flush()
            os.fsync(temp.fileno())
        if file_state(source) != state:
            raise OSError("Input changed during inspection or export")
        # The hard link atomically publishes complete data; EEXIST also closes the race
        # between checking an unused name above and a concurrent writer claiming it.
        os.link(temp_path, destination)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return dict(status="written", path=str(destination), start=start, end=end,
                bytes=end-start, includes_chunk_header=includes_header, sha256=digest.hexdigest())


def text_report(report):
    print(f"Blorb Atlas | {report['bytes']} bytes | FORM end {report['form_end']}")
    for c in report.get("chunks", []):
        pad = "" if c["pad_at"] is None else f"  pad @{c['pad_at']}"
        subtype = "/" + c["subtype"] if c["subtype"] is not None else ""
        print(f"  #{c['ordinal']} {ascii(c['kind']+subtype)} header @{c['header']}  "
              f"payload [{c['payload_start']}, {c['payload_end']}){pad}")
    lookup = report.get("lookup")
    rows = lookup["rows"] if lookup else report["resources"]
    if lookup:
        print(f"Lookup {ascii(lookup['usage'])} {lookup['number']}  {lookup['status']}")
    for row in rows:
        dest = row["chunk"]
        label = (ascii(dest["kind"] + ("/" + dest["subtype"] if dest["subtype"] else "")) +
                 f" header @{dest['header']}") if dest else "no complete chunk"
        print(f"  {ascii(row['usage'])} {row['number']}  RIdx row @{row['row_at']} "
              f"(start field @{row['start_field_at']}) -> {row['target']}  {row['region']}  {label}  {row['status']}")
    for group in report.get("aliases", []):
        print(f"  Shared header @{group['target']}  " + ", ".join(f"{ascii(k)} {v}" for k, v in group["keys"]))
    if report["cover"]:
        c = report["cover"]
        print(f"  Fspc @{c['header']} -> Pict {c.get('number', '?')} -> "
              f"rows {c.get('rows', [])} -> header {c.get('target', '?')}  {c['status']}")
    if "export" in report:
        exported = report["export"]
        if exported["status"] == "written":
            print(f"  Exported [{exported['start']}, {exported['end']}) to {ascii(exported['path'])}")
            print(f"  SHA-256 {exported['sha256']}")
        else:
            print(f"  Export withheld: {exported['reason']}")
    for item in report["issues"]:
        print(f"  {item['severity'].upper()} {item['code']} @{item['offset']}  {item['message']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="Blorb file, any filename suffix")
    parser.add_argument("--lookup", nargs=2, metavar=("USAGE", "NUMBER"),
                        help="trace one Glk resource key, e.g. --lookup Snd 3")
    parser.add_argument("--json", action="store_true", help="write structured JSON to stdout")
    parser.add_argument("--export", type=Path, metavar="NEW_FILE",
                        help="save the resolved --lookup resource and report its SHA-256")
    args = parser.parse_args(argv)
    if args.export is not None and not args.lookup:
        parser.error("--export requires --lookup USAGE NUMBER")
    key = None
    if args.lookup:
        usage, value = args.lookup
        if not 1 <= len(usage) <= 4 or not usage.isascii() or not usage.isprintable():
            parser.error("USAGE must have one to four printable ASCII characters")
        try:
            number = int(value, 10)
        except ValueError:
            parser.error("NUMBER must be a decimal integer")
        if not 0 <= number <= 0xffffffff:
            parser.error("NUMBER must fit an unsigned 32-bit integer")
        key = (usage.ljust(4), number)
    try:
        with args.package.open("rb") as source:
            state = file_state(source) if args.export is not None else None
            report = Atlas(source).report(key)
            status = result_code(report)
            if args.export is not None:
                if status:
                    reason = "package errors" if status == 1 else report["lookup"]["status"]
                    report["export"] = dict(status="withheld", reason=reason)
                else:
                    row = report["lookup"]["rows"][0]
                    report["export"] = export_resource(source, state, row, args.export)
    except OSError as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        text_report(report)
    return status


if __name__ == "__main__":
    sys.exit(main())
