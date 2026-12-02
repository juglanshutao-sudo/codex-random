"""Inspect self-contained SysV/GNU and BSD ar files. Python 3.10+."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import stat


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


def select_member(entries, index, name_hex, name, occurrence):
    if index is not None:
        if occurrence is not None:
            raise ArchiveError("--occurrence applies only to a member name")
        matches = [row for row in entries if row["index"] == index and row["kind"] == "file"]
    else:
        if occurrence is None or occurrence < 1:
            raise ArchiveError("specify a positive --occurrence with a member name")
        if name_hex is not None:
            if not re.fullmatch(r"(?:[0-9a-fA-F]{2})+", name_hex):
                raise ArchiveError("--name-hex requires one or more hexadecimal byte pairs")
            key = name_hex.lower()
        else:
            try:
                key = name.encode("utf-8").hex()
            except UnicodeEncodeError as exc:
                raise ArchiveError("use --name-hex for raw name bytes") from exc
        matches = [row for row in entries if row["kind"] == "file"
                   and row["name_hex"] == key and row["occurrence"] == occurrence]
    if len(matches) != 1:
        raise ArchiveError("no ordinary member matches the supplied identifier")
    return matches[0]


def extract_one(fp, row, dest):
    # Exclusive creation also protects the archive itself and its hard links.
    out = dest.open("xb")
    try:
        with out:
            return digest(fp, row["data_offset"], row["size"], out)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


def verify(fp, entries, dest):
    """Verify the full export, using the supplied original as its authority."""
    if not dest.is_dir():
        raise ArchiveError("expected an export directory")
    manifest = dest / "manifest.json"
    if not stat.S_ISREG(manifest.lstat().st_mode):
        raise ArchiveError("manifest is not a regular file")
    try:
        rows = json.loads(manifest.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ArchiveError("manifest contains invalid JSON") from exc
    if not isinstance(rows, list) or len(rows) != len(entries):
        raise ArchiveError("manifest record count differs from archive")
    expected = {manifest.name}
    verified = 0
    for entry, saved in zip(entries, rows):
        label = f"member {entry['index']}"
        if not isinstance(saved,dict):
            raise ArchiveError(f"{label}: expected manifest record")
        # Never use a path supplied by a copied or edited manifest.
        reference = dict(entry)
        if entry["kind"] == "file":
            filename = f"member-{entry['index']:06d}.bin"
            expected.add(filename)
            exported = dest / filename
            actual_stat = exported.lstat()
            if not stat.S_ISREG(actual_stat.st_mode) or actual_stat.st_size != entry["size"]:
                raise ArchiveError(f"{label}: file type or length disagrees with archive")
            original_hash = digest(fp, entry["data_offset"], entry["size"])
            with exported.open("rb") as payload:
                if digest(payload, 0, entry["size"]) != original_hash:
                    raise ArchiveError(f"{label}: exported payload differs from archive")
            reference.update(file=filename, sha256=original_hash)
            verified += 1
        if (reference != saved or any(type(v) is not type(saved[k]) for k,v in reference.items())):
            raise ArchiveError(f"{label}: manifest differs from archive")
    extra = sorted(path.name for path in dest.iterdir() if path.name not in expected)
    if extra:
        raise ArchiveError(f"unexpected directory entry: {extra[0]!r}")
    return verified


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
    pick = cmds.add_parser("pick", help="extract exactly one ordinary member into a new file")
    pick.add_argument("archive", type=Path)
    pick.add_argument("output", type=Path)
    key = pick.add_mutually_exclusive_group(required=True)
    key.add_argument("--index", type=int, help="physical index shown by list, starting at 1")
    key.add_argument("--name", help="exact UTF-8 name, used with --occurrence")
    key.add_argument("--name-hex", help="exact filename bytes in hexadecimal, used with --occurrence")
    pick.add_argument("--occurrence", type=int, help="1-based occurrence of the exact name")
    check = cmds.add_parser("verify", help="compare a complete export and its manifest to the original archive")
    check.add_argument("archive", type=Path)
    check.add_argument("directory", type=Path)
    args = cli.parse_args(argv)
    try:
        with args.archive.open("rb") as fp:
            entries = directory(fp)
            if args.command == "extract":
                extract(fp, entries, args.directory)
                print(f"{sum(e['kind']=='file' for e in entries)} members -> {args.directory}/manifest.json")
            elif args.command == "pick":
                row = select_member(entries, args.index, args.name_hex, args.name, args.occurrence)
                checksum = extract_one(fp, row, args.output)
                print(json.dumps({"index": row["index"], "size": row["size"], "sha256": checksum}))
            elif args.command == "verify":
                count = verify(fp, entries, args.directory)
                print(json.dumps({"verified": True, "members": count, "records": len(entries)}))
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
