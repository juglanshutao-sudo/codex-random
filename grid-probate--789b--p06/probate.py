"""Inspect a conventional Across Lite puzzle without altering its bytes."""
import hashlib
import re
import struct

from checksum import checksum, over_ranges, text_slices, unmask
from geometry import map_slots


class Boundary(Exception):
    def __init__(self, offset, message):
        super().__init__(message)
        self.offset = offset


class Audit:
    def __init__(self, data):
        self.data = data
        self.pos = 0
        self.result = dict(schema="grid-probate/1", size=len(data),
                           sha256=hashlib.sha256(data).hexdigest(), header={},
                           fields=[], checks=[], extensions=[], findings=[], slots=[], numbers=[])

    def take(self, length, label):
        start = self.pos
        if start + length > len(self.data):
            raise Boundary(start, f"{label} requires {length} bytes, {len(self.data)-start} remain")
        self.pos += length
        return self.data[start:self.pos]

    def finding(self, code, offset, message, severity="error"):
        self.result["findings"].append(dict(code=code, offset=offset, message=message, severity=severity))

    def check(self, name, stored, computed, locations, regions):
        ok = stored == computed
        spans = []
        for region in regions:
            if isinstance(region, str):
                spans.extend(self.result["byte_regions"][region])
            else:
                spans.append(region)
        self.result["checks"].append(dict(name=name, ok=ok, stored=stored, computed=computed,
                                         storage_offsets=locations, regions=regions, resolved_ranges=spans))
        if not ok:
            self.finding("checksum", locations[0], f"{name} differs")

    def read_field(self, role, encoding):
        start = self.pos
        end = self.data.find(b"\0", start)
        if end < 0:
            raise Boundary(start, f"{role} has no NUL terminator before EOF")
        raw = self.data[start:end]
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError as exc:
            self.finding("encoding", start+exc.start, f"invalid {encoding} in {role}")
            text = raw.decode(encoding, errors="replace")
        field = dict(role=role, offset=start, nul=end, text=text)
        self.result["fields"].append(field)
        self.pos = end+1
        return field

    def parse(self):
        magic = self.data.find(b"ACROSS&DOWN\0", 2)
        if magic < 0:
            raise Boundary(0, "ACROSS&DOWN header signature missing")
        base = self.pos = magic-2
        head = self.take(52, "header")
        w, h, count, kind, state = struct.unpack_from("<BBHHH", head, 44)
        self.result["header"] = dict(offset=base, width=w, height=h, clue_count=count,
                                     puzzle_type=kind, solution_state=state)
        cib = (base+44, base+52)
        self.result["byte_regions"] = {"CIB": [cib]}
        cib_sum = checksum(self.data[slice(*cib)])
        self.check("CIB", int.from_bytes(head[14:16], "little"), cib_sum, [base+14, base+15], ["CIB"])
        version_bytes = head[24:28]
        if not re.fullmatch(rb"[12]\.[0-9]\x00", version_bytes):
            self.finding("version", base+24, f"unknown text/checksum rules for {version_bytes.hex()}", "unsupported")
            return
        version = (version_bytes[0]-48, version_bytes[2]-48)
        encoding = "utf-8" if version[0] == 2 else "latin1"
        self.result["header"].update(version=version_bytes[:3].decode("ascii"), encoding=encoding)
        if not w or not h:
            raise Boundary(base+44, "zero grid dimension")
        n = w*h
        start = self.pos
        solution = self.take(n, "solution grid")
        fill = self.take(n, "player grid")
        solution_range = (start, start+n)
        fill_range = (start+n, self.pos)
        regions = self.result["byte_regions"] = dict(CIB=[cib], solution=[solution_range], fill=[fill_range])
        for label, grid, grid_start in (("solution", solution, start), ("player", fill, start+n)):
            bad = next((i for i,b in enumerate(grid) if b < 32 or b == 127 or
                        (encoding == "utf-8" and b >= 128)), None)
            if bad is not None:
                self.finding("grid_byte", grid_start+bad, f"invalid single-cell byte in {label} grid")
        for idx, name in enumerate(("CIB", "solution", "fill")):
            self.check("masked."+name, unmask(self.data, base, idx), over_ranges(self.data, regions[name]),
                       [base+16+idx, base+20+idx], [name])
        for role in ("title", "author", "copyright"):
            self.read_field(role, encoding)
        clues = [self.read_field("clue", encoding) for _ in range(count)]
        self.read_field("notes", encoding)
        spans = list(text_slices(self.result["fields"], version))
        regions["text"] = spans
        self.check("masked.text", unmask(self.data, base, 3), over_ranges(self.data, spans),
                   [base+19, base+23], ["text"])
        self.check("global", int.from_bytes(head[:2], "little"),
                   over_ranges(self.data, [cib, solution_range, fill_range] + spans),
                   [base, base+1], ["CIB", "solution", "fill", "text"])
        if kind == 1 and state in (0, 4):
            mismatch = next((i for i, (a, b) in enumerate(zip(solution, fill))
                             if (a == 46) != (b == 46)), None)
            if mismatch is not None:
                self.finding("block_mask", fill_range[0]+mismatch,
                             f"solution and player grid disagree at row {mismatch//w+1}, col {mismatch%w+1}")
            numbers, slots, matches = map_slots(solution, w, h, clues)
            self.result.update(numbers=numbers, slots=slots)
            if not matches:
                self.finding("clue_count", base+46, f"{count} clues for {len(slots)} derived slots; binding withheld")
        else:
            self.finding("geometry", base+48, f"no mapper for type {kind:#x}, solution state {state:#x}",
                         "unsupported")
        self.parse_extensions(n, encoding, solution, w)

    def parse_extensions(self, n, encoding, solution, width):
        seen = {}
        while self.pos < len(self.data):
            pos = self.pos
            if len(self.result["extensions"]) >= 4096:
                self.finding("capacity", pos, "extension count exceeds inspection limit 4096", "unsupported")
                return
            header = self.take(8, "extension header")
            raw_code, length, stored = struct.unpack("<4sHH", header)
            if not re.fullmatch(rb"[ -~]{4}", raw_code):
                raise Boundary(pos, "unrecognized trailing bytes or invalid extension code")
            code = raw_code.decode("ascii")
            payload_offset = self.pos
            body = self.take(length, f"{code} payload")
            segment = dict(code=code, offset=pos, length=length, payload_offset=payload_offset)
            self.result["extensions"].append(segment)
            self.check(f"{code}@{pos}", stored, checksum(body), [pos+6,pos+7],
                       [[payload_offset,self.pos]])
            if self.take(1, f"{code} terminator") != b"\0":
                raise Boundary(self.pos-1, f"{code} extension terminator is not NUL")
            if code in seen:
                self.finding("duplicate", pos, f"duplicate extension {code}")
            else:
                seen[code] = (payload_offset, body)
            if code in {"GRBS","GEXT"} and len(body) != n:
                self.finding("extension_length", pos+4, f"{code} has {len(body)} cells for grid area {n}")
            if code == "GEXT" and len(body) == n:
                segment["circled_cells"] = [[i//width+1, i%width+1] for i,b in enumerate(body) if b & 128]
        self.rebus_map(seen, encoding, solution, width)

    def rebus_map(self, seen, encoding, solution, width):
        table = {}
        if "RTBL" in seen:
            pos, data = seen["RTBL"]
            for part in data.split(b";"):
                current = pos
                pos += len(part)+1
                if not part:
                    continue
                match = re.fullmatch(rb" *([0-9]{1,3}):(.+)", part, flags=re.DOTALL)
                if not match:
                    self.finding("rebus_entry", current, "expected numeric key and nonempty expansion")
                    continue
                key, raw = int(match[1]), match[2]
                if key > 254 or key in table:
                    self.finding("rebus_key", current, f"unreachable or repeated RTBL key {key}")
                    continue
                try:
                    table[key] = raw.decode(encoding)
                except UnicodeDecodeError as exc:
                    self.finding("encoding", current+match.start(2)+exc.start, "invalid RTBL text")
        cells = self.result["rebus_cells"] = []
        if "GRBS" in seen:
            pos, ids = seen["GRBS"]
            for i, value in enumerate(ids[:len(solution)]):
                if not value:
                    continue
                key = value-1
                if key not in table:
                    self.finding("rebus_reference", pos+i, f"GRBS byte {value} requires RTBL key {key}")
                if solution[i] == 46:
                    self.finding("rebus_block", pos+i, "rebus marked on a blocked cell")
                cells.append(dict(row=i//width+1, col=i%width+1, key=key, text=table.get(key)))


def inspect(data):
    audit = Audit(data)
    try:
        audit.parse()
    except Boundary as exc:
        audit.finding("structure", exc.offset, str(exc))
    findings = audit.result["findings"]
    audit.result["status"] = ("invalid" if any(f["severity"]=="error" for f in findings)
                              else "unsupported" if findings else "ok")
    return audit.result
