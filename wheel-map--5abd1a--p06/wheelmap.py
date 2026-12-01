#!/usr/bin/env python3
"""Inspect wheel RECORDs and colliding payload paths in an offline POSIX prefix."""
import argparse
import base64
import csv
import configparser
from collections import defaultdict
from email.parser import BytesHeaderParser
import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import stat
import sys
import zipfile
import zlib

CHUNK = 256 * 1024
CONTROL_LIMIT = 8 * 1024**2
MEMBER_LIMIT = 50_000
BYTE_LIMIT = 2 * 1024**3
ALGORITHMS = {"sha256", "sha384", "sha512", "sha3_256", "sha3_384", "sha3_512", "blake2b", "blake2s"}
READ_ERRORS = (ValueError, OSError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error, lzma.LZMAError, csv.Error, configparser.Error)


def path_ok(name):
    return (all(part not in ("", ".", "..") for part in name.split("/"))
            and "\\" not in name and not re.match(r"^[A-Za-z]:", name)
            and all(ord(ch) >= 32 and ord(ch) != 127 for ch in name))


def chunks(stream):
    while block := stream.read(CHUNK):
        yield block


def scheme_paths(version, split):
    library = f"lib/python{version}/site-packages"
    return {"purelib": library, "platlib": "lib64" + library[3:] if split else library,
            "scripts": "bin", "data": "", "headers": f"include/python{version}/{{distribution}}"}


def install_path(name, stem, root, layout, distribution):
    parts = name.split("/")
    scheme = root
    if parts[0] == stem + ".data":
        if len(parts) < 3 or parts[1] not in layout:
            raise ValueError("expected .data/<purelib|platlib|scripts|headers|data>/<file>")
        scheme = parts[1]
        parts = parts[2:]
    prefix = layout[scheme].replace("{distribution}", distribution)
    return scheme, "/".join(([prefix] if prefix else []) + parts)


def control(archive, members, name):
    if name not in members:
        raise ValueError(f"missing required member {name}")
    if members[name].file_size > CONTROL_LIMIT:
        raise ValueError(f"{name} exceeds {CONTROL_LIMIT} bytes")
    return archive.read(members[name])


def parse_record(data, error):
    records = {}
    reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    for row in reader:
        if len(row) != 3:
            error("record-columns", "", f"line {reader.line_num}: expected 3 CSV columns")
            continue
        name, tag, size = row
        if name in records:
            error("duplicate-record", name, f"line {reader.line_num}: repeated member")
            continue
        records[name] = (tag, size)
    return records


def script_claims(path, archive, members, dist_dir, layout, error):
    name = dist_dir + "/entry_points.txt"
    if name not in members:
        return []
    parser = configparser.ConfigParser(interpolation=None, delimiters=("=",), default_section=":")
    parser.optionxform = str
    try:
        parser.read_string(control(archive, members, name).decode("utf-8"))
    except READ_ERRORS as exc:
        error("entry-points", name, str(exc))
        return []
    claims = []
    for group in ("console_scripts", "gui_scripts"):
        if group not in parser:
            continue
        for command, target in parser[group].items():
            if "/" in command or not path_ok(command) or not target.strip():
                error("entry-point-name", name, f"invalid launcher declaration {command!r}")
                continue
            claims.append({"wheel": str(path), "member": name, "scheme": "scripts",
                           "destination": layout["scripts"] + "/" + command,
                           "group": group, "command": command, "target": target.strip(),
                           "sha256": None, "size": None})
    return claims


def inspect_wheel(path, layout):
    result = {"wheel": str(path), "archive_sha256": None, "files": 0, "verified": 0, "issues": []}
    inventory = []

    def error(code, member, detail):
        result["issues"].append({"code": code, "member": member, "detail": detail})

    try:
        with open(path, "rb") as file:
            archive_hash = hashlib.sha256()
            for block in chunks(file):
                archive_hash.update(block)
            result["archive_sha256"] = archive_hash.hexdigest()
            file.seek(0)
            with zipfile.ZipFile(file) as archive:
                infos = archive.infolist()
                if len(infos) > MEMBER_LIMIT or sum(info.file_size for info in infos) > BYTE_LIMIT:
                    raise ValueError("archive exceeds the entry or expanded-byte limit")
                members = {}
                for info in infos:
                    name = info.orig_filename
                    if not path_ok(name.removesuffix("/") if info.is_dir() else name):
                        error("invalid-path", name, "expected a canonical relative POSIX path")
                        continue
                    if info.is_dir():
                        continue
                    if name in members:
                        error("duplicate-member", name, "archive contains repeated file names")
                        continue
                    kind = stat.S_IFMT(info.external_attr >> 16)
                    if kind not in (0, stat.S_IFREG):
                        error("non-regular-member", name, "only regular payload files are supported")
                        continue
                    members[name] = info
                result["files"] = len(members)
                dist_dirs = {name.split("/", 1)[0] for name in members if "/" in name
                             and name.split("/", 1)[0].endswith(".dist-info")}
                if len(dist_dirs) != 1:
                    raise ValueError("expected exactly one top-level .dist-info directory")
                dist_dir = dist_dirs.pop()
                stem = dist_dir.removesuffix(".dist-info")
                metadata = BytesHeaderParser().parsebytes(control(archive, members, dist_dir + "/METADATA"))
                distribution = str(metadata.get("Name", ""))
                if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9._-]*[a-zA-Z0-9])?", distribution):
                    raise ValueError("missing or invalid METADATA Name")
                result.update(distribution=distribution, version=str(metadata.get("Version", "")))
                wheel = BytesHeaderParser().parsebytes(control(archive, members, dist_dir + "/WHEEL"))
                if wheel.get("Wheel-Version") != "1.0":
                    raise ValueError("only Wheel-Version 1.0 is supported")
                pure = str(wheel.get("Root-Is-Purelib", "")).lower()
                if pure not in ("true", "false"):
                    raise ValueError("WHEEL requires a Boolean Root-Is-Purelib")
                root = "purelib" if pure == "true" else "platlib"
                record = dist_dir + "/RECORD"
                records = parse_record(control(archive, members, record), error)
                for name in sorted(records.keys() - members.keys()):
                    error("missing-member", name, "listed in RECORD but missing from regular archive members")
                for name, info in sorted(members.items()):
                    previous = len(result["issues"])
                    row = records.get(name)
                    tag, size = row or ("", "")
                    signed = name in (record + ".jws", record + ".p7s")
                    expected = None
                    algorithm = None
                    if name == record:
                        if row != ("", ""):
                            error("self-record", name, "RECORD requires a row with empty hash and size")
                    elif signed:
                        if row is not None:
                            error("signature-record", name, "legacy signatures must be omitted from RECORD")
                    elif row is None:
                        error("unlisted-member", name, "archive file absent from RECORD")
                    else:
                        algorithm, separator, expected = tag.partition("=")
                        if algorithm not in ALGORITHMS or not separator:
                            error("unsupported-hash", name, f"missing or unsupported digest algorithm {algorithm!r}")
                            algorithm = None
                        if not re.fullmatch(r"[0-9]+", size) or size != str(info.file_size):
                            error("size-mismatch", name, f"RECORD size {size!r}, archive size {info.file_size}")
                    try:
                        actual = hashlib.sha256()
                        hasher = hashlib.new(algorithm) if algorithm and algorithm != "sha256" else actual
                        with archive.open(info) as member:
                            for block in chunks(member):
                                actual.update(block)
                                if hasher is not actual:
                                    hasher.update(block)
                        if algorithm:
                            measured = base64.urlsafe_b64encode(hasher.digest()).decode().rstrip("=")
                            if measured != expected:
                                error("hash-mismatch", name, f"expected {tag}, observed {algorithm}={measured}")
                        if algorithm and len(result["issues"]) == previous:
                            result["verified"] += 1
                        scheme, dest = install_path(name, stem, root, layout, distribution)
                        inventory.append({"wheel": str(path), "member": name, "scheme": scheme,
                                          "destination": dest, "sha256": actual.hexdigest(), "size": info.file_size})
                    except READ_ERRORS as exc:
                        error("member-error", name, str(exc))
                inventory.extend(script_claims(path, archive, members, dist_dir, layout, error))
    except READ_ERRORS as exc:
        error("wheel-error", "", str(exc))
    result["ok"] = not result["issues"]
    return result, inventory


def audit(paths, layout, show_inventory=False):
    wheels = []
    destinations = defaultdict(list)
    for path in sorted(set(map(str, paths))):
        wheel, entries = inspect_wheel(path, layout)
        wheels.append(wheel)
        for entry in entries:
            destinations[entry["destination"]].append(entry)
    # A payload file also prevents every descendant path from becoming a directory.
    descendants = defaultdict(list)
    for dest, owners in sorted(destinations.items()):
        parent = dest
        while "/" in parent:
            parent = parent.rsplit("/", 1)[0]
            if parent in destinations:
                descendants[parent].extend(owners)
    conflicts = []
    for dest, owners in sorted(destinations.items()):
        if len(owners) > 1:
            kind = "shared-identical" if len({o["sha256"] for o in owners}) == 1 else "different-content"
            if any("command" in owner for owner in owners):
                kind = "launcher-overlap"
            conflicts.append({"kind": kind, "destination": dest, "owners": owners})
        if dest in descendants:
            conflicts.append({"kind": "file-directory", "destination": dest,
                              "owners": owners + descendants[dest]})
    report = {"schema": 1, "layout": layout, "wheels": wheels, "conflicts": conflicts}
    if show_inventory:
        report["inventory"] = [owner for dest in sorted(destinations) for owner in destinations[dest]]
    report["ok"] = all(w["ok"] for w in wheels) and not conflicts
    return report


def describe(owner):
    if "command" in owner:
        return f"{owner['group']} {owner['command']!r} = {owner['target']!r}"
    return f"sha256={owner['sha256']}"


def render(report):
    for w in report["wheels"]:
        status = "OK" if w["ok"] else "INVALID"
        print(f"{status} {w['wheel']!r}  {w['verified']} verified / {w['files']} files")
        for issue in w["issues"]:
            print(f"  {issue['code']} {issue['member']!r}  {issue['detail']!r}")
    for conflict in report["conflicts"]:
        print(f"{conflict['kind']} {conflict['destination']!r}")
        for owner in conflict["owners"]:
            print(f"  {owner['wheel']!r} {owner['member']!r} -> {owner['destination']!r}  {describe(owner)}")
    for row in report.get("inventory", []):
        print(f"FILE {row['destination']!r} <- {row['wheel']!r} {row['member']!r}  {describe(row)}")
    print(f"{len(report['wheels'])} wheel(s), {len(report['conflicts'])} conflict(s)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheels", nargs="+", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--inventory", action="store_true", help="include every mapped file")
    parser.add_argument("--python", default=f"{sys.version_info.major}.{sys.version_info.minor}",
                        metavar="X.Y", help="Python version in the modeled prefix")
    parser.add_argument("--split-platlib", action="store_true", help="map platlib to lib64 instead of lib")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9]+\.[0-9]+", args.python):
        parser.error("--python expects major.minor")
    report = audit(args.wheels, scheme_paths(args.python, args.split_platlib), args.inventory)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        render(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
