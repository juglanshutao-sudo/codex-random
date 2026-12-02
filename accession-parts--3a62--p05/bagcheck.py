"""Validate a staged BagIt directory against the accession reader's local profile."""
import hashlib
import os
import re
import stat
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
MAX_PART = 2**63 - 1
ALGORITHMS = {"sha256": 64, "sha512": 128}


class IntakeError(ValueError):
    pass


@dataclass(frozen=True)
class Part:
    group: str
    ordinal: int
    total: int | None
    external: str | None
    fingerprint: str
    files: int
    octets: int


@contextmanager
def regular_file(root, rel):
    """Re-open every component under the staged directory, without following links."""
    components = rel.split("/")
    parent = os.dup(root)
    try:
        for component in components[:-1]:
            child = os.open(component, DIR_FLAGS, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(components[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise IntakeError(f"expected regular file: {rel!r}")
            yield stream
    finally:
        os.close(parent)


def fail_walk(error):
    raise error


def inventory(root):
    files, directories = set(), set()
    for base, subs, entries, fd in os.fwalk(".", dir_fd=root, onerror=fail_walk):
        prefix = "" if base == "." else base.removeprefix("./") + "/"
        for name in subs + entries:
            rel = prefix + name
            mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                directories.add(rel)
            elif stat.S_ISREG(mode):
                files.add(rel)
            else:
                raise IntakeError(f"link or special file in bag: {rel!r}")
    return files, directories


def text_lines(raw, name):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise IntakeError(f"invalid UTF-8 in {name}") from exc
    if text.startswith("\ufeff"):
        raise IntakeError(f"UTF-8 BOM in {name}")
    return text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n") if text else []


def metadata(lines):
    fields = defaultdict(list)
    label = None
    for line in lines:
        if line.startswith((" ", "\t")) and label is not None:
            fields[label][-1] += "\n" + line.lstrip(" \t")
            continue
        match = re.fullmatch(r"([^:]+):[ \t](.*)", line)
        if not match or match[1] != match[1].strip():
            raise IntakeError("malformed bag-info.txt field")
        label = match[1].lower()
        fields[label].append(match[2])
    def single(label, required=False):
        values = fields[label]
        if len(values) > 1:
            raise IntakeError(f"ambiguous repeated field: {label}")
        value = values[0].strip() if values else ""
        if required and not value:
            raise IntakeError(f"missing required field: {label}")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise IntakeError(f"control character in {label}")
        return value or None
    group = single("bag-group-identifier", True)
    count = single("bag-count", True)
    match = re.fullmatch(r"([1-9][0-9]{0,18}) of (\?|[1-9][0-9]{0,18})", count)
    if not match:
        raise IntakeError("Bag-Count must be 'N of T' or 'N of ?' with positive integers")
    ordinal = int(match[1])
    total = None if match[2] == "?" else int(match[2])
    if ordinal > (total or MAX_PART) or (total or 0) > MAX_PART:
        raise IntakeError("ordinal exceeds declared total or SQLite integer range")
    return group, ordinal, total, single("external-identifier"), single("payload-oxum")


def manifest_path(encoded):
    if re.search(r"%(?!25|0[aAdD])", encoded):
        raise IntakeError(f"unsupported manifest percent escape: {encoded!r}")
    path = re.sub(r"%25|%0[aAdD]", lambda m: chr(int(m[0][1:], 16)), encoded)
    if ("\\" in path or "\0" in path or re.match(r"^[A-Za-z]:", path)
            or any(p in ("", ".", "..") for p in path.split("/"))):
        raise IntakeError(f"unsafe manifest path: {encoded!r}")
    return path


def entries(raw, name, algorithm):
    result = {}
    for i, line in enumerate(text_lines(raw, name), 1):
        match = re.fullmatch(r"([0-9a-fA-F]+)[ \t]+(.+)", line)
        if not match or len(match[1]) != ALGORITHMS[algorithm]:
            raise IntakeError(f"invalid {algorithm} manifest entry at {name}:{i}")
        path = manifest_path(match[2])
        if path in result:
            raise IntakeError(f"duplicate manifest entry: {name}:{i} {path!r}")
        result[path] = match[1].lower()
    return result


def verify_root(root):
    files, directories = inventory(root)
    if "data" not in directories or not {"bagit.txt", "bag-info.txt"} <= files:
        raise IntakeError("expected data/, bagit.txt and bag-info.txt")
    if "fetch.txt" in files | directories:
        raise IntakeError("fetch.txt outside local profile; stage a self-contained bag")
    manifests = {}
    for name in files | directories:
        if "/" in name or not name.startswith(("manifest-", "tagmanifest-")):
            continue
        match = re.fullmatch(r"(tagmanifest|manifest)-(sha256|sha512)\.txt", name)
        if not match or name not in files:
            raise IntakeError(f"unsupported manifest: {name!r}")
        manifests[name] = match.groups()
    payload_manifests = {name for name, (kind, _) in manifests.items() if kind == "manifest"}
    if not payload_manifests:
        raise IntakeError("expected manifest-sha256.txt or manifest-sha512.txt")
    tags = {}
    for name in sorted({"bagit.txt", "bag-info.txt", *manifests}):
        with regular_file(root, name) as stream:
            tags[name] = stream.read()
    declaration = [line.lower() for line in text_lines(tags["bagit.txt"], "bagit.txt")]
    if declaration != ["bagit-version: 1.0", "tag-file-character-encoding: utf-8"]:
        raise IntakeError("expected BagIt 1.0 with UTF-8 tag files")
    group, ordinal, total, external, oxum = metadata(text_lines(tags["bag-info.txt"], "bag-info.txt"))
    payload = {p for p in files if p.startswith("data/")}
    expectations = defaultdict(dict)
    for name, (kind, alg) in sorted(manifests.items()):
        listed = entries(tags[name], name, alg)
        paths = set(listed)
        if kind == "manifest" and paths != payload:
            diff = min(paths ^ payload)
            reason = "unlisted" if diff in payload else "missing or non-payload"
            raise IntakeError(f"{reason} file in {name}: {diff!r}")
        if kind == "tagmanifest":
            allowed = files - payload - (manifests.keys() - payload_manifests)
            if not payload_manifests <= paths or not paths <= allowed:
                raise IntakeError(f"invalid tag coverage in {name}")
        for rel, checksum in listed.items():
            expectations[rel][alg] = checksum
    master = hashlib.sha256(b"accession-payload-v1\0")
    octets = 0
    for rel, expected in sorted(expectations.items()):
        algorithms = set(expected)
        if rel in payload:
            algorithms.add("sha256")
        hashes = {alg: hashlib.new(alg) for alg in algorithms}
        size = 0
        if rel in tags:
            for digest in hashes.values():
                digest.update(tags[rel])
        else:
            with regular_file(root, rel) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    size += len(chunk)
                    for digest in hashes.values():
                        digest.update(chunk)
        for alg, value in expected.items():
            if value != hashes[alg].hexdigest():
                raise IntakeError(f"{alg} mismatch: {rel!r}")
        if rel in payload:
            octets += size
            path = rel.encode("utf-8")
            master.update(len(path).to_bytes(8, "big") + path + hashes["sha256"].digest())
    if oxum is not None and oxum != f"{octets}.{len(payload)}":
        raise IntakeError("Payload-Oxum differs from verified payload")
    return Part(group, ordinal, total, external, master.hexdigest(), len(payload), octets)


def verify(path):
    root = os.open(path, DIR_FLAGS)
    try:
        return verify_root(root)
    finally:
        os.close(root)
