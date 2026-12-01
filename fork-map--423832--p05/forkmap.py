#!/usr/bin/env python3
"""Audit AppleDouble fork ranges and companion names without extracting files."""
import argparse
from collections import Counter, defaultdict
from contextlib import nullcontext
from dataclasses import dataclass
from hashlib import sha256
import io
import json
import lzma
import os
from pathlib import Path
import stat
import struct
import sys
import unicodedata
import zipfile
import zlib

TYPES = {1: "Data fork", 2: "Resource fork", 3: "Real name", 4: "Comment",
         5: "Monochrome icon", 6: "Colour icon", 7: "File info (v1)",
         8: "File dates", 9: "Finder info", 10: "Macintosh file info",
         11: "ProDOS file info", 12: "MS-DOS file info", 13: "Short name",
         14: "AFP file info", 15: "Directory ID"}
MIB = 1024 * 1024


def parse_directory(blob, file_size):
    """Validate the directory before attributing any bytes to a resource fork."""
    result = {"size": file_size,
              "issues": [], "entries": []}
    issues = result["issues"]
    if len(blob) < 8:
        issues.append("truncated-header")
        return result
    magic, version = struct.unpack_from(">II", blob)
    result.update(magic=f"{magic:08x}", version=f"{version:08x}")
    if magic != 0x51607:
        issues.append("applesingle" if magic == 0x51600 else "wrong-magic")
        return result
    if version not in (0x10000, 0x20000):
        issues.append("unsupported-version")
        return result
    if len(blob) < 26:
        issues.append("truncated-header")
        return result
    count = int.from_bytes(blob[24:26], "big")
    table_end = 26 + 12 * count
    result.update(declared_entries=count, table_end=table_end, platform_hex=blob[8:24].hex())
    if table_end > len(blob):
        result["complete_descriptors"] = (len(blob) - 26) // 12
        issues.append("truncated-descriptors")
        return result
    entries = result["entries"]
    for i, (kind, start, size) in enumerate(struct.iter_unpack(">III", blob[26:table_end]), 1):
        end = start + size
        faults = []
        if kind in (0, 1):
            faults.append("invalid-id" if kind == 0 else "data-in-sidecar")
        if size and start < table_end:
            faults.append("inside-table")
        if end > file_size:
            faults.append("outside-file")
        entries.append({"index": i, "id": kind, "type": TYPES.get(kind, "Unassigned/private"),
                        "start": start, "end": end, "length": size, "issues": faults})

    frequency = Counter(entry["id"] for entry in entries)
    # Interval components can be found in O(n log n) even if every range coincides.
    ordered = sorted((e for e in entries if e["length"]), key=lambda e: e["start"])
    groups = []
    group = []
    end = 0
    for entry in ordered:
        if group and entry["start"] >= end:
            if len(group) > 1:
                groups.append(group)
            group = []
        end = max(end, entry["end"]) if group else entry["end"]
        group.append(entry)
    if len(group) > 1:
        groups.append(group)
    for number, overlapping in enumerate(groups, 1):
        for entry in overlapping:
            entry["issues"].append("overlap")
            entry["overlap_group"] = number
    for entry in entries:
        if frequency[entry["id"]] > 1:
            entry["issues"].append("duplicate-id")
    if any(entry["issues"] for entry in entries):
        issues.append("descriptor-fault")
    return result


def inspect_stream(handle, file_size):
    header = handle.read(26)
    if len(header) == 26 and header[:4] == bytes.fromhex("00051607"):
        length = 12 * int.from_bytes(header[24:26], "big")
        header += handle.read(length)
    result = parse_directory(header, file_size)
    resource = next((e for e in result["entries"] if e["id"] == 2 and not e["issues"]), None)
    whole_hash = sha256(header)
    fork_hash = sha256()
    consumed = len(header)
    for block in iter(lambda: handle.read(MIB), b""):
        end = consumed + len(block)
        whole_hash.update(block)
        if resource is not None:
            start_at = max(consumed, resource["start"])
            end_at = min(end, resource["end"])
            if start_at < end_at:
                fork_hash.update(memoryview(block)[start_at-consumed:end_at-consumed])
        consumed = end
    if consumed != file_size:
        raise ValueError("sidecar size changed")
    result["sidecar_sha256"] = whole_hash.hexdigest()
    if resource is not None:
        resource["sha256"] = fork_hash.hexdigest()
    return result


def parse_header(blob):
    return inspect_stream(io.BytesIO(blob), len(blob))


@dataclass
class Member:
    name: str
    kind: str
    size: int = 0
    locator: object = None


def normalized(name):
    """Use archive-relative POSIX components and keep case and Unicode intact."""
    if name.startswith("/") or "\\" in name:
        return None
    parts = [p for p in name.split("/") if p and p != "."]
    if not parts or ".." in parts or (len(parts[0]) > 1 and parts[0][1] == ":"):
        return None
    return "/".join(parts)


def companion(name):
    parts = name.split("/")
    if not parts[-1].startswith("._"):
        return None
    if parts[0] == "__MACOSX":
        parts = parts[1:]
    parts[-1] = parts[-1][2:]
    return "/".join(parts) if parts[-1] not in ("", ".", "..") else ""


def inventory(root, archive, findings):
    members = []
    if archive is not None:
        for info in archive.infolist():
            name = normalized(info.filename)
            if name is None:
                findings.append({"path": info.filename, "issue": "nonrelative-name"})
                continue
            unix_kind = stat.S_IFMT(info.external_attr >> 16) if info.create_system == 3 else 0
            if unix_kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                kind = "link-or-special"
            else:
                kind = "directory" if info.is_dir() or unix_kind == stat.S_IFDIR else "file"
            members.append(Member(name, kind, info.file_size, info))
    else:
        def on_error(exc):
            findings.append({"path": os.path.relpath(exc.filename, root), "issue": "unreadable-directory"})

        for base, dirs, files in os.walk(root, followlinks=False, onerror=on_error):
            for leaf in sorted(dirs + files):
                path = Path(base, leaf)
                name = path.relative_to(root).as_posix()
                try:
                    attr = path.lstat()
                except OSError:
                    findings.append({"path": name, "issue": "unreadable-member"})
                    continue
                kind = ("file" if stat.S_ISREG(attr.st_mode) else "directory"
                        if stat.S_ISDIR(attr.st_mode) else "link-or-special")
                members.append(Member(name, kind, attr.st_size if kind == "file" else 0, path))
    return members


def stream(member, archive):
    if archive is not None:
        return archive.open(member.locator)
    fd = os.open(member.locator, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    handle = os.fdopen(fd, "rb")
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        handle.close()
        raise ValueError("member is no longer a regular file")
    return handle


def audit(root, archive, hash_data, limit):
    findings = []
    members = inventory(root, archive, findings)
    candidates = []
    targets = defaultdict(list)
    implicit_dirs = set()
    for m in members:
        parent = m.name.rpartition("/")[0]
        while parent and parent not in implicit_dirs:
            implicit_dirs.add(parent)
            parent = parent.rpartition("/")[0]
        key = companion(m.name)
        if key is not None and m.kind != "directory":
            candidates.append((m, key))
        else:
            targets[m.name].append(m)
    for name in implicit_dirs:
        if not any(m.kind == "directory" for m in targets[name]):
            targets[name].append(Member(name, "directory"))

    def portable_key(name):
        return unicodedata.normalize("NFC", name).casefold()

    possible = defaultdict(list)
    for name in targets:
        possible[portable_key(name)].append(name)
    claims = Counter(key for _, key in candidates)
    occurrences = Counter()
    sidecars = []
    read_errors = (OSError, ValueError, RuntimeError, zipfile.BadZipFile, EOFError, zlib.error, lzma.LZMAError)
    for m, target in sorted(candidates, key=lambda pair: pair[0].name):
        occurrences[m.name] += 1
        matches = targets.get(target, [])
        if claims[target] > 1 or len(matches) > 1:
            pairing = "ambiguous"
        elif not target or not matches:
            pairing = "orphan"
        elif matches[0].kind == "link-or-special":
            pairing = "unavailable"
        else:
            pairing = "paired"
        row = {"sidecar": m.name, "occurrence": occurrences[m.name], "target": target,
               "pairing": pairing, "size": m.size, "issues": [], "entries": []}
        if m.kind != "file":
            row["issues"].append("sidecar-not-regular")
        elif limit and m.size > limit:
            row["issues"].append("sidecar-size-limit")
        else:
            try:
                with stream(m, archive) as f:
                    row.update(inspect_stream(f, m.size))
            except read_errors:
                row["issues"].append("sidecar-read-failed")
        alternatives = sorted(n for n in possible[portable_key(target)] if n != target)
        if alternatives:
            row["name_alternatives"] = alternatives
            row["issues"].append("case-or-normalization-variant")
        if pairing == "paired":
            data = matches[0]
            row["target_kind"] = data.kind
            if data.kind == "file":
                row["data_size"] = data.size
                if hash_data:
                    try:
                        with stream(data, archive) as f:
                            digest = sha256()
                            total = 0
                            for block in iter(lambda: f.read(MIB), b""):
                                total += len(block)
                                digest.update(block)
                            if total != data.size:
                                raise ValueError("size changed")
                            row["data_sha256"] = digest.hexdigest()
                    except read_errors:
                        row["issues"].append("data-read-failed")
        sidecars.append(row)
    summary = dict.fromkeys(("paired", "orphan", "ambiguous", "unavailable"), 0)
    summary.update(Counter(s["pairing"] for s in sidecars))
    summary.update(sidecars=len(sidecars), attention=len(findings) + sum(
        bool(s["issues"]) or s["pairing"] != "paired" for s in sidecars))
    return {"schema": "fork-map/1", "hash_data": hash_data, "sidecar_limit": limit,
            "summary": summary, "input_issues": sorted(findings, key=lambda f: (f["path"], f["issue"])),
            "sidecars": sidecars}


def scan(source, hash_data=False, limit=0):
    source = Path(source)
    if source.is_symlink():
        raise ValueError("choose the source directory or ZIP itself")
    if not source.is_dir() and not source.is_file():
        raise ValueError("source must be a directory or regular ZIP file")
    context = nullcontext(None) if source.is_dir() else zipfile.ZipFile(source)
    with context as archive:
        return audit(source, archive, hash_data, limit)


def quoted(name):
    return json.dumps(name, ensure_ascii=True)


def render(report):
    s = report["summary"]
    print(f"Fork Map   {s['sidecars']} sidecar(s)   {s['paired']} paired   {s['attention']} to review")
    for finding in report["input_issues"]:
        print(f"  ! {quoted(finding['path'])}  {finding['issue']}")
    for row in report["sidecars"]:
        print(f"\n{row['pairing'].upper():11} {quoted(row['sidecar'])}  ->  {quoted(row['target'])}")
        if row.get("target_kind"):
            print(f"  Target    {row['target_kind']}  {row.get('data_sha256', '')}".rstrip())
        if row["issues"]:
            print("  Review    " + ", ".join(row["issues"]))
        if row.get("name_alternatives"):
            print("  Names     " + ", ".join(quoted(n) for n in row["name_alternatives"]))
        for e in row["entries"]:
            info = ", ".join(e["issues"]) or e.get("sha256", "")
            print(f"  {e['id']:>3}  {e['type']:<19} [{e['start']}, {e['end']})  {e['length']} B  {info}".rstrip())


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("scan", help="audit a directory or ZIP without extracting")
    cmd.add_argument("source", type=Path)
    cmd.add_argument("--json", action="store_true", help="write a machine-readable report to stdout")
    cmd.add_argument("--hash-data", action="store_true", help="also hash each uniquely paired regular data file")
    cmd.add_argument("--max-sidecar-mib", type=int, default=0, metavar="MiB",
                     help="skip sidecars larger than this size (default 0: stream all sizes)")
    cmd.add_argument("--strict", action="store_true", help="exit 1 when any item needs review")
    args = cli.parse_args(argv)
    if args.max_sidecar_mib < 0:
        cli.error("--max-sidecar-mib must be nonnegative")
    try:
        report = scan(args.source, args.hash_data, args.max_sidecar_mib*MIB)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=True))
        else:
            render(report)
        return int(args.strict and report["summary"]["attention"] > 0)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"fork-map: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
