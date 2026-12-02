#!/usr/bin/env python3
"""Read-only acceptance reports for materialized BagIt 1.0 transfers on POSIX."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import json
import os
import re
import stat
import sys

BLOCK = 1024 * 1024
TAG_LIMIT = 8 * BLOCK
ENTRY_LIMIT = 50_000
DEPTH_LIMIT = 64
RECORD_LIMIT = 100_000
FINDING_LIMIT = 500
ALGORITHMS = {"sha256", "sha512", "md5", "sha1"}
MANIFEST = re.compile(r"(tagmanifest|manifest)-([^/]*)\.txt\Z")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


class ProfileLimit(Exception):
    pass


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


class Tree:
    """Discover without following links. Reopen each component under a pinned root."""
    def __init__(self, root):
        self.root = root
        self.entries = {}

    def inventory(self, fd, prefix="", depth=0):
        if depth > DEPTH_LIMIT:
            raise ProfileLimit("directory-depth-limit")
        with os.scandir(fd) as children:
            for child in children:
                if len(self.entries) >= ENTRY_LIMIT:
                    raise ProfileLimit("entry-limit")
                path = prefix + child.name
                info = child.stat(follow_symlinks=False)
                self.entries[path] = info
                if stat.S_ISDIR(info.st_mode):
                    child_fd = os.open(child.name, DIR_FLAGS, dir_fd=fd)
                    try:
                        self.inventory(child_fd, path + "/", depth + 1)
                    finally:
                        os.close(child_fd)

    @contextmanager
    def open(self, path):
        parts = path.split("/")
        directory = os.dup(self.root)
        try:
            for part in parts[:-1]:
                child = os.open(part, DIR_FLAGS, dir_fd=directory)
                os.close(directory)
                directory = child
            fd = os.open(parts[-1], FILE_FLAGS, dir_fd=directory)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or signature(info) != signature(self.entries[path]):
                    raise OSError("file-changed")
                yield stream
                if signature(os.fstat(fd)) != signature(info):
                    raise OSError("file-changed")
        finally:
            os.close(directory)


def decoded_path(raw):
    if re.search(r"%(?!25|0[aAdD])", raw):
        raise ValueError("path-escape")
    value = re.sub(r"%([\da-fA-F]{2})", lambda m: chr(int(m[1], 16)), raw)
    if ("\x00" in value or "\\" in value or re.match(r"^[A-Za-z]:", value)
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise ValueError("path-unsafe")
    return value


class Audit:
    def __init__(self, tree, include_checks=False):
        self.tree = tree
        self.checks = [] if include_checks else None
        self.findings = []
        self.count = 0
        self.records = 0
        self.manifests = {}
        self.expected = defaultdict(dict)
        self.payload = set()
        self.summary = dict(payload_files=0, payload_bytes=0, files_hashed=0,
                            bytes_hashed=0, checks_matched=0, manifest_rows=0)

    def issue(self, code, path="", **details):
        self.count += 1
        if len(self.findings) < FINDING_LIMIT:
            self.findings.append(dict(code=code, path=path, **details))

    def lines(self, path):
        info = self.tree.entries.get(path)
        if not info or not stat.S_ISREG(info.st_mode):
            self.issue("required-file", path)
            return []
        if info.st_size > TAG_LIMIT:
            self.issue("tag-size-limit", path, limit=TAG_LIMIT)
            return []
        with self.tree.open(path) as stream:
            data = stream.read(TAG_LIMIT + 1)
        if len(data) > TAG_LIMIT:
            raise ProfileLimit("tag-size-limit")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            self.issue("tag-encoding", path)
            return []
        if text.startswith("\ufeff"):
            self.issue("tag-bom", path)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        # Split only BagIt line terminators, preserving other Unicode characters.
        if text.count("\n") > RECORD_LIMIT:
            raise ProfileLimit("record-limit")
        return text.removesuffix("\n").split("\n") if text else []

    def manifest(self, name, kind, algo, required):
        listed = set()
        if algo not in ALGORITHMS:
            self.issue("unsupported-algorithm", name, algorithm=algo)
            return
        size = hashlib.new(algo, usedforsecurity=False).digest_size * 2
        for number, line in enumerate(self.lines(name), 1):
            self.records += 1
            if self.records > RECORD_LIMIT:
                raise ProfileLimit("record-limit")
            if len(line) > 16_384:
                self.issue("line-limit", name, line=number)
                continue
            match = re.fullmatch(rf"([0-9a-fA-F]{{{size}}})[ \t]+(.+)", line)
            if not match:
                self.issue("manifest-syntax", name, line=number)
                continue
            digest, raw = match.groups()
            try:
                path = decoded_path(raw)
            except ValueError as exc:
                self.issue(str(exc), raw, manifest=name, line=number)
                continue
            if (path == "data" or path.startswith("data/") != (kind == "manifest")
                    or (kind == "tagmanifest" and MANIFEST.fullmatch(path)
                        and path.startswith("tagmanifest-"))):
                self.issue("manifest-scope", path, manifest=name, line=number)
                continue
            if path in listed:
                self.issue("duplicate-path", path, manifest=name, line=number)
                continue
            listed.add(path)
            info = self.tree.entries.get(path)
            if info is None:
                self.issue("file-missing", path, manifest=name, line=number)
            elif not stat.S_ISREG(info.st_mode):
                self.issue("target-not-file", path, manifest=name, line=number)
            else:
                self.expected[path][algo] = (digest.lower(), name, number)
        for missing in sorted(required - listed):
            self.issue("unlisted-payload" if kind == "manifest" else "unlisted-manifest",
                       missing, manifest=name)
        self.manifests[name] = dict(algorithm=algo, listed=len(listed), kind=kind)

    def bag_info(self):
        previous = None
        fields = []
        for number, line in enumerate(self.lines("bag-info.txt"), 1):
            if line.startswith((" ", "\t")) and previous is not None:
                fields[-1][1].append(line.lstrip(" \t"))
                continue
            key, sep, value = line.partition(":")
            if not sep or not key or key != key.strip() or not value.startswith((" ", "\t")):
                self.issue("metadata-syntax", "bag-info.txt", line=number)
                previous = None
                continue
            fields.append((key, [value[1:]], number))
            previous = key
        actual = f"{self.summary['payload_bytes']}.{len(self.payload)}"
        first_oxum = None
        for key, fragments, number in fields:
            value = "".join(fragments)
            if key.casefold() != "payload-oxum":
                continue
            if first_oxum is not None:
                self.issue("duplicate-oxum", "bag-info.txt", line=number, first_line=first_oxum)
            else:
                first_oxum = number
            if value != actual:
                self.issue("oxum-mismatch", "bag-info.txt", expected=value, actual=actual, line=number)

    def run(self):
        self.tree.inventory(self.tree.root)
        entries = self.tree.entries
        for path, info in sorted(entries.items()):
            if stat.S_ISREG(info.st_mode):
                if path.startswith("data/"):
                    self.payload.add(path)
                    self.summary["payload_bytes"] += info.st_size
            elif not stat.S_ISDIR(info.st_mode):
                self.issue("nonregular-entry", path)
        self.summary["payload_files"] = len(self.payload)
        if "data" not in entries or not stat.S_ISDIR(entries["data"].st_mode):
            self.issue("required-directory", "data")
        magic = self.lines("bagit.txt")
        if not (len(magic) == 2 and magic[0] == "BagIt-Version: 1.0" and
                re.fullmatch(r"Tag-File-Character-Encoding: (?i:UTF-8)", magic[1])):
            self.issue("unsupported-declaration", "bagit.txt")
        if "fetch.txt" in entries:
            self.issue("fetch-outside-profile", "fetch.txt")
        if "bag-info.txt" in entries:
            self.bag_info()
        manifests = {p: MANIFEST.fullmatch(p) for p in entries if "/" not in p and MANIFEST.fullmatch(p)}
        payload_manifests = {p for p, match in manifests.items() if match[1] == "manifest"}
        if not payload_manifests:
            self.issue("no-payload-manifest")
        for name, match in sorted(manifests.items()):
            kind, algorithm = match.groups()
            required = self.payload if kind == "manifest" else payload_manifests
            self.manifest(name, kind, algorithm, required)
        self.summary["manifest_rows"] = self.records
        for path, rows in sorted(self.expected.items()):
            hashes = {algo: hashlib.new(algo, usedforsecurity=False) for algo in rows}
            read = 0
            with self.tree.open(path) as stream:
                limit = self.tree.entries[path].st_size
                while block := stream.read(min(BLOCK, limit - read + 1)):
                    if read + len(block) > limit:
                        raise OSError("file-grew")
                    read += len(block)
                    for hasher in hashes.values():
                        hasher.update(block)
            self.summary["files_hashed"] += 1
            self.summary["bytes_hashed"] += read
            for algo, (expected, manifest, line) in rows.items():
                actual = hashes[algo].hexdigest()
                if self.checks is not None:
                    self.checks.append(dict(path=path, algorithm=algo, manifest=manifest,
                                            line=line, expected=expected, actual=actual,
                                            matched=actual == expected))
                if actual != expected:
                    self.issue("digest-mismatch", path, manifest=manifest, line=line,
                               algorithm=algo, expected=expected, actual=actual)
                else:
                    self.summary["checks_matched"] += 1

    def report(self):
        report = dict(profile="bag-witness/local-1.0", accepted=self.count == 0, summary=self.summary,
                    manifests=self.manifests, finding_count=self.count, findings=self.findings,
                    omitted_findings=self.count - len(self.findings))
        if self.checks is not None:
            report["checks"] = self.checks
        return report


def inspect(directory, include_checks=False):
    audit = Audit(None, include_checks)
    try:
        fd = os.open(directory, DIR_FLAGS)
        try:
            audit.tree = Tree(fd)
            audit.run()
        finally:
            os.close(fd)
    except ProfileLimit as exc:
        audit.issue(str(exc))
    except OSError as exc:
        audit.issue("io-error", str(exc.filename or ""), detail=exc.strerror or str(exc))
    return audit.report()


def main():
    parser = argparse.ArgumentParser(description="核对已解包的 BagIt 1.0 交接目录。")
    parser.add_argument("bag", help="含 bagit.txt 的目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON 验收记录")
    parser.add_argument("--checks", action="store_true", help="输出 JSON，并逐条保存已执行摘要的清单行、声明值与实测值")
    args = parser.parse_args()
    report = inspect(args.bag, include_checks=args.checks)
    if args.json or args.checks:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print("验收通过" if report["accepted"] else "暂缓接收")
        s = report["summary"]
        print(f"载荷 {s['payload_files']} 件，{s['payload_bytes']} 字节；"
              f"核对一致 {s['checks_matched']} 条，发现 {report['finding_count']} 项问题。")
        for item in report["findings"]:
            labels = {"digest-mismatch": "摘要不符", "file-missing": "文件缺失",
                      "unlisted-payload": "清单漏列载荷", "unlisted-manifest": "标签清单漏列载荷清单",
                      "duplicate-oxum": "载荷总量重复声明", "duplicate-path": "路径重复", "oxum-mismatch": "载荷总量不符"}
            where = json.dumps(item["path"], ensure_ascii=False)
            source = item.get("manifest", "")
            if "line" in item:
                source += f' 第 {item["line"]} 行'
            print(f'{labels.get(item["code"], item["code"])}  {where}  {source}')
            if "expected" in item and "actual" in item:
                print(f'  声明 {item["expected"]}\n  实测 {item["actual"]}')
        if report["omitted_findings"]:
            print(f"另有 {report['omitted_findings']} 项未展开。")
    return 0 if report["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main())
