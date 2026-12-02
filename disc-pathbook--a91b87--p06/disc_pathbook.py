#!/usr/bin/env python3
"""Cross-check ISO 9660 primary directory records and their path tables, read-only."""
import argparse
from collections import deque
from dataclasses import dataclass
import json
import mmap
from pathlib import Path
from urllib.parse import quote_from_bytes

SECTOR = 2048
MAX_ROWS = 65_535
MAX_RECORDS = 1_000_000
MAX_PATH = 4096
MAX_DIAGNOSTICS = 200


class StopAudit(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


@dataclass(frozen=True)
class Directory:
    extent: int
    xattr: int
    length: int
    offset: int


@dataclass(frozen=True)
class Row:
    name: bytes
    parent: int
    extent: int
    xattr: int
    offset: int
    path: str | None
    level: int | None


def witness(source, offset, path, field):
    return dict(source=source, offset=offset, sector=offset // SECTOR, path=path, field=field)


def child_path(parent, name):
    path = parent.rstrip("/") + "/" + quote_from_bytes(name, safe="")
    if len(path) > MAX_PATH:
        raise StopAudit("limited", f"directory path exceeds {MAX_PATH} display characters")
    return path


class Audit:
    def __init__(self, data):
        self.data = data
        self.end = len(data)
        self.tree = {}
        self.tables = {}
        self.issues = []
        self.count = 0
        self.file_records = 0
        self.dir_records = 0
        self.volume_id = None
        self.volume_blocks = None

    def issue(self, code, source, offset, path, detail, related=None):
        self.count += 1
        if len(self.issues) < MAX_DIAGNOSTICS:
            finding = dict(code=code, source=source, offset=offset,
                           sector=offset // SECTOR, path=path, detail=detail)
            if related is not None:
                finding["related"] = related
            self.issues.append(finding)

    def number(self, offset, width, order):
        return int.from_bytes(self.data[offset:offset + width], order)

    def both(self, offset, width, source, path, field):
        left = self.number(offset, width, "little")
        right = self.number(offset + width, width, "big")
        if left != right:
            self.issue("field.endian", source, offset + width, path,
                       f"{field}: little-endian {left}, big-endian {right}",
                       witness(source, offset, path, field + " (little-endian)"))
        return left

    def in_bounds(self, offset, size, source, field_offset, path):
        if offset < 0 or offset + size > self.end:
            self.issue("range.outside", source, field_offset, path,
                       f"byte range [{offset}, {offset + size}) exceeds readable volume {self.end}")
            return False
        return True

    def descriptor(self):
        pvd = None
        sector = 16
        while (sector + 1) * SECTOR <= len(self.data):
            at = sector * SECTOR
            kind = self.data[at]
            if self.data[at + 1:at + 6] != b"CD001" or self.data[at + 6] != 1:
                if pvd is None:
                    raise StopAudit("unreadable", f"no supported descriptor at sector {sector}")
                self.issue("volume.descriptor", "descriptor", at, "/", "invalid signature/version before terminator")
                break
            if kind == 1 and pvd is None:
                pvd = at
            if kind == 255:
                break
            sector += 1
            if sector > 4096:
                raise StopAudit("limited", "descriptor scan exceeded 4096 sectors")
        else:
            if pvd is not None:
                self.issue("volume.terminator", "descriptor", sector * SECTOR, "/", "descriptor set ends without terminator")
        if pvd is None:
            raise StopAudit("unreadable", "no primary volume descriptor in 2048-byte sector stream")
        self.volume_id = self.data[pvd + 40:pvd + 72].decode("ascii", "replace").rstrip(" ")
        self.volume_blocks = self.both(pvd + 80, 4, "PVD", "/", "volume space size")
        block = self.both(pvd + 128, 2, "PVD", "/", "logical block size")
        if block != SECTOR:
            raise StopAudit("unsupported", f"logical block size {block}; supported size is {SECTOR}")
        if self.both(pvd + 120, 2, "PVD", "/", "volume set size") != 1:
            raise StopAudit("unsupported", "multi-volume sets need all component volumes")
        if self.both(pvd + 124, 2, "PVD", "/", "volume sequence") != 1:
            self.issue("volume.sequence", "PVD", pvd+124, "/", "single volume must have sequence number 1")
        declared = self.volume_blocks * SECTOR
        if declared > len(self.data):
            self.issue("volume.truncated", "PVD", pvd + 80, "/",
                       f"declared {declared} bytes, file contains {len(self.data)}")
        self.end = min(len(self.data), declared)
        if (sector + 1) * SECTOR > declared:
            self.issue("volume.size", "PVD", pvd + 80, "/", "declared volume does not contain descriptor sequence")
        return pvd

    def record(self, at, length, source, path):
        size = self.data[at + 32] if length >= 33 else 0
        minimum = 33 + size + int(size % 2 == 0)
        if not size or length < minimum:
            self.issue("directory.record", source, at, path, f"invalid record or identifier length ({length}, {size})")
            return None
        name = self.data[at + 33:at + 33 + size]
        if name not in (b"\0", b"\1"):
            path = child_path(path, name)
        extent = self.both(at + 2, 4, source, path, "extent LBA")
        data_len = self.both(at + 10, 4, source, path, "data length")
        sequence = self.both(at + 28, 2, source, path, "volume sequence")
        if sequence != 1:
            self.issue("directory.volume", source, at + 28, path, f"references volume {sequence}")
        return name, self.data[at + 25], Directory(extent, self.data[at+1], data_len, at)

    def walk(self, root):
        queue = deque([("/", root, root)])
        scheduled = {"/"}
        visited = {}
        while queue:
            path, directory, parent = queue.popleft()
            self.tree[path] = directory
            if directory.extent in visited:
                self.issue("directory.alias", "directory", directory.offset + 2, path,
                           f"extent {directory.extent} already describes {visited[directory.extent]}")
                continue
            visited[directory.extent] = path
            start = (directory.extent + directory.xattr) * SECTOR
            if not self.in_bounds(start, directory.length, "directory", directory.offset+10, path):
                continue
            if directory.length % SECTOR or not directory.length:
                self.issue("directory.length", "directory", directory.offset+10, path,
                           f"directory size {directory.length} must be a positive multiple of {SECTOR}")
            at, end, number = start, start + directory.length, 0
            while at < end:
                record_size = self.data[at]
                sector_end = min((at // SECTOR + 1) * SECTOR, end)
                if not record_size:
                    if any(self.data[at:sector_end]):
                        self.issue("directory.padding", "directory", at, path, "nonzero bytes after padding begins")
                    at = sector_end
                    continue
                if at + record_size > sector_end:
                    self.issue("directory.boundary", "directory", at, path, "record exceeds its sector or directory")
                    at = sector_end
                    continue
                number += 1
                self.dir_records += 1
                if self.dir_records > MAX_RECORDS:
                    raise StopAudit("limited", f"directory record limit {MAX_RECORDS} reached")
                decoded = self.record(at, record_size, "directory", path)
                if decoded:
                    name, flags, entry = decoded
                    if number <= 2 or name in (b"\0", b"\1"):
                        expected = directory if number == 1 else parent
                        valid = number <= 2 and name == bytes([number - 1]) and flags & 2
                        actual = (entry.extent, entry.xattr, entry.length)
                        if not valid or actual != (expected.extent, expected.xattr, expected.length):
                            self.issue("directory.link", "directory", at, path,
                                       f"record {number}: check self/parent identifier, flags, extent, XAR and length")
                    elif flags & 2:
                        child = child_path(path, name)
                        if child in scheduled:
                            self.issue("directory.duplicate", "directory", at, child, "duplicate directory name")
                        else:
                            if len(scheduled) >= MAX_ROWS:
                                raise StopAudit("limited", "directory count exceeds path table number range")
                            scheduled.add(child)
                            queue.append((child, entry, directory))
                    else:
                        self.file_records += 1
                at += record_size
            if number < 2:
                self.issue("directory.links-missing", "directory", start, path, "missing self or parent directory record")

    def path_table(self, label, order, ptr, size):
        lba = self.number(ptr, 4, order)
        if not lba:
            if len(label) == 1:
                self.issue("table.missing", label, ptr, "/", "required table location is zero")
            return
        start = lba * SECTOR
        rows = []
        self.tables[label] = rows
        if not self.in_bounds(start, size, label, ptr, "/"):
            return
        pos, end = start, start + size
        while pos < end:
            if len(rows) == MAX_ROWS:
                raise StopAudit("limited", "path table exceeds 16-bit directory numbers")
            length = self.data[pos]
            advance = 8 + length + length % 2
            if not length or pos + advance > end:
                self.issue("table.record", label, pos, "/", "truncated path row or zero identifier length")
                break
            number = len(rows) + 1
            name = self.data[pos + 8:pos + 8 + length]
            extent = self.number(pos + 2, 4, order)
            parent = self.number(pos + 6, 2, order)
            path, level = None, None
            if number == 1:
                path, level = "/", 1
                if (name, parent) != (b"\0", 1):
                    self.issue("table.root", label, pos, "/", "row 1 must identify the root with parent 1")
            elif not 1 <= parent < number:
                self.issue("table.parent", label, pos + 6, None, f"row {number} references invalid parent {parent}")
            elif rows[parent - 1].path is not None:
                path = child_path(rows[parent - 1].path, name)
                level = rows[parent - 1].level + 1
            if length % 2 and self.data[pos + advance - 1]:
                self.issue("table.padding", label, pos+advance-1, path, f"nonzero row {number} padding")
            row = Row(name, parent, extent, self.data[pos+1], pos, path, level)
            if rows:
                self.check_order(label, number, rows[-1], row)
            rows.append(row)
            pos += advance
        if not rows:
            self.issue("table.empty", label, start, "/", "no complete path records")

    def check_order(self, label, number, prev, row):
        if row.level is None or prev.level is None:
            return
        # ECMA-119 §7.9.2 uses a space filler when identifiers differ in length.
        key_length = max(len(row.name), len(prev.name))
        prior = (prev.level, prev.parent, prev.name.ljust(key_length, b" "))
        current = (row.level, row.parent, row.name.ljust(key_length, b" "))
        if current >= prior:
            return
        if row.level != prev.level:
            criterion, field, offset = "hierarchy level", "parent number", 6
        elif row.parent != prev.parent:
            criterion, field, offset = "parent number", "parent number", 6
        else:
            criterion, field, offset = "identifier", "identifier", 8
        self.issue("table.order", label, row.offset + offset, row.path,
                   f"row {number} sorts before row {number-1} by {criterion}",
                   witness(label, prev.offset + offset, prev.path, field))

    def compare(self):
        first = self.tables.get("L", [])
        for label, rows in self.tables.items():
            present = set()
            for index, row in enumerate(rows):
                if label != "L" and index < len(first):
                    other = first[index]
                    for field, delta in (("name", 8), ("parent", 6), ("extent", 2), ("xattr", 1)):
                        if getattr(row, field) != getattr(other, field):
                            self.issue("table.mirror", label, row.offset+delta, row.path,
                                       f"row {index + 1} {field} differs from L (offset {other.offset+delta})",
                                       witness("L", other.offset + delta, other.path, field))
                if row.path is None:
                    continue
                if row.path in present:
                    self.issue("table.duplicate", label, row.offset, row.path, "duplicate table path")
                present.add(row.path)
                node = self.tree.get(row.path)
                if node is None:
                    self.issue("table.path", label, row.offset+8, row.path, "path absent from primary directory traversal")
                else:
                    if row.extent != node.extent:
                        self.issue("table.extent", label, row.offset+2, row.path,
                                   f"table LBA {row.extent}; directory LBA {node.extent} at byte {node.offset+2}",
                                   witness("PVD" if row.path == "/" else "directory",
                                           node.offset + 2, row.path, "extent LBA"))
                    if row.xattr != node.xattr:
                        self.issue("table.xattr", label, row.offset+1, row.path,
                                   f"table XAR blocks {row.xattr}; directory reports {node.xattr}",
                                   witness("PVD" if row.path == "/" else "directory",
                                           node.offset + 1, row.path, "XAR blocks"))
            if label != "L" and len(rows) != len(first):
                offset = rows[0].offset if rows else 0
                self.issue("table.count", label, offset, "/", f"{len(rows)} rows versus {len(first)} in L")
            for path in sorted(self.tree.keys() - present):
                self.issue("tree.unindexed", label, self.tree[path].offset, path,
                           f"directory record has no corresponding row in {label}")

    def run(self):
        pvd = self.descriptor()
        root = self.record(pvd + 156, 34, "PVD", "/")
        if root and self.data[pvd+156] == 34 and root[0] == b"\0" and root[1] & 2:
            self.walk(root[2])
        else:
            self.issue("volume.root", "PVD", pvd+156, "/", "root field is not a 34-byte root directory record")
        size = self.both(pvd+132, 4, "PVD", "/", "path table size")
        for label, order, rel in (("L","little",140), ("M","big",148), ("L2","little",144), ("M2","big",152)):
            self.path_table(label, order, pvd+rel, size)
        self.compare()

    def report(self, status, reason):
        return {"schema_version": 1, "status": status, "reason": reason,
                "volume_id": self.volume_id, "volume_blocks": self.volume_blocks,
                "path_tables": {s: len(rows) for s, rows in self.tables.items()},
                "directories": [dict(path=p, extent_lba=d.extent, xar_blocks=d.xattr,
                                     size=d.length, record_offset=d.offset)
                                for p, d in sorted(self.tree.items())],
                "file_records": self.file_records, "diagnostic_count": self.count,
                "diagnostics": self.issues}


def inspect(path):
    audit = Audit(b"")
    try:
        with path.open("rb") as file:
            if not file.seek(0, 2):
                raise StopAudit("unreadable", "empty image")
            with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
                audit = Audit(data)
                audit.run()
        return audit.report("inconsistent" if audit.count else "consistent", None)
    except StopAudit as exc:
        return audit.report(exc.status, str(exc))
    except (OSError, ValueError, OverflowError) as exc:
        return audit.report("unreadable", str(exc))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path, help="2048-byte sector, single-session ISO image")
    cli.add_argument("--json", action="store_true", help="print the complete machine-readable report")
    args = cli.parse_args()
    report = inspect(args.image)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Disc Pathbook  |  {report['status']}  |  {report['volume_id'] or '(no volume ID)'}")
        if report["reason"]:
            print(report["reason"])
        print("Tables", "  ".join(f"{key}={n}" for key,n in report["path_tables"].items()))
        for d in report["directories"]:
            print(f"{d['extent_lba']:>9} LBA  {d['path']}")
        print(f"{len(report['directories'])} directories, {report['file_records']} file records, "
              f"{report['diagnostic_count']} findings")
        for issue in report["diagnostics"]:
            print(f"{issue['code']}  {issue['source']}  byte {issue['offset']} (sector {issue['sector']})  "
                  f"{issue['path'] or '-'}  {issue['detail']}")
            if "related" in issue:
                ref = issue["related"]
                print(f"    ↳ {ref['source']} {ref['field']} at byte {ref['offset']} "
                      f"(sector {ref['sector']})  {ref['path'] or '-'}")
        if report["diagnostic_count"] > MAX_DIAGNOSTICS:
            print(f"Showing first {MAX_DIAGNOSTICS} findings")
    return {"consistent": 0, "inconsistent": 1}.get(report["status"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
