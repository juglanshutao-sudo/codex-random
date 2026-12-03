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


def unquote(line, counts):
    if line.startswith(b">") and QUOTE.match(line):
        counts["unquoted"] += 1
        line = line[1:]
    stamp(line, counts)
    return line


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
                    view = unquote(line, counts)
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
    return obj


def unexpected(folder, manifest):
    expected = {r["file"] for r in manifest["messages"]}
    return sorted(p.name for p in folder.iterdir() if p.suffix.lower() == ".eml" and p.name not in expected)


def check_record(folder, row, emit):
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
    need(eml.as_dict() == row["eml"],
         f"{label}: EML bytes or SHA-256 changed, found {eml.size} bytes / {eml.hash.hexdigest()}")
    need(counts == row["lines"], f"{label}: line counts changed")
    need(record.as_dict() == row["record"], f"{label}: envelope or record SHA-256 changed")


def walk(folder, manifest, output=None):
    archive = CountHash()

    def emit(block):
        archive.add(block)
        if output is not None:
            output.write(block)

    for row in manifest["messages"]:
        check_record(folder, row, emit)
    need(archive.as_dict() == manifest["archive"], "archive SHA-256 changed; restore the trusted manifest")


def audit(folder, manifest, original):
    rebuilt = CountHash()
    issues = []
    ok = 0
    for row in manifest["messages"]:
        try:
            check_record(folder, row, rebuilt.add)
            ok += 1
        except (OSError, SpoolError) as exc:
            issues.append({"file": row["file"], "ordinal": row["ordinal"], "offset": row["offset"],
                           "length": row["record"]["bytes"], "expected_eml": row["eml"], "detail": str(exc)})
    extra = unexpected(folder, manifest)
    assembly = "incomplete" if issues else "verified" if rebuilt.as_dict() == manifest["archive"] else "mismatch"
    source = {"status": "unchecked"}
    if original is not None:
        try:
            source_check(original, manifest["archive"])
            source = {"status": "verified"}
        except (SpoolError, OSError) as exc:
            source = {"status": "failed", "detail": str(exc)}
    return {"ok": assembly == "verified" and not extra and source["status"] != "failed",
            "checked": len(manifest["messages"]), "verified_messages": ok, "issues": issues,
            "unexpected_eml": extra, "reassembled_archive": assembly, "original": source}


def print_audit(report):
    print(f"Messages verified: {report['verified_messages']} / {report['checked']}")
    for issue in report["issues"]:
        print(f"  {issue['file']} [{issue['offset']}, {issue['offset'] + issue['length']}): {issue['detail']}")
    for path in report["unexpected_eml"]:
        print(f"  unexpected EML: {path!r}")
    print(f"Reassembled archive: {report['reassembled_archive']}")
    source = report["original"]
    print("Original:", source["status"], source.get("detail", ""))


def source_check(path, expected):
    digest = CountHash()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.add(block)
    need(digest.as_dict() == expected, f"{path}: original differs, SHA-256 {digest.hash.hexdigest()}")


@contextlib.contextmanager
def new_output(dest):
    need(not os.path.lexists(dest), f"output exists: {dest}; choose an unused destination")
    output = tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".spool-", delete=False)
    stage = Path(output.name)
    try:
        with output:
            yield output
        os.link(stage, dest)
    finally:
        stage.unlink(missing_ok=True)


def pack(folder, manifest, dest):
    with new_output(dest) as out:
        walk(folder, manifest, out)


def locate(manifest, ordinal, offset):
    rows = manifest["messages"]
    if ordinal is not None:
        need(1 <= ordinal <= len(rows), f"message {ordinal} outside 1..{len(rows)}")
        return rows[ordinal - 1]
    need(0 <= offset < manifest["archive"]["bytes"], f"byte offset {offset} outside archive")
    low, high = 0, len(rows)
    while low + 1 < high:
        mid = (low + high) // 2
        if rows[mid]["offset"] <= offset:
            low = mid
        else:
            high = mid
    return rows[low]


def check_source_index(stream, manifest):
    """Hash the full snapshot and confirm every indexed start against physical lines."""
    rows = iter(manifest["messages"])
    next_row = next(rows, None)
    boundaries_match = True
    digest = CountHash()
    marker = b"\nFrom "
    tail = b"\n"  # Allows the first record at offset zero.
    while block := stream.read(1024 * 1024):
        window = tail + block
        base = digest.size - len(tail)
        digest.add(block)
        pos = window.find(marker)
        while pos >= 0:
            if next_row is None or next_row["offset"] != base + pos + 1:
                boundaries_match = False
            next_row = next(rows, None)
            pos = window.find(marker, pos + len(marker))
        tail = window[-(len(marker) - 1):]
    need(digest.as_dict() == manifest["archive"], f"original differs, SHA-256 {digest.hash.hexdigest()}")
    need(boundaries_match and next_row is None, "manifest record boundaries differ from the original")


def extract_record(stream, row, out):
    stream.seek(row["offset"])
    length = row["record"]["bytes"]
    expected = base64.b64decode(row["envelope_b64"])
    envelope = stream.readline(len(expected) + 1)
    label = f"message {row['ordinal']} at offset {row['offset']}"
    need(envelope == expected, f"{label}: original envelope differs")
    record, eml, counts = CountHash(), CountHash(), line_counts()
    record.add(envelope)
    while record.size < length:
        line = stream.readline(length - record.size)
        need(line, f"{label}: original record was truncated")
        record.add(line)
        view = unquote(line, counts)
        eml.add(view)
        out.write(view)
    need(record.as_dict() == row["record"], f"{label}: original record SHA-256 differs")
    need(eml.as_dict() == row["eml"], f"{label}: extracted EML SHA-256 differs")
    need(counts == row["lines"], f"{label}: extracted EML line counts differ")


def source_stamp(stream):
    info = os.fstat(stream.fileno())
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def recover(folder, manifest, args):
    row = locate(manifest, args.message, args.offset)
    need(not args.dest.resolve().is_relative_to(folder.resolve()), "choose a destination outside the source bundle")
    need(args.source.is_file(), f"{args.source}: a static, seekable source file is required")
    if args.source_sha256 is not None:
        pin = args.source_sha256.lower()
        need(DIGEST.fullmatch(pin), "expected 64 hex digits for --source-sha256")
        need(pin == manifest["archive"]["sha256"], "trusted source SHA-256 differs from manifest")
    with args.source.open("rb") as stream, new_output(args.dest) as out:
        before = source_stamp(stream)
        check_source_index(stream, manifest)
        extract_record(stream, row, out)
        need(source_stamp(stream) == before, "original changed during recovery; retry with a static snapshot")
    end = row["offset"] + row["record"]["bytes"]
    print(f"recovered {row['file']} from [{row['offset']}, {end}) to {args.dest}")
    print(f"EML: {row['eml']['bytes']} bytes | SHA-256 {row['eml']['sha256']}")
    print(f"source: {summary(manifest)}")


def summary(manifest):
    a = manifest["archive"]
    return f"{len(manifest['messages'])} messages | {a['bytes']} bytes | SHA-256 {a['sha256']}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("split", help="write standalone EML files and a manifest into a new directory")
    s.add_argument("source", type=Path)
    s.add_argument("folder", type=Path)
    for name, help_text in [("inspect", "list manifest records and byte ranges"), ("verify", "reconstruct in memory one line at a time and verify"), ("audit", "report all damaged or missing EML files"), ("pack", "write a verified copy to a new file")]:
        s = sub.add_parser(name, help=help_text)
        s.add_argument("folder", type=Path)
        if name == "audit":
            s.add_argument("--json", action="store_true", help="write the audit report as JSON")
        if name in ("verify", "audit"):
            s.add_argument("--against", type=Path, help="also compare with this original mboxrd")
        if name == "pack":
            s.add_argument("dest", type=Path)
    s = sub.add_parser("recover", help="recover one verified EML to a new file outside the bundle")
    s.add_argument("folder", type=Path, help="directory containing the original manifest")
    s.add_argument("source", type=Path, help="trusted mboxrd snapshot")
    s.add_argument("dest", type=Path, help="new EML path")
    selector = s.add_mutually_exclusive_group(required=True)
    selector.add_argument("--message", type=int, help="1-based message ordinal")
    selector.add_argument("--offset", type=int, help="any 0-based original byte offset inside the record")
    s.add_argument("--source-sha256", help="additionally require an independently recorded original digest")
    args = p.parse_args(argv)
    try:
        if args.action == "split":
            result = split(args.source, args.folder)
        else:
            result = load(args.folder)
            if args.action == "recover":
                recover(args.folder, result, args)
                return 0
            if args.action == "audit":
                report = audit(args.folder, result, args.against)
                if args.json:
                    print(json.dumps(report, indent=2))
                else:
                    print_audit(report)
                return 0 if report["ok"] else 1
            extra = unexpected(args.folder, result)
            if extra:
                raise SpoolError(f"unexpected message file: {extra[0]}; move it out and retry")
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
