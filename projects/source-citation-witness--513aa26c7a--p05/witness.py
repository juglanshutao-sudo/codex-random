"""Verify a local source citation. All traversal starts at an open directory fd."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from urllib.parse import quote_from_bytes, unquote_to_bytes

from declarations import declarations
from objects import object_hash, tree_hash

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
READ_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
CORE = re.compile(r"swh:1:(cnt|dir|rev|snp|rel):([0-9a-f]{40})\Z")
TEXT_LIMIT = 16 * 1024 * 1024


class Diagnostic(Exception):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(detail)


def parse(raw):
    core, *fields = raw.split(";")
    match = CORE.fullmatch(core)
    if not match or match[1] != "cnt":
        raise Diagnostic("unsupported_core", "Expected a version 1 content SWHID in lowercase hex.")
    qualifiers = {}
    for field in fields:
        key, separator, value = field.partition("=")
        if not separator or not value or key in qualifiers:
            raise Diagnostic("invalid_qualifier", field)
        if key not in {"anchor", "path", "lines", "origin", "visit"}:
            raise Diagnostic("unsupported_qualifier", key)
        qualifiers[key] = value
    missing = {"anchor", "path", "lines"} - qualifiers.keys()
    if missing:
        raise Diagnostic("missing_qualifier", ", ".join(sorted(missing)))
    anchor = CORE.fullmatch(qualifiers["anchor"])
    if not anchor or anchor[1] != "dir":
        raise Diagnostic("unsupported_anchor", qualifiers["anchor"])
    path = qualifiers["path"]
    if re.search(r"%(?![0-9a-fA-F]{2})", path):
        raise Diagnostic("invalid_path", "Incomplete percent escape.")
    target = unquote_to_bytes(path)
    parts = target.split(b"/")
    if parts[0] or b"\0" in target or any(p in {b"", b".", b".."} for p in parts[1:]):
        raise Diagnostic("invalid_path", "Use an absolute source-tree path without dot or empty components.")
    if target == b"":
        raise Diagnostic("invalid_path", "Empty path.")
    span = re.fullmatch(r"([1-9][0-9]{0,17})(?:-([1-9][0-9]{0,17}))?", qualifiers["lines"])
    if not span or int(span[1]) > int(span[2] or span[1]):
        raise Diagnostic("invalid_range", qualifiers["lines"])
    return qualifiers, tuple(parts[1:]), (int(span[1]), int(span[2] or span[1]))


def same_entry(a, b):
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    if any(getattr(a, name) != getattr(b, name) for name in fields):
        raise Diagnostic("tree_changed", "The source changed while reading. Retry on a stable export.")


def display_path(parts):
    return "/" + quote_from_bytes(b"/".join(parts))


class SourceTree:
    def __init__(self, target):
        self.target = target
        self.entries = {}
        self.target_bytes = None

    def file_hash(self, directory, name, expected, path):
        with os.fdopen(os.open(name, READ_FILE, dir_fd=directory), "rb") as reader:
            same_entry(expected, os.fstat(reader.fileno()))
            size = expected.st_size
            digest = hashlib.sha1(b"blob " + str(size).encode("ascii") + b"\0")
            capture = bytearray() if path == self.target and size <= TEXT_LIMIT else None
            seen = 0
            for chunk in iter(lambda: reader.read(256 * 1024), b""):
                digest.update(chunk)
                seen += len(chunk)
                if capture is not None:
                    capture.extend(chunk)
            if seen != size:
                raise Diagnostic("tree_changed", display_path(path))
            same_entry(expected, os.fstat(reader.fileno()))
            if capture is not None:
                self.target_bytes = bytes(capture)
            return digest.digest()

    def scan(self, directory, prefix=()):
        before = os.fstat(directory)
        entries = []
        names = sorted(map(os.fsencode, os.listdir(directory)))
        if b".gitmodules" in names or (prefix and b".git" in names):
            raise Diagnostic("unsupported_submodule", "Export with submodule metadata at " + display_path(prefix))
        if b".git" in names:
            raise Diagnostic("git_worktree", "Use a source export without .git metadata.")
        for name in names:
            path = prefix + (name,)
            observed = os.stat(name, dir_fd=directory, follow_symlinks=False)
            if stat.S_ISDIR(observed.st_mode):
                mode = b"40000"
                child = os.open(name, DIRECTORY, dir_fd=directory)
                try:
                    same_entry(observed, os.fstat(child))
                    oid = self.scan(child, path)
                finally:
                    os.close(child)
            elif stat.S_ISLNK(observed.st_mode):
                mode = b"120000"
                data = os.readlink(name, dir_fd=directory)
                oid = object_hash(b"blob", data)
                if path == self.target:
                    self.target_bytes = data
            elif stat.S_ISREG(observed.st_mode):
                mode = b"100755" if observed.st_mode & 0o111 else b"100644"
                oid = self.file_hash(directory, name, observed, path)
            else:
                raise Diagnostic("unsupported_entry", display_path(path))
            same_entry(observed, os.stat(name, dir_fd=directory, follow_symlinks=False))
            self.entries[path] = mode, oid.hex()
            entries.append((mode, name, oid))
        same_entry(before, os.fstat(directory))
        return tree_hash(entries)


def line_report(data, bounds):
    report = {"requested": list(bounds), "excerpt": []}
    if data is None:
        return dict(report, status="text_size_limit", limit_bytes=TEXT_LIMIT)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return dict(report, status="non_utf8")
    if "\0" in text:
        return dict(report, status="binary_nul")
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    start, end = bounds
    report["available"] = len(lines)
    if end > len(lines):
        return dict(report, status="out_of_bounds")
    report["excerpt"] = [{"number": i, "text": lines[i-1]} for i in range(start, end+1)]
    return dict(report, status="valid")


def inspect(root, citation):
    qualifiers, target, bounds = parse(citation)
    tree = SourceTree(target)
    fd = os.open(root, DIRECTORY)
    try:
        anchor = "swh:1:dir:" + tree.scan(fd).hex()
    finally:
        os.close(fd)
    expected = citation.split(";", 1)[0]
    mode, oid = tree.entries.get(target, (None, None))
    path_status = "found"
    if mode is None:
        path_status = "missing"
        for depth in range(1, len(target)):
            parent_mode = tree.entries.get(target[:depth], (None, None))[0]
            if parent_mode in {b"100755", b"100644", b"120000"}:
                path_status = "symlink_component" if parent_mode == b"120000" else "non_directory_component"
                break
    elif mode == b"40000":
        path_status = "directory"
    actual = "swh:1:cnt:" + oid if path_status == "found" else None
    content_status = "unavailable" if actual is None else ("match" if actual == expected else "mismatch")
    anchor_status = "match" if anchor == qualifiers["anchor"] else "mismatch"
    lines = line_report(tree.target_bytes, bounds) if actual else {"status": "unavailable", "requested": list(bounds)}
    matches = sorted(display_path(p) for p, (m, h) in tree.entries.items() if m != b"40000" and h == expected[-40:])
    ok = anchor_status == content_status == "match" and lines["status"] == "valid"
    claims = declarations(qualifiers, CORE)
    qualified = all(claim["status"] == "unverified_declaration" for claim in claims.values())
    return {
        "schema": "citation-witness/1", "citation": citation,
        "local_verdict": "verified" if ok else "unverified",
        "verdict": "verified" if ok and qualified else "unverified",
        "anchor": {"status": anchor_status, "declared": qualifiers["anchor"], "observed": anchor},
        "path": {"status": path_status, "requested": display_path(target), "mode": mode.decode() if mode else None},
        "content": {"status": content_status, "declared": expected, "observed": actual, "matching_paths": matches},
        "lines": lines,
        "declarations": claims,
    }


def main():
    parser = argparse.ArgumentParser(description="Verify a qualified content SWHID against a local POSIX export.")
    parser.add_argument("root", type=Path)
    parser.add_argument("citation", help="quote the SWHID so the shell preserves semicolons")
    args = parser.parse_args()
    try:
        receipt = inspect(args.root, args.citation)
        code = 0 if receipt["verdict"] == "verified" else 1
    except (Diagnostic, OSError, RecursionError) as exc:
        receipt = {"schema": "citation-witness/1", "citation": args.citation, "verdict": "error",
                   "error": getattr(exc, "code", "source_read_error"), "detail": str(exc)}
        code = 2
    # ASCII transport preserves unusual names and text even in a C locale.
    json.dump(receipt, sys.stdout, indent=2, ensure_ascii=True)
    print()
    return code


if __name__ == "__main__":
    sys.exit(main())
