#!/usr/bin/env python3
"""Account for physical space in a closed SQLite 3 database snapshot."""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import struct
import sys


class AuditError(ValueError):
    """The file cannot support a reliable space report."""


def check(condition, message):
    if not condition:
        raise AuditError(message)


def u16(data, at):
    return struct.unpack_from(">H", data, at)[0]


def u32(data, at):
    return struct.unpack_from(">I", data, at)[0]


def varint(data, at):
    value = 0
    for i in range(9):
        check(at < len(data), "truncated varint")
        byte = data[at]
        at += 1
        if i == 8:
            return (value << 8) | byte, at
        value = (value << 7) | (byte & 127)
        if byte < 128:
            return value, at


def local_bytes(payload, usable, table_leaf):
    maximum = usable - 35 if table_leaf else (usable - 12) * 64 // 255 - 23
    if payload <= maximum:
        return payload
    minimum = (usable - 12) * 32 // 255 - 23
    candidate = minimum + (payload - minimum) % (usable - 4)
    return candidate if candidate <= maximum else minimum


def verify_static(path):
    for suffix in ("-wal", "-journal"):
        companion = Path(str(path) + suffix)
        if companion.exists() and companion.stat().st_size:
            raise AuditError(f"{suffix} data present; audit a closed database or SQLite backup")


class Reader:
    def __init__(self, stream):
        self.stream = stream
        self.header = header = stream.read(100)
        check(len(header) == 100 and header[:16] == b"SQLite format 3\0",
              "expected the 100-byte header of a SQLite 3 database")
        code = u16(header, 16)
        self.size = 65536 if code == 1 else code
        check(self.size in (512, 1024, 2048, 4096, 8192, 16384, 32768, 65536),
              "invalid SQLite page size")
        self.reserved = header[20]
        self.usable = self.size - self.reserved
        check(self.usable >= 480 and header[21:24] == bytes((64, 32, 32)),
              "invalid usable size or payload fractions")
        length = os.fstat(stream.fileno()).st_size
        self.count, tail = divmod(length, self.size)
        check(self.count and tail == 0, "file ends inside a database page")
        if u32(header, 28) and u32(header, 24) == u32(header, 92):
            check(u32(header, 28) == self.count, "header and file page counts disagree")
        self.owners = {}
        self.backlinks = {}

    def claim(self, number, owner):
        check(1 <= number <= self.count, f"page {number} outside file for {owner}")
        prior = self.owners.get(number)
        check(prior is None, f"page {number} referenced twice by {prior} and {owner}")
        self.owners[number] = owner

    def read(self, number, owner):
        self.claim(number, owner)
        self.stream.seek((number - 1) * self.size)
        data = self.stream.read(self.usable)
        check(len(data) == self.usable, f"short read at page {number}")
        return data

    def overflow(self, number, remaining, tree, path, slot, origin):
        previous = origin
        hop = 0
        while remaining:
            data = self.read(number, tree)
            self.backlinks[number] = (3 if hop == 0 else 4, previous)
            next_page = u32(data, 0)
            payload = min(remaining, self.usable - 4)
            remaining -= payload
            check(bool(next_page) == bool(remaining),
                  f"overflow chain length disagrees with payload at page {number}")
            yield dict(tree=tree, path=f"{path}{slot:03x}+{hop:06x}", page=number,
                       kind="overflow", family="overflow", cells=0, max_payload=0,
                       payload=payload, unused=self.usable - 4 - payload, structure=4,
                       reserved=self.reserved, origin_page=origin, origin_slot=slot,
                       previous_page=previous, next_page=next_page)
            previous, number = number, next_page
            hop += 1

    def visit(self, number, tree, path, inspected, family_expected):
        data = self.read(number, tree)
        base = 100 if number == 1 else 0
        flag = data[base]
        check(flag in (2, 5, 10, 13), f"unknown b-tree flag {flag}")
        family = "table" if flag in (5, 13) else "index"
        check(family_expected in (None, family), "child uses a different b-tree family")
        interior = flag in (2, 5)
        header_end = base + (12 if interior else 8)
        count = u16(data, base + 3)
        ptr_end = header_end + 2 * count
        content = u16(data, base + 5) or 65536
        check(ptr_end <= content <= self.usable, "invalid cell pointer/content boundary")
        fragments = data[base + 7]
        check(fragments <= 60, "invalid fragment count")
        spans = []
        free_bytes = 0
        block = u16(data, base + 1)
        while block:
            check(content <= block <= self.usable - 4, "invalid freeblock location")
            next_block, length = struct.unpack_from(">HH", data, block)
            end = block + length
            check(length >= 4 and end <= self.usable, "invalid freeblock length")
            check(next_block == 0 or next_block >= end, "unordered freeblock chain")
            spans.append((block, end))
            free_bytes += length
            block = next_block

        children = []
        spill = []
        detail = []
        payload_bytes = frame_bytes = largest = 0
        for slot in range(count):
            offset = u16(data, header_end + 2 * slot)
            check(content <= offset < self.usable, "cell outside content area")
            at = offset
            if interior:
                check(at + 4 <= self.usable, "truncated child pointer")
                children.append(u32(data, at))
                at += 4
            payload = 0
            if flag != 5:
                payload, at = varint(data, at)
            rowid = None
            if family == "table":
                rowid, at = varint(data, at)
                if rowid >= 1 << 63:
                    rowid -= 1 << 64
            local = local_bytes(payload, self.usable, flag == 13)
            at += local
            first = None
            if payload > local:
                check(at + 4 <= self.usable, "truncated overflow pointer")
                first = u32(data, at)
                spill.append((first, payload - local, slot))
                at += 4
            end = max(at, offset + 4)  # Tiny cells occupy at least four bytes.
            check(end <= self.usable, "cell runs past usable space")
            spans.append((offset, end))
            payload_bytes += local
            frame_bytes += end - offset - local
            largest = max(largest, payload)
            if number == inspected:
                detail.append(dict(slot=slot, offset=offset, size=end-offset,
                                   rowid=rowid, child=children[-1] if interior else None,
                                   total_payload=payload, local_payload=local, overflow=first))
        boundary = content
        actual_fragments = 0
        for start, end in sorted(spans):
            check(start >= boundary, "overlapping cell or freeblock")
            check(start - boundary <= 3, "unlinked gap larger than a three-byte fragment")
            actual_fragments += start - boundary
            boundary = end
        check(self.usable - boundary <= 3, "unlinked trailing gap larger than a three-byte fragment")
        actual_fragments += self.usable - boundary
        check(actual_fragments == fragments, "fragment accounting disagrees with header")
        gap = content - ptr_end
        unused = free_bytes + fragments + gap
        structure = ptr_end + frame_bytes
        check(payload_bytes + unused + structure == self.usable, "page bytes do not balance")
        row = dict(tree=tree, path=path, page=number, family=family,
                   kind="internal" if interior else "leaf", cells=count, max_payload=largest,
                   payload=payload_bytes, unused=unused, structure=structure,
                   reserved=self.reserved, file_header=base, btree_header=header_end-base,
                   pointers=count*2, cell_framing=frame_bytes, gap=gap,
                   freeblocks=free_bytes, fragments=fragments)
        if interior:
            children.append(u32(data, base + 8))
            row["right_child"] = children[-1]
        if number == inspected:
            row["cell_detail"] = detail
        return row, children, spill

    def tree(self, tree, root, inspected):
        pending = [(root, "/", None, 0)]
        while pending:
            number, path, expected, parent = pending.pop()
            self.backlinks[number] = (5 if parent else 1, parent)
            try:
                row, children, spills = self.visit(number, tree, path, inspected, expected)
                yield row
                for first, remaining, slot in spills:
                    yield from self.overflow(first, remaining, tree, path, slot, number)
            except AuditError as error:
                raise AuditError(f"{tree} page {number} ({path}): {error}") from error
            for i in reversed(range(len(children))):
                pending.append((children[i], f"{path}{i:03x}/", row["family"], number))


    def allocation(self, inspected):
        """Attribute all non-tree pages and verify auto-vacuum reverse links."""
        counts = Counter()
        selected = None
        next_trunk = u32(self.header, 32)
        while next_trunk:
            number = next_trunk
            data = self.read(number, "freelist trunk")
            next_trunk, leaves = struct.unpack_from(">II", data)
            check(leaves <= self.usable // 4 - 2, f"page {number} has too many freelist leaf pointers")
            counts["freelist_trunk"] += 1
            self.backlinks[number] = (2, 0)
            if number == inspected:
                selected = dict(page=number, kind="freelist_trunk", next_trunk=next_trunk,
                                leaf_count=leaves, leaf_pages=[])
            for i in range(leaves):
                leaf = u32(data, 8 + i * 4)
                self.claim(leaf, "freelist leaf")
                counts["freelist_leaf"] += 1
                self.backlinks[leaf] = (2, 0)
                if number == inspected:
                    selected["leaf_pages"].append(leaf)
                elif leaf == inspected:
                    selected = dict(page=leaf, kind="freelist_leaf", trunk=number)
        nfree = counts["freelist_leaf"] + counts["freelist_trunk"]
        check(nfree == u32(self.header, 36), "freelist ownership disagrees with header")

        lock = 1 + (0x40000000 // self.size)
        if lock <= self.count:
            self.claim(lock, "lock-byte page")
            counts["lock_byte"] = 1
            if lock == inspected:
                selected = dict(page=lock, kind="lock_byte")
        if u32(self.header, 52):
            stride = self.usable // 5 + 1
            for nominal in range(2, self.count + 1, stride):
                map_page = nominal + int(nominal == lock)
                if map_page > self.count:
                    break
                data = self.read(map_page, "pointer map")
                counts["pointer_map"] += 1
                checked = 0
                for page in range(map_page + 1, min(nominal + stride, self.count + 1)):
                    if page == lock:
                        continue
                    at = 5 * (page - map_page - 1)
                    found = data[at], u32(data, at + 1)
                    check(found == self.backlinks.get(page),
                          f"pointer map {map_page} entry for page {page} is {found}, expected {self.backlinks.get(page)}")
                    checked += 1
                if map_page == inspected:
                    selected = dict(page=map_page, kind="pointer_map", verified_entries=checked)
        if len(self.owners) != self.count:
            first = next(n for n in range(1, self.count + 1) if n not in self.owners)
            raise AuditError(f"page {first} has no owner; {self.count - len(self.owners)} unassigned pages")
        return {k: counts[k] for k in ("freelist_trunk", "freelist_leaf", "pointer_map", "lock_byte")}, selected


def compare(db, rows, size):
    db.execute("CREATE VIRTUAL TABLE temp.space_reference USING dbstat(main)")
    by_page = {p["page"]: p for p in rows}
    sql = """SELECT pageno,name,path,pagetype,ncell,payload,unused,mx_payload,pgsize
             FROM temp.space_reference"""
    oracle_exceptions = []
    for number, *wanted in db.execute(sql):
        p = by_page.pop(number, None)
        check(p is not None, f"dbstat has an extra page {number}")
        got = [p[k] for k in ("tree", "path", "kind", "cells", "payload", "unused", "max_payload")]
        # Older SQLite releases label the schema b-tree sqlite_master.
        if wanted[0] == "sqlite_master" and got[0] == "sqlite_schema":
            wanted[0] = got[0]
        # Some dbstat versions read the 16-bit 64 KiB empty-page sentinel as zero.
        if (size == 65536 and p["kind"] == "leaf" and p["cells"] == 0 and
                p["gap"] == 65536 - p["btree_header"] - p["file_header"] and
                wanted[5] == p["unused"] - 65536):
            oracle_exceptions.append(dict(page=number, field="unused", raw=wanted[5],
                                          normalized=p["unused"], reason="65536-byte empty page sentinel"))
            wanted[5] += 65536
        check(got + [size] == wanted, f"page {number} disagrees with dbstat: {got + [size]} vs {wanted}")
    check(not by_page, f"dbstat omitted {len(by_page)} parsed pages")
    return dict(sqlite=sqlite3.sqlite_version, matched_pages=len(rows) - len(oracle_exceptions),
                oracle_exceptions=oracle_exceptions)


def signature(stat):
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def audit(path, *, verify=False, pages=False, inspect=None, tree=None):
    path = Path(path).resolve()
    verify_static(path)
    with path.open("rb") as stream:
        initial = signature(os.fstat(stream.fileno()))
        reader = Reader(stream)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            roots = [("sqlite_schema", "table", 1)]
            roots.extend(db.execute("SELECT name,type,rootpage FROM main.sqlite_schema WHERE rootpage>0"))
            summaries = []
            rows = []
            selected = None
            tree_pages = 0
            for name, kind, root in roots:
                totals = Counter()
                largest = 0
                for row in reader.tree(name, root, inspect):
                    tree_pages += 1
                    if verify or (pages and (tree is None or name == tree)):
                        rows.append(row)
                    totals[row["kind"]] += 1
                    for metric in ("payload", "unused", "structure", "reserved"):
                        totals[metric] += row[metric]
                    largest = max(largest, row["max_payload"])
                    if row["page"] == inspect:
                        selected = row
                count = sum(totals[k] for k in ("internal", "leaf", "overflow"))
                summaries.append(dict(tree=name, type=kind, root=root, pages=count,
                                      bytes=count*reader.size, max_payload=largest,
                                      **{k: totals[k] for k in ("internal", "leaf", "overflow",
                                                                "payload", "unused", "structure", "reserved")}))
            allocation, other_page = reader.allocation(inspect)
            selected = selected or other_page
            result = dict(allocation=allocation, page_size=reader.size, file_pages=reader.count,
                          file_bytes=reader.count*reader.size, tree_pages=tree_pages,
                          freelist_header=u32(reader.header, 36), reserved_per_page=reader.reserved)
            if verify:
                result["dbstat"] = compare(db, rows, reader.size)
        verify_static(path)
        check(initial == signature(path.stat()), "database changed during the audit; use a static snapshot")
    if tree is not None:
        summaries = [s for s in summaries if s["tree"] == tree]
        check(summaries, f"unknown tree {tree!r}")
    result["trees"] = sorted(summaries, key=lambda s: (-s["bytes"], s["tree"]))
    if pages:
        result["pages"] = sorted((r for r in rows if tree is None or r["tree"] == tree), key=lambda r: r["page"])
    if inspect is not None:
        check(selected is not None, f"page {inspect} is outside the database")
        check(tree in (None, selected.get("tree")), f"page {inspect} belongs to another tree")
        result["inspection"] = selected
    return result


def display(report):
    print(f'{report["file_pages"]:,} file pages × {report["page_size"]:,} B = {report["file_bytes"]:,} B')
    print(f'{report["tree_pages"]:,} b-tree/overflow pages   {report["freelist_header"]:,} freelist pages (header)')
    alloc = report["allocation"]
    print(f'{alloc["freelist_trunk"]:,} freelist trunks   {alloc["freelist_leaf"]:,} freelist leaves   '
          f'{alloc["pointer_map"]:,} pointer maps   {alloc["lock_byte"]:,} lock-byte pages')
    if "dbstat" in report:
        ref = report["dbstat"]
        print(f'SQLite {ref["sqlite"]} dbstat matched {ref["matched_pages"]:,} pages')
        for item in ref["oracle_exceptions"]:
            print(f'  page {item["page"]} dbstat unused={item["raw"]}; file unused={item["normalized"]}'
                  f' ({item["reason"]})')
    print(f'\n{"PAGES":>7} {"SPILL":>6} {"PAYLOAD B":>12} {"UNUSED B":>12} {"FILL":>7}  TREE')
    for s in report["trees"]:
        print(f'{s["pages"]:7} {s["overflow"]:6} {s["payload"]:12} {s["unused"]:12} '
              f'{100*s["payload"]/s["bytes"]:6.1f}%  {s["tree"]}')
    if "inspection" in report:
        print(json.dumps(report["inspection"], indent=2, ensure_ascii=False))
    if "pages" in report:
        for row in report["pages"]:
            print(json.dumps(row, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="closed snapshot with no pending journal or WAL")
    parser.add_argument("--verify", action="store_true", help="cross-check every b-tree and overflow page against SQLite dbstat")
    parser.add_argument("--tree", help="show one exact tree name (file totals and verification remain global)")
    parser.add_argument("--page", type=int, help="inspect one physical page including the cell directory")
    parser.add_argument("--pages", action="store_true", help="include the per-page ledger")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    options = parser.parse_args(argv)
    try:
        report = audit(options.database, verify=options.verify, pages=options.pages,
                       inspect=options.page, tree=options.tree)
        if options.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            display(report)
    except (AuditError, OSError, sqlite3.Error) as error:
        print(f"btree-map: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
