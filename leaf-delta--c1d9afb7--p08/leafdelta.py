#!/usr/bin/env python3
"""Leaf Delta · offline Merkle directory snapshots (POSIX, Python 3.10+)."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata

SNAP = "leaf-delta/snapshot-1"
REPORT = "leaf-delta/report-1"
MAX_DEPTH = 256
MAX_PATHS = 1_000_000
DIR_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


class Problem(ValueError):
    """The input cannot be represented or verified."""


def check(condition, message):
    if not condition:
        raise Problem(message)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def identifier(node):
    return hashlib.sha256(b"leaf-delta/object-1\0" + encoded(node)).hexdigest()


def pretty(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                      allow_nan=False) + "\n"


def text_field(value):
    return isinstance(value, str) and "\0" not in value and all(
        not 0xD800 <= ord(c) <= 0xDFFF for c in value)


def name_field(value):
    return text_field(value) and value not in ("", ".", "..") and "/" not in value


def digest_field(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def fingerprint(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def scan(source):
    objects = {}
    observations = {}

    def visit(parent, name, parts, verify=False):
        rel = "/".join(parts) or "."
        check(len(parts) <= MAX_DEPTH, f"path nesting exceeds {MAX_DEPTH}: {rel!r}")
        first = os.stat(name, dir_fd=parent, follow_symlinks=False)
        sig = fingerprint(first)

        def unchanged(current):
            check(fingerprint(current) == sig, f"changed during scan: {rel!r}")

        if verify:
            check(observations.get(parts) == sig, f"changed during scan: {rel!r}")
        else:
            check(len(observations) < MAX_PATHS, "tree exceeds supported path count")
            observations[parts] = sig

        if stat.S_ISDIR(first.st_mode):
            fd = os.open(name, DIR_FLAGS, dir_fd=parent)
            try:
                unchanged(os.fstat(fd))
                names = sorted(os.listdir(fd))
                entries = []
                for child in names:
                    check(name_field(child), f"unsupported non-UTF-8 filename: {child!r}")
                    child_id = visit(fd, child, parts + (child,), verify)
                    if not verify:
                        entries.append([child, child_id])
                unchanged(os.fstat(fd))
            finally:
                os.close(fd)
            node = {"kind": "dir", "entries": entries}
        elif stat.S_ISREG(first.st_mode):
            if not verify:
                file_hash = hashlib.sha256()
                size = 0
                with os.fdopen(os.open(name, FILE_FLAGS, dir_fd=parent), "rb") as handle:
                    unchanged(os.fstat(handle.fileno()))
                    while chunk := handle.read(1024 * 1024):
                        file_hash.update(chunk)
                        size += len(chunk)
                    unchanged(os.fstat(handle.fileno()))
                check(size == first.st_size, f"read size changed: {rel!r}")
                node = {"kind": "file", "sha256": file_hash.hexdigest(), "bytes": size}
        elif stat.S_ISLNK(first.st_mode):
            if not verify:
                target = os.readlink(name, dir_fd=parent)
                check(text_field(target), f"unsupported non-UTF-8 link target: {rel!r}")
                node = {"kind": "link", "target": target}
        else:
            raise Problem(f"unsupported file type: {rel!r}")

        unchanged(os.stat(name, dir_fd=parent, follow_symlinks=False))
        if not verify:
            key = identifier(node)
            objects[key] = node
            return key
        return None

    root = visit(None, source, ())
    check(objects[root]["kind"] == "dir", "scan root must be a directory")
    visit(None, source, (), verify=True)
    return {"format": SNAP, "root": root, "objects": objects}


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        check(key not in out, "duplicate JSON field")
        out[key] = value
    return out


class Snapshot:
    """Validate the DAG, derive heights and count occurrences across all paths."""
    def __init__(self, manifest):
        check(isinstance(manifest, dict) and set(manifest) == {"format","root","objects"}
              and manifest["format"] == SNAP, "unsupported snapshot header or version")
        self.root = manifest["root"]
        self.nodes = manifest["objects"]
        check(digest_field(self.root) and isinstance(self.nodes, dict)
              and self.root in self.nodes, "missing or invalid root object")
        for key, node in self.nodes.items():
            self.validate_object(key, node)
        check(self.nodes[self.root]["kind"] == "dir", "snapshot root is not a directory")
        self.height = {}

        def height(key, depth):
            check(depth <= MAX_DEPTH, "snapshot exceeds supported depth")
            if key not in self.height:
                entries = self.nodes[key].get("entries", [])
                self.height[key] = max((1 + height(child, depth + 1)
                                        for _, child in entries), default=0)
            return self.height[key]

        check(height(self.root, 0) <= MAX_DEPTH, "snapshot exceeds supported depth")
        check(len(self.height) == len(self.nodes), "unreachable objects in snapshot")
        self.counts = Counter({self.root: 1})
        total = 0
        for key in sorted(self.height, key=self.height.get, reverse=True):
            count = self.counts[key]
            total += count
            check(total <= MAX_PATHS, "snapshot exceeds supported path count")
            for _, child in self.nodes[key].get("entries", []):
                self.counts[child] += count

    def validate_object(self, key, node):
        check(digest_field(key) and isinstance(node, dict), "invalid object record")
        kind = node.get("kind")
        if kind == "dir":
            check(set(node) == {"kind","entries"} and isinstance(node["entries"], list),
                  "invalid directory fields")
            previous = ""
            for item in node["entries"]:
                check(isinstance(item,list) and len(item) == 2, "invalid directory entry")
                name, child = item
                check(name_field(name) and previous < name, "invalid, duplicate or unsorted name")
                check(digest_field(child) and child in self.nodes, "missing child object")
                previous = name
        elif kind == "file":
            check(set(node) == {"kind","bytes","sha256"} and type(node["bytes"]) is int
                  and 0 <= node["bytes"] and digest_field(node["sha256"]), "invalid file record")
        elif kind == "link":
            check(set(node) == {"kind","target"} and text_field(node["target"])
                  and node["target"], "invalid symlink record")
        else:
            raise Problem("unknown object kind")
        check(identifier(node) == key, "object digest mismatch")

    @classmethod
    def read(cls, path):
        with open(path, encoding="utf-8") as handle:
            return cls(json.load(handle, object_pairs_hook=unique_keys))


def child_path(parent, name):
    return f"{parent}/{name}" if parent else name


def difference(old, new):
    changes = []
    stats = dict(paired_nodes=0, skipped_subtrees=0, expanded_paired_dirs=0,
                 expanded_unmatched_dirs=0)
    # Parents are taller than children. Collect both sides before matching at each height.
    buckets = defaultdict(lambda: defaultdict(lambda: [[], []]))

    def add_pending(side, key, path):
        height = (old, new)[side].height[key]
        buckets[height][key][side].append(path)

    def emit(change, before, after, removed, added):
        row = {"change": change, "old_paths": sorted(removed), "new_paths": sorted(added)}
        for label, snap, key in (("old", old, before), ("new", new, after)):
            if key:
                row[label + "_id"] = key
                row[label + "_kind"] = snap.nodes[key]["kind"]
                if snap.nodes[key]["kind"] == "link":
                    row[label + "_target"] = snap.nodes[key]["target"]
        changes.append(row)
        return row

    def compare(path, a, b):
        stats["paired_nodes"] += 1
        ak, bk = old.nodes[a]["kind"], new.nodes[b]["kind"]
        if a == b:
            if ak == "dir":
                stats["skipped_subtrees"] += 1
            return
        if ak != "dir" or bk != "dir":
            emit("modified" if ak == bk else "type_changed", a, b, [path], [path])
            return
        stats["expanded_paired_dirs"] += 1
        left = dict(old.nodes[a]["entries"])
        right = dict(new.nodes[b]["entries"])
        for name in sorted(left.keys() | right.keys()):
            sub = child_path(path, name)
            if name in left and name in right:
                compare(sub, left[name], right[name])
            elif name in left:
                add_pending(0, left[name], sub)
            else:
                add_pending(1, right[name], sub)

    compare("", old.root, new.root)
    for h in range(max(buckets, default=-1), -1, -1):
        for key, (removed, added) in sorted(buckets.pop(h, {}).items()):
            left, right = old.counts[key], new.counts[key]
            if removed and added:
                change = "move" if left == right == 1 else "ambiguous"
            elif added:
                change = "added"
                if left:
                    change = "duplicate_added" if right > left else "matching_added"
            else:
                change = "removed"
                if right:
                    change = "duplicate_removed" if left > right else "matching_removed"
            row = emit(change, key if removed else None, key if added else None, removed, added)
            row.update(old_occurrences=left, new_occurrences=right)
            # A matched directory describes its whole subtree, including a duplicated tree.
            if change in ("added", "removed"):
                side = 1 if change == "added" else 0
                node = (old, new)[side].nodes[key]
                if node["kind"] == "dir":
                    paths = added if side else removed
                    stats["expanded_unmatched_dirs"] += len(paths)
                    for path in paths:
                        for name, child in node["entries"]:
                            add_pending(side, child, child_path(path, name))

    changes.sort(key=lambda r: ((r["old_paths"] or r["new_paths"])[0], r["change"]))
    return {"format": REPORT, "old_root": old.root, "new_root": new.root,
            "stats": stats, "changes": changes}


def quoted(value):
    # Escape control and format characters, including bidirectional overrides.
    raw = json.dumps(value, ensure_ascii=False)
    return "".join(c if unicodedata.category(c) not in ("Cc","Cf","Zl","Zp")
                   else json.dumps(c, ensure_ascii=True)[1:-1] for c in raw)


def readable(report):
    lines = [f"Leaf Delta   {report['old_root'][:12]} → {report['new_root'][:12]}"]
    for row in report["changes"]:
        sides = []
        for side in ("old", "new"):
            paths = row[side + "_paths"]
            label = row.get(side + "_kind", "")
            target = row.get(side + "_target")
            detail = f" => {quoted(target)}" if target is not None else ""
            sides.append(f"{label} " + ", ".join(quoted(p) for p in paths) + detail if paths else "∅")
        counts = (f"  [occurrences {row['old_occurrences']} → {row['new_occurrences']}]"
                  if "old_occurrences" in row else "")
        lines.append(f"{row['change']:17} {sides[0]} → {sides[1]}{counts}")
    lines.append(f"{len(report['changes'])} change groups · "
                 f"{report['stats']['skipped_subtrees']} equal subtrees skipped · "
                 f"{report['stats']['paired_nodes']} same-path nodes compared")
    return "\n".join(lines) + "\n"


def first_difference(expected, observed):
    """Descend in sorted component order, returning one concrete discrepancy."""
    left_nodes, right_nodes = expected.nodes, observed["objects"]

    def describe(nodes, key):
        if key is None:
            return None
        node = nodes[key]
        if node["kind"] == "dir":
            return {"kind": "dir", "id": key, "entry_count": len(node["entries"])}
        return {"id": key, **node}

    def descend(path, a, b):
        if a == b:
            return None
        left = describe(left_nodes, a)
        right = describe(right_nodes, b)
        if left is None:
            change = "added"
        elif right is None:
            change = "removed"
        elif left["kind"] != right["kind"]:
            change = "type_changed"
        elif left["kind"] == "dir":
            before = dict(left_nodes[a]["entries"])
            after = dict(right_nodes[b]["entries"])
            for name in sorted(before.keys() | after.keys()):
                if before.get(name) != after.get(name):
                    return descend(child_path(path, name), before.get(name), after.get(name))
            raise AssertionError("distinct valid directory hashes with identical entries")
        else:
            change = "modified"
        return {"path": path, "change": change, "expected": left, "observed": right}

    return descend("", expected.root, observed["root"])


def verify(snapshot_path, expected_root, tree):
    report = {"format": "leaf-delta/verification-1"}

    def finish(code, status, **fields):
        return code, {**report, **fields, "status": status}

    if expected_root is None and tree is None:
        return finish(2, "invalid_request", detail="supply --root or --tree")
    if expected_root is not None:
        if not digest_field(expected_root):
            return finish(2, "invalid_request", detail="expected 64 lowercase hex digits for --root")
        report["expected_root"] = expected_root
    try:
        snapshot = Snapshot.read(snapshot_path)
    except OSError as exc:
        return finish(2, "snapshot_unreadable", detail=str(exc))
    except (ValueError, RecursionError) as exc:
        return finish(4, "invalid_snapshot", detail=str(exc))
    report["snapshot_root"] = snapshot.root
    if expected_root is not None and snapshot.root != expected_root:
        return finish(3, "root_mismatch")
    if tree is not None:
        try:
            observed = scan(tree)
        except (OSError, ValueError, RecursionError) as exc:
            return finish(5, "scan_failed", detail=str(exc))
        report["tree_root"] = observed["root"]
        if observed["root"] != snapshot.root:
            return finish(1, "tree_changed", first_difference=first_difference(snapshot, observed))
    return finish(0, "verified")


def readable_verification(report):
    lines = ["Leaf Delta · " + report["status"]]
    for field in ("expected_root", "snapshot_root", "tree_root"):
        if field in report:
            lines.append(f"{field}  {report[field]}")
    if "detail" in report:
        lines.append(quoted(report["detail"]))
    if "first_difference" in report:
        first = report["first_difference"]
        lines.append(f"{first['change']}  {quoted(first['path'])}")
        for side in ("expected", "observed"):
            node = first[side]
            if node is None:
                lines.append(f"{side}  ∅")
            elif node["kind"] == "file":
                lines.append(f"{side}  file  {node['bytes']} B  sha256={node['sha256']}")
            elif node["kind"] == "link":
                lines.append(f"{side}  link  => {quoted(node['target'])}")
            else:
                lines.append(f"{side}  dir  {node['entry_count']} entries  {node['id']}")
    return "\n".join(lines) + "\n"


def save_scan(source, output, replace=False):
    source = Path(source)
    output = Path(output)
    # Replacement happens at the directory entry, even when the final entry is a link.
    location = output.parent.resolve(strict=True) / output.name
    check(not location.is_relative_to(source.resolve(strict=True)), "output is inside scan root")
    manifest = scan(source)
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n",
                                         dir=output.parent, delete=False) as handle:
            temp = handle.name
            json.dump(manifest, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if replace:
            os.replace(temp, output)
        else:
            # link(2) publishes the complete file and refuses any existing entry atomically.
            try:
                os.link(temp, output)
            except FileExistsError as exc:
                raise Problem(f"output already exists: {str(output)!r}; use --replace to update it") from exc
    finally:
        if temp is not None:
            Path(temp).unlink(missing_ok=True)
    return manifest["root"]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    scan_cmd = sub.add_parser("scan", help="scan a directory and atomically write a snapshot")
    scan_cmd.add_argument("source")
    scan_cmd.add_argument("output")
    scan_cmd.add_argument("--replace", action="store_true",
                          help="atomically replace the destination entry, including a symlink")
    diff_cmd = sub.add_parser("diff", help="compare two verified snapshots offline")
    diff_cmd.add_argument("old")
    diff_cmd.add_argument("new")
    diff_cmd.add_argument("--json", action="store_true", help="emit structured report")
    verify_cmd = sub.add_parser("verify", help="check a trusted root or a mounted source tree")
    verify_cmd.add_argument("snapshot")
    verify_cmd.add_argument("--root", help="independently retained root object ID")
    verify_cmd.add_argument("--tree", help="live directory to rescan and diagnose")
    verify_cmd.add_argument("--json", action="store_true", help="emit structured verification result")
    args = cli.parse_args()
    try:
        if args.command == "scan":
            print(save_scan(args.source, args.output, args.replace))
        elif args.command == "verify":
            code, result = verify(args.snapshot, args.root, args.tree)
            sys.stdout.write(pretty(result) if args.json else readable_verification(result))
            return code
        else:
            result = difference(Snapshot.read(args.old), Snapshot.read(args.new))
            sys.stdout.write(pretty(result) if args.json else readable(result))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"leafdelta: {quoted(str(exc))}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
