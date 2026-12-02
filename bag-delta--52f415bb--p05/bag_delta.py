#!/usr/bin/env python3
"""Read-only reconciliation of two local BagIt 1.0 payloads."""
import argparse
import codecs
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

ALGOS = {"sha256", "sha512", "sha1", "md5"}
MANIFEST = re.compile(r"(tag)?manifest-([a-z0-9]+)\.txt")
LINE = re.compile(r"([a-fA-F0-9]+)[ \t]+(.+)")
ESCAPE = re.compile(r"%(25|0a|0d)", re.I)
DECODE = {"25": "%", "0a": "\n", "0d": "\r"}


def inventory(root):
    if not root.is_dir() or root.is_symlink():
        raise ValueError("input must be a local directory")
    if not (root / "data").is_dir():
        raise ValueError("missing data directory")

    def reraise(error):
        raise error

    files = set()
    for directory, folders, names in os.walk(root, onerror=reraise):
        for name in folders + names:
            path = Path(directory, name)
            mode = path.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise ValueError(f"unsupported filesystem object {str(path.relative_to(root))!r}")
            if stat.S_ISREG(mode):
                files.add(path.relative_to(root).as_posix())
    return files


def read_encoding(path):
    raw = path.read_text(encoding="utf-8")
    match = re.fullmatch(r"BagIt-Version: 1\.0\nTag-File-Character-Encoding: ([\w.-]+)\n?", raw)
    if not match:
        raise ValueError("unsupported or malformed BagIt 1.0 declaration")
    encoding = match[1]
    codecs.lookup(encoding)
    return encoding


def decode_path(wire, is_tag):
    if re.search(r"%(?!25|0a|0d)", wire, re.I):
        raise ValueError("unsupported BagIt path escape")
    name = ESCAPE.sub(lambda m: DECODE[m[1].lower()], wire)
    if "\0" in name or any(part in {"", ".", ".."} for part in name.split("/")):
        raise ValueError("invalid path component")
    if (name.startswith("data/") == is_tag or name == "data"
            or is_tag and MANIFEST.fullmatch(name) and name.startswith("tagmanifest-")):
        raise ValueError("path outside manifest scope")
    return name


def read_manifest(path, algo, is_tag, encoding, errors):
    entries = {}
    hex_length = hashlib.new(algo).digest_size * 2
    with path.open(encoding=encoding, newline=None) as stream:
        for lineno, line in enumerate(stream, 1):
            try:
                match = LINE.fullmatch(line.removesuffix("\n"))
                if not match or len(match[1]) != hex_length:
                    raise ValueError("malformed checksum or entry")
                name = decode_path(match[2], is_tag)
                if name in entries:
                    raise ValueError(f"duplicate path {name!r}")
                entries[name] = match[1].lower()
            except ValueError as error:
                errors.append(f"{path.name}:{lineno}: {error}")
    return entries


def read_fetch(path, encoding, errors):
    """Read local materialization requirements without contacting a URI."""
    entries = {}
    with path.open(encoding=encoding) as stream:
        for lineno, line in enumerate(stream, 1):
            try:
                match = re.fullmatch(r"([^ \t]+)[ \t]+(-|[0-9]+)[ \t]+(.+)", line.rstrip("\n"))
                if not match or not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", match[1]):
                    raise ValueError("expected absolute URI, byte length or -, and payload path")
                name = decode_path(match[3], False)
                limit = None if match[2] == "-" else int(match[2])
                if name in entries and entries[name] is not None:
                    if limit is not None and entries[name] != limit:
                        raise ValueError(f"conflicting lengths for {name!r}")
                else:
                    entries[name] = limit
            except ValueError as error:
                errors.append(f"fetch.txt:{lineno}: {error}")
    return entries


def hash_file(path, algorithms):
    hashes = {algo: hashlib.new(algo) for algo in algorithms}
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            for hasher in hashes.values():
                hasher.update(block)
        after = os.fstat(stream.fileno())
    for attr in ("st_size", "st_mtime_ns", "st_ctime_ns"):
        if getattr(before, attr) != getattr(after, attr):
            raise ValueError(f"file changed during hashing: {str(path)!r}")
    return {a: h.hexdigest() for a, h in hashes.items()}, before.st_size


def inspect(root, sizes=None):
    errors = []
    claims = defaultdict(dict)
    payload = {}
    tags = {}
    size = 0
    algorithms = set()
    try:
        files = inventory(root)
        encoding = read_encoding(root / "bagit.txt")
        manifests = sorted(p for p in files if "/" not in p and p.startswith(("manifest-", "tagmanifest-")) and p.endswith(".txt"))
        primary = {p for p in manifests if p.startswith("manifest-")}
        if not primary:
            errors.append("missing payload manifest")
        payload_paths = {p for p in files if p.startswith("data/")}
        fetch = read_fetch(root / "fetch.txt", encoding, errors) if "fetch.txt" in files else {}
        for missing in sorted(fetch.keys() - payload_paths):
            errors.append(f"fetch.txt: missing local payload {missing!r}")
        for name in manifests:
            match = MANIFEST.fullmatch(name)
            if not match or match[2] not in ALGOS:
                errors.append(f"unsupported manifest algorithm in {name!r}")
                continue
            algo = match[2]
            is_tag = bool(match[1])
            if not is_tag:
                algorithms.add(algo)
            entries = read_manifest(root / name, algo, is_tag, encoding, errors)
            required = primary if is_tag else payload_paths | fetch.keys()
            for p in sorted(required - entries.keys()):
                errors.append(f"{name}: unlisted {p!r}")
            for p, digest in entries.items():
                if p not in files:
                    errors.append(f"{name}: missing {p!r}")
                else:
                    claims[p][algo] = (name, digest)
        for p in sorted(files):
            digests, length = hash_file(root / p, {"sha256", *claims[p]})
            for algo, (source, expected) in claims[p].items():
                if digests[algo] != expected:
                    errors.append(f"{source}: checksum mismatch {p!r}; expected {expected}, got {digests[algo]}")
            if p.startswith("data/"):
                payload[p] = digests["sha256"]
                if sizes is not None:
                    sizes[digests["sha256"]] = length
                size += length
                if fetch.get(p) is not None and fetch[p] != length:
                    errors.append(f"fetch.txt: declared {fetch[p]} bytes for {p!r}, found {length}")
            else:
                tags[p] = digests["sha256"]
    except (OSError, LookupError, ValueError, TypeError) as error:
        errors.append(str(error))
    info = dict(path=str(root), checks_passed=not errors, errors=sorted(errors),
                payload_files=len(payload), payload_bytes=size, manifest_algorithms=sorted(algorithms))
    return info, payload, tags


def path_delta(old, new):
    common = old.keys() & new.keys()
    changed = sorted(p for p in common if old[p] != new[p])
    return dict(added=sorted(new.keys() - old.keys()), removed=sorted(old.keys() - new.keys()),
                changed=[dict(path=p, before=old[p], after=new[p]) for p in changed],
                unchanged_count=len(common) - len(changed))


def content_delta(old, new):
    groups = defaultdict(lambda: ([], []))
    for side, inventory_map in enumerate((old, new)):
        for path, digest in sorted(inventory_map.items()):
            groups[digest][side].append(path)
    result = []
    for digest, (before, after) in sorted(groups.items()):
        if before == after:
            continue
        if not before:
            kind = "introduced"
        elif not after:
            kind = "absent"
        elif max(len(before), len(after)) == 1:
            kind = "unique_relocation_candidate"
        else:
            kind = "duplicate_content"
        result.append(dict(sha256=digest, kind=kind, before=before, after=after,
                           copy_count_change=len(after) - len(before)))
    return result


def compare(old_root, new_root):
    sizes = {}
    left, old, old_tags = inspect(old_root, sizes)
    right, new, new_tags = inspect(new_root, sizes)
    report = dict(schema="bag-delta/1", before=left, after=right, comparison=None)
    if not (left["checks_passed"] and right["checks_passed"]):
        return report, 2
    paths = path_delta(old, new)
    groups = content_delta(old, new)
    volume = dict(copy_bytes_gained=0, copy_bytes_lost=0, new_distinct_bytes=0, retired_distinct_bytes=0)
    for group in groups:
        size = sizes[group["sha256"]]
        group["bytes_per_copy"] = size
        change = group["copy_count_change"] * size
        volume["copy_bytes_gained"] += max(0, change)
        volume["copy_bytes_lost"] += max(0, -change)
        if not group["before"]:
            volume["new_distinct_bytes"] += size
        elif not group["after"]:
            volume["retired_distinct_bytes"] += size
    report["comparison"] = dict(payload_paths=paths, content_groups=groups, content_volume_bytes=volume,
                                tag_paths=path_delta(old_tags, new_tags))
    return report, int(old != new)


def brief(report):
    comp = report["comparison"]
    if comp is None:
        for side in ("before", "after"):
            for msg in report[side]["errors"]:
                print(f"{side}: {msg}", file=sys.stderr)
        return
    for key in ("payload_paths", "tag_paths"):
        delta = comp[key]
        print(f"{key}: +{len(delta['added'])} -{len(delta['removed'])} "
              f"changed={len(delta['changed'])} unchanged={delta['unchanged_count']}")
        for label in ("added", "removed", "changed"):
            for item in delta[label]:
                print(f"  {label} {json.dumps(item if isinstance(item, str) else item['path'], ensure_ascii=False)}")
    volume = comp["content_volume_bytes"]
    print("content_volume_bytes: " + " ".join(f"{key}={value}" for key, value in volume.items()))
    for group in comp["content_groups"]:
        print(f"{group['kind']} {group['sha256'][:12]} "
              f"{json.dumps(group['before'], ensure_ascii=False)} -> {json.dumps(group['after'], ensure_ascii=False)}")


def save(report, target):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument("--json", action="store_true", help="JSON on standard output")
    outputs.add_argument("-o", "--output", type=Path, help="save JSON outside both bags; show summary")
    args = parser.parse_args()
    try:
        if args.output and any(args.output.resolve().is_relative_to(root.resolve()) for root in (args.before, args.after)):
            parser.error("output must be outside both input bags")
        report, status = compare(args.before, args.after)
        if args.output:
            save(report, args.output)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            brief(report)
        return status
    except (OSError, RuntimeError) as error:
        print(f"bag-delta: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
