#!/usr/bin/env python3
"""Split and reconstruct an mboxrd stream without decoding its message content."""
import argparse
import base64
import binascii
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


FORMAT = "envelope-spool/mboxrd-1"
QUOTE = re.compile(rb"^>*From ")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")


class SpoolError(ValueError):
    pass


class CountHash:
    def __init__(self):
        self.size = 0
        self.hash = hashlib.sha256()

    def add(self, block):
        self.size += len(block)
        self.hash.update(block)

    def as_dict(self):
        return {"bytes": self.size, "sha256": self.hash.hexdigest()}


def filename(number):
    return f"{number:06d}.eml"


def stamp(line, counts):
    if line.endswith(b"\r\n"):
        counts["crlf"] += 1
    elif line.endswith(b"\n"):
        counts["lf"] += 1
    else:
        counts["unterminated"] += 1


def line_counts():
    return {"lf": 0, "crlf": 0, "unterminated": 0, "unquoted": 0}


def split(source, folder):
    folder.mkdir(mode=0o700)
    created = []
    records = []
    archive = CountHash()
    envelope = None
    handle = None

    def finish():
        if handle is not None:
            handle.close()
            records.append({
                "ordinal": len(records) + 1, "file": Path(handle.name).name,
                "offset": offset, "envelope_b64": base64.b64encode(envelope).decode("ascii"),
                "eml": eml.as_dict(), "record": record.as_dict(), "lines": counts,
            })

    try:
        with source.open("rb") as stream:
            for line in stream:
                if line.startswith(b"From "):
                    finish()
                    offset = archive.size
                    envelope = line
                    name = folder / filename(len(records) + 1)
                    handle = name.open("xb")
                    created.append(name)
                    eml, record, counts = CountHash(), CountHash(), line_counts()
                elif handle is None:
                    raise SpoolError("offset 0: expected an mboxrd 'From ' envelope; check the format or remove a preamble in a copy")
                else:
                    quoted = line.startswith(b">") and QUOTE.match(line)
                    view = line[1:] if quoted else line
                    counts["unquoted"] += int(bool(quoted))
                    stamp(view, counts)
                    handle.write(view)
                    eml.add(view)
                record.add(line)
                archive.add(line)
        finish()
        manifest = {"format": FORMAT, "archive": archive.as_dict(), "messages": records}
        # The manifest appears only after all message files have closed successfully.
        stage = folder / ".manifest.tmp"
        with stage.open("x", encoding="utf-8", newline="\n") as output:
            created.append(stage)
            json.dump(manifest, output, indent=2)
            output.write("\n")
        os.link(stage, folder / "manifest.json")
        stage.unlink()
        return manifest
    except BaseException:
        if handle is not None:
            handle.close()
        for path in reversed(created):
            path.unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            folder.rmdir()
        raise


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SpoolError(f"duplicate manifest key {key!r}")
        result[key] = value
    return result


def need(ok, message):
    if not ok:
        raise SpoolError(message)


def number(value):
    return type(value) is int and value >= 0


def hash_spec(value):
    return (isinstance(value, dict) and number(value.get("bytes")) and
            isinstance(value.get("sha256"), str) and DIGEST.fullmatch(value["sha256"]))


def regular(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        raise SpoolError(f"missing {path.name}; restore this file from the original split") from None
    need(stat.S_ISREG(mode), f"{path.name}: expected a regular file")


def load(folder):
    manifest = folder / "manifest.json"
    regular(manifest)
    with manifest.open(encoding="utf-8") as stream:
        obj = json.load(stream, object_pairs_hook=unique_keys)
    need(isinstance(obj, dict) and obj.get("format") == FORMAT, "unsupported manifest format")
    need(hash_spec(obj.get("archive")), "invalid archive size or SHA-256")
    messages = obj.get("messages")
    need(isinstance(messages, list), "invalid message list")
    offset = 0
    for i, row in enumerate(messages, 1):
        tag = f"message {i}"
        need(isinstance(row, dict) and number(row.get("ordinal")) and row["ordinal"] == i
             and row.get("file") == filename(i), f"{tag}: invalid order or filename")
        need(number(row.get("offset")) and row["offset"] == offset, f"{tag}: noncontiguous offset")
        need(hash_spec(row.get("eml")) and hash_spec(row.get("record")), f"{tag}: invalid sizes or SHA-256")
        need(isinstance(row.get("envelope_b64"), str), f"{tag}: invalid envelope")
        try:
            envelope = base64.b64decode(row["envelope_b64"], validate=True)
        except (binascii.Error, ValueError) as exc:
            raise SpoolError(f"{tag}: invalid envelope base64") from exc
        need(envelope.startswith(b"From ") and b"\n" not in envelope[:-1], f"{tag}: invalid envelope line")
        if not envelope.endswith(b"\n"):
            need(i == len(messages) and row["eml"]["bytes"] == 0, f"{tag}: unterminated envelope inside archive")
        counts = row.get("lines")
        need(isinstance(counts, dict) and counts.keys() == line_counts().keys() and
             all(number(v) for v in counts.values()), f"{tag}: invalid line counts")
        need(row["record"]["bytes"] == len(envelope) + row["eml"]["bytes"] + counts["unquoted"],
             f"{tag}: inconsistent record size")
        offset += row["record"]["bytes"]
    need(offset == obj["archive"]["bytes"], "inconsistent archive size")
    expected = {r["file"] for r in messages}
    extra = sorted(p.name for p in folder.iterdir() if p.suffix.lower() == ".eml" and p.name not in expected)
    need(not extra, f"unexpected message file: {extra[0] if extra else ''}; move it out and retry")
    return obj


def walk(folder, manifest, output=None):
    archive = CountHash()

    def emit(block):
        archive.add(block)
        if output is not None:
            output.write(block)

    for row in manifest["messages"]:
        path = folder / row["file"]
        regular(path)
        record, eml, counts = CountHash(), CountHash(), line_counts()
        envelope = base64.b64decode(row["envelope_b64"])
        record.add(envelope)
        emit(envelope)
        with path.open("rb") as stream:
            for line in stream:
                eml.add(line)
                stamp(line, counts)
                if QUOTE.match(line):
                    counts["unquoted"] += 1
                    record.add(b">")
                    emit(b">")
                record.add(line)
                emit(line)
        label = f"{path.name} (archive offset {row['offset']})"
        need(eml.as_dict() == row["eml"], f"{label}: EML bytes or SHA-256 changed; recover this message from the original")
        need(counts == row["lines"], f"{label}: line counts changed")
        need(record.as_dict() == row["record"], f"{label}: envelope or record SHA-256 changed")
    need(archive.as_dict() == manifest["archive"], "archive SHA-256 changed; restore the trusted manifest")


def source_check(path, expected):
    digest = CountHash()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.add(block)
    need(digest.as_dict() == expected, f"{path}: original differs, SHA-256 {digest.hash.hexdigest()}")


def pack(folder, manifest, dest):
    need(not os.path.lexists(dest), f"output exists: {dest}; choose an unused destination")
    with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".spool-", delete=False) as out:
        stage = Path(out.name)
    try:
        with stage.open("wb") as out:
            walk(folder, manifest, out)
        os.link(stage, dest)
    finally:
        stage.unlink(missing_ok=True)


def summary(manifest):
    a = manifest["archive"]
    return f"{len(manifest['messages'])} messages | {a['bytes']} bytes | SHA-256 {a['sha256']}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("split", help="write standalone EML files and a manifest into a new directory")
    s.add_argument("source", type=Path)
    s.add_argument("folder", type=Path)
    for name, help_text in [("inspect", "list manifest records and byte ranges"), ("verify", "reconstruct in memory one line at a time and verify"), ("pack", "write a verified copy to a new file")]:
        s = sub.add_parser(name, help=help_text)
        s.add_argument("folder", type=Path)
        if name == "verify":
            s.add_argument("--against", type=Path, help="also compare with this original mboxrd")
        if name == "pack":
            s.add_argument("dest", type=Path)
    args = p.parse_args(argv)
    try:
        if args.action == "split":
            result = split(args.source, args.folder)
        else:
            result = load(args.folder)
            if args.action == "verify":
                walk(args.folder, result)
                if args.against is not None:
                    source_check(args.against, result["archive"])
            elif args.action == "pack":
                pack(args.folder, result, args.dest)
            else:
                print("EML         OFFSET   RECORD  QUOTED   CRLF     LF   TAIL")
                for row in result["messages"]:
                    c = row["lines"]
                    print(f"{row['file']:11} {row['offset']:6} {row['record']['bytes']:8} "
                          f"{c['unquoted']:7} {c['crlf']:6} {c['lf']:6} {c['unterminated']:6}")
        print(f"{args.action}: {summary(result)}")
    except (OSError, ValueError, RecursionError) as exc:
        print(f"spool: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
