"""Inspect self-contained SysV/GNU and BSD ar files. Python 3.10+."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import sys


class ArchiveError(ValueError):
    pass


def decimal(field, pos):
    field = field.rstrip(b" ")
    if not re.fullmatch(rb"[0-9]+", field):
        raise ArchiveError(f"offset {pos}: expected an unsigned ASCII decimal")
    return int(field)


def name_table(data, pos):
    names = {}
    offset = 0
    while offset < len(data):
        if offset == len(data) - 1 and data[offset] == 10:
            break  # GNU ar may include one final newline in the table's declared size
        end = data.find(b"/\n", offset)
        if end <= offset:
            raise ArchiveError(f"offset {pos+offset}: invalid GNU filename table")
        names[offset] = data[offset:end]
        offset = end + 2
    return names


def blocks(fp, start, size):
    fp.seek(start)
    while size:
        data = fp.read(min(1 << 20, size))
        if not data:
            raise ArchiveError(f"offset {fp.tell()}: unexpected end of member")
        yield data
        size -= len(data)


def digest(fp, start, size, out=None):
    h = hashlib.sha256()
    for data in blocks(fp, start, size):
        h.update(data)
        if out is not None:
            out.write(data)
    return h.hexdigest()


def directory(fp):
    size = os.fstat(fp.fileno()).st_size
    magic = fp.read(8)
    if magic == b"!<thin>\n":
        raise ArchiveError("thin archive refers to external files; self-contained archive required")
    if magic != b"!<arch>\n":
        raise ArchiveError("expected !<arch> signature")
    entries, table = [], None
    counts = collections.Counter()
    at = 8
    while at < size:
        fp.seek(at)
        h = fp.read(60)
        if len(h) != 60 or h[58:60] != b"`\n":
            raise ArchiveError(f"offset {at}: malformed 60-byte member header")
        length = decimal(h[48:58], at + 48)
        start = at + 60
        end = start + length
        if end + length % 2 > size:
            raise ArchiveError(f"offset {at}: truncated member or missing pad")
        if length % 2:
            fp.seek(end)
            if fp.read(1) != b"\n":
                raise ArchiveError(f"offset {end}: expected newline padding")
        name = h[:16].rstrip(b" ")
        kind = "file"
        if name == b"//":
            if table is not None or length > 64 * 1024**2:
                raise ArchiveError(f"offset {at}: repeated or oversized GNU filename table")
            fp.seek(start)
            table = name_table(fp.read(length), start)
            kind = "names"
        elif name in (b"/", b"/SYM64/"):
            kind = "symbols"
        elif name.startswith(b"/"):
            ref = decimal(name[1:], at+1)
            if table is None or ref not in table:
                raise ArchiveError(f"offset {at}: unknown GNU filename-table offset {ref}")
            name = table[ref]
        elif name.startswith(b"#1/"):
            n = decimal(name[3:], at+3)
            if not 0 < n <= min(length, 1024*1024):
                raise ArchiveError(f"offset {at}: invalid BSD inline name length")
            fp.seek(start)
            name = fp.read(n).rstrip(b"\0")
            start += n
        else:
            name = name.removesuffix(b"/")
        if not name or b"\0" in name:
            raise ArchiveError(f"offset {at}: empty name or embedded NUL")
        if name in (b"__.SYMDEF", b"__.SYMDEF SORTED", b"__.SYMDEF_64", b"__.SYMDEF_64 SORTED"):
            kind = "symbols"
        counts[kind, name] += 1
        entries.append(dict(index=len(entries)+1, kind=kind,
                            name=name.decode("utf-8", errors="backslashreplace"),
                            name_hex=name.hex(), occurrence=counts[kind, name],
                            header_offset=at, data_offset=start, size=end-start))
        at = end + length % 2
    return entries


def extract(fp, entries, dest):
    dest.mkdir()  # the directory is reserved exclusively, even for an empty archive
    created = []
    try:
        for row in entries:
            if row["kind"] != "file":
                continue
            path = dest / f"member-{row['index']:06d}.bin"
            with path.open("xb") as out:
                created.append(path)
                row["sha256"] = digest(fp, row["data_offset"], row["size"], out)
            row["file"] = path.name
        manifest = dest / "manifest.json"
        with manifest.open("x", encoding="utf-8") as report:
            created.append(manifest)
            json.dump(entries, report, indent=2)
            report.write("\n")
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        dest.rmdir()
        raise


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command", required=True)
    ls = cmds.add_parser("list", help="list physical records, including special members")
    ls.add_argument("archive", type=Path)
    ls.add_argument("--json", action="store_true", help="include exact name bytes in hexadecimal")
    ls.add_argument("--hash", action="store_true", help="stream and hash each payload")
    ex = cmds.add_parser("extract", help="export ordinary members to a new directory plus manifest.json")
    ex.add_argument("archive", type=Path)
    ex.add_argument("directory", type=Path)
    args = cli.parse_args(argv)
    try:
        with args.archive.open("rb") as fp:
            entries = directory(fp)
            if args.command == "extract":
                extract(fp, entries, args.directory)
                print(f"{sum(e['kind']=='file' for e in entries)} members -> {args.directory}/manifest.json")
            else:
                if args.hash:
                    for row in entries:
                        row["sha256"] = digest(fp, row["data_offset"], row["size"])
                if args.json:
                    print(json.dumps(entries, indent=2))
                else:
                    print("INDEX   KIND      OFFSET       SIZE    OCC   NAME")
                    for r in entries:
                        print(f"{r['index']:>5}   {r['kind']:8}  {r['data_offset']:>8}  "
                              f"{r['size']:>9}  {r['occurrence']:>5}   "
                              f"{json.dumps(r['name'])} {r.get('sha256','')}".rstrip())
    except (OSError, ArchiveError) as error:
        cli.exit(2, f"ar-shelf: {error}\n")


if __name__ == "__main__":
    main()
