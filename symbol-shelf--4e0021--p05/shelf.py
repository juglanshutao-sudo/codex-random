#!/usr/bin/env python3
"""Assemble detached ELF debug companions and resolve link-time addresses."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from elfinfo import inspect


def evidence(target, candidate):
    if target.abi != candidate.abi:
        return "ELF class, encoding, machine or type differs"
    if not candidate.has_lines:
        return "no DWARF line section"
    if target.build_id and target.build_id != candidate.build_id:
        return "build ID differs"
    if target.expected_crc is not None and target.expected_crc != candidate.crc:
        return "debuglink CRC differs"
    if not target.build_id and target.debuglink != candidate.path.name:
        return "debuglink basename differs"
    return "match"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def location(target, chosen):
    if target.build_id:
        return f".build-id/{target.build_id[:2]}/{target.build_id[2:]}.debug"
    return f"by-sha256/{chosen.sha256}.debug"


def match(target, candidates):
    result = dict(binary=str(target.path), binary_sha256=target.sha256,
                  build_id=target.build_id, debuglink=target.debuglink,
                  debuglink_crc32=None if target.expected_crc is None else f"{target.expected_crc:08x}",
                  candidates=[])
    if not (target.build_id or target.debuglink):
        result["status"] = "no_identifiers"
        return result, None
    unique = {}
    for candidate in candidates:
        decision = evidence(target, candidate)
        result["candidates"].append(dict(path=str(candidate.path), sha256=candidate.sha256,
                                         reason=decision))
        if decision == "match":
            unique.setdefault(candidate.sha256, candidate)
    if len(unique) != 1:
        result["status"] = "unmatched" if not unique else "ambiguous"
        return result, None
    chosen, = unique.values()
    result.update(status="matched", member=location(target, chosen), debug_sha256=chosen.sha256)
    return result, chosen


def pack(args):
    destination = args.out
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"shelf destination already exists: {destination}")
    report = dict(schema=1, entries=[])
    candidates, targets, errors = [], [], []
    for role, paths, parsed in (("candidate", args.candidate, candidates),
                                ("release", args.binary, targets)):
        for path in sorted(set(paths)):
            try:
                parsed.append(inspect(path))
            except (ValueError, OSError) as error:
                errors.append(dict(role=role, path=str(path), reason=str(error)))
    if errors:
        report["input_errors"] = errors
        print(json.dumps(report, indent=2))
        return 2
    members = {}
    claims = defaultdict(list)
    for target in targets:
        row, chosen = match(target, candidates)
        report["entries"].append(row)
        if chosen:
            members[row["member"]] = chosen
            claims[row["member"]].append(row)
    for rows in claims.values():
        if len({row["debug_sha256"] for row in rows}) > 1:
            for row in rows:
                row["status"] = "destination_collision"
    if any(row["status"] != "matched" for row in report["entries"]):
        print(json.dumps(report, indent=2))
        return 2
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".symbol-shelf-") as tmp:
        staging = Path(tmp) / "shelf"
        staging.mkdir()
        for relpath, chosen in members.items():
            member = staging / relpath
            member.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(chosen.path, member)
            if digest(member) != chosen.sha256:
                raise ValueError(f"debug file changed during packaging: {chosen.path}")
        for target in targets:
            if digest(target.path) != target.sha256:
                raise ValueError(f"release binary changed during packaging: {target.path}")
        (staging / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        staging.rename(destination)
    print(json.dumps(report, indent=2))
    return 0


def resolve(args):
    root = args.shelf.resolve(strict=True)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema") != 1 or not isinstance(manifest.get("entries"), list):
        raise ValueError("unsupported shelf manifest")
    target = inspect(args.binary)
    matched = [row for row in manifest["entries"] if isinstance(row, dict)
               and row.get("status") == "matched" and row.get("binary_sha256") == target.sha256]
    if not matched:
        raise ValueError("release fingerprint absent from shelf")
    relpath, checksum = matched[0]["member"], matched[0]["debug_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise ValueError("invalid debug fingerprint in shelf")
    expected = (f".build-id/{target.build_id[:2]}/{target.build_id[2:]}.debug"
                if target.build_id else f"by-sha256/{checksum}.debug")
    if relpath != expected:
        raise ValueError("unexpected shelf member path")
    member = (root / relpath).resolve(strict=True)
    if not member.is_relative_to(root) or digest(member) != checksum:
        raise ValueError("shelf member failed integrity check")
    addresses = [int(value, 16) for value in args.address]
    if any(a < 0 or a >= 1 << (32 if target.abi[0] == 1 else 64) for a in addresses):
        raise ValueError("address outside unsigned ELF address range")
    formatted = [hex(a) for a in addresses]
    proc = subprocess.run(["addr2line", "-f", "-C", "-e", str(member), *formatted],
                          capture_output=True, text=True, check=True)
    lines = proc.stdout.splitlines()
    if len(lines) != 2 * len(formatted):
        raise ValueError("unexpected addr2line response")
    rows = []
    for index, addr in enumerate(formatted):
        function, source = lines[2 * index:2 * index + 2]
        has_line = bool(re.search(r":[1-9]\d*(?: \(discriminator \d+\))?$", source)) and not source.startswith("??:")
        rows.append(dict(address=addr, function=function, source=source, resolved=has_line))
    print(json.dumps(rows, indent=2))
    return 0 if all(row["resolved"] for row in rows) else 1


def verify(args):
    """Check a relocated shelf without requiring the original release tree."""
    root = args.shelf.resolve(strict=True)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema") != 1:
        raise ValueError("unsupported shelf manifest")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("shelf contains no release entries")
    members = {}
    for row in entries:
        if not isinstance(row, dict) or row.get("status") != "matched":
            raise ValueError("manifest contains an incomplete entry")
        release_sha = row.get("binary_sha256")
        if not isinstance(release_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", release_sha):
            raise ValueError("invalid release fingerprint")
        sha = row["debug_sha256"]
        build_id = row["build_id"]
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("invalid debug fingerprint")
        if build_id is not None and (not isinstance(build_id, str) or not
                                     re.fullmatch(r"(?:[0-9a-f]{2}){2,128}", build_id)):
            raise ValueError("invalid build ID")
        path = (f".build-id/{build_id[:2]}/{build_id[2:]}.debug"
                if build_id else f"by-sha256/{sha}.debug")
        if row["member"] != path or members.setdefault(path, sha) != sha:
            raise ValueError("inconsistent member declaration")
    issues = []
    for path, sha in sorted(members.items()):
        member = root / path
        if not member.is_file() or not member.resolve().is_relative_to(root):
            issues.append(dict(path=path, issue="missing_or_external"))
        elif digest(member) != sha:
            issues.append(dict(path=path, issue="checksum_mismatch"))
    for item in sorted(root.rglob("*")):
        rel = item.relative_to(root).as_posix()
        if (item.is_file() or item.is_symlink()) and rel != "manifest.json" and rel not in members:
            issues.append(dict(path=rel, issue="unlisted_file"))
    print(json.dumps(dict(releases=len(entries), checked_members=len(members), issues=issues), indent=2))
    return 1 if issues else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(required=True)
    build = sub.add_parser("pack", help="match explicit releases and publish a new shelf")
    build.add_argument("--binary", nargs="+", type=Path, required=True)
    build.add_argument("--candidate", nargs="+", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    build.set_defaults(run=pack)
    lookup = sub.add_parser("resolve", help="resolve link-time virtual addresses from a packed release")
    lookup.add_argument("--shelf", type=Path, required=True)
    lookup.add_argument("--binary", type=Path, required=True)
    lookup.add_argument("address", nargs="+", help="hexadecimal link-time virtual address")
    lookup.set_defaults(run=resolve)
    audit = sub.add_parser("verify", help="check every referenced debug file and list unexpected files")
    audit.add_argument("--shelf", required=True, type=Path)
    audit.set_defaults(run=verify)
    args = ap.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"symbol-shelf: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
