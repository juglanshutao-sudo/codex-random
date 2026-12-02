"""Bounded in-memory readers for common ar and the Debian tar subset."""
import bz2
from collections import Counter
from dataclasses import dataclass
import gzip
import hashlib
import io
import lzma
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import zlib

LIMIT = 64 * 1024 * 1024
MAX_ENTRIES = 25000
MAX_ADMIN = 2 * 1024 * 1024


class InputError(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def first_difference(left, right):
    end = min(len(left), len(right))
    for start in range(0, end, 8192):
        a, b = left[start:start + 8192], right[start:start + 8192]
        if a != b:
            return start + next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return end if len(left) != len(right) else None


def root_path(name):
    if name.startswith("/") or ".." in name.split("/") or "\x00" in name:
        raise InputError(f"invalid package member path {name!r}")
    return "/" + "/".join(p for p in name.split("/") if p not in ("", "."))


def number(field, base):
    field = field.strip()
    if not re.fullmatch(rb"-?[0-9]+" if base == 10 else rb"[0-7]+", field):
        raise InputError(f"invalid base-{base} ar number {field!r}")
    return int(field, base)


def parse_ar(raw):
    if not raw.startswith(b"!<arch>\n"):
        raise InputError("expected a common ar archive")
    members = []
    pos = 8
    stage = 0
    counts = Counter()
    while pos < len(raw):
        h = raw[pos:pos + 60]
        if len(h) != 60 or h[58:] != b"`\n":
            raise InputError(f"invalid ar header at byte {pos}")
        name = h[:16].rstrip(b" ").removesuffix(b"/").decode("ascii")
        if not re.fullmatch(r"[!-~]+", name) or "/" in name or name.startswith("#1"):
            raise InputError(f"unsupported ar member name at byte {pos}")
        size = number(h[48:58], 10)
        start, end = pos + 60, pos + 60 + size
        if size < 0 or end > len(raw) or (size % 2 and raw[end:end + 1] != b"\n"):
            raise InputError(f"invalid ar extent/padding for {name!r} at byte {pos}")
        data = raw[start:end]
        if stage == 0 and name == "debian-binary":
            if not re.match(rb"2\.[0-9]+\n", data):
                raise InputError("unsupported debian-binary version")
            role = "version"
            stage += 1
        elif stage in (1, 2) and re.fullmatch(("control" if stage == 1 else "data") + r"\.tar(?:\.[a-z0-9]+)?", name):
            role = "control" if stage == 1 else "data"
            stage += 1
        elif stage == 3 or (stage > 0 and name.startswith("_")):
            role = "extra"
        else:
            raise InputError(f"unexpected ar member {name!r} in required sequence at byte {pos}")
        counts[name] += 1
        members.append(dict(name=name, occurrence=counts[name], role=role, header_offset=pos, data_offset=start,
                            size=size, mtime=number(h[16:28], 10), uid=number(h[28:34], 10),
                            gid=number(h[34:40], 10), mode=number(h[40:48], 8), sha256=sha(data)))
        if len(members) > MAX_ENTRIES:
            raise InputError("ar member count exceeds limit")
        pos = end + size % 2
    if stage != 3:
        raise InputError("missing required ar member(s)")
    return members


def decode(member, data):
    codec = member["name"].partition(".tar")[2]
    allowed = ("", ".gz", ".xz", ".zst")
    if member["role"] == "data":
        allowed += (".bz2", ".lzma")
    if codec not in allowed:
        raise InputError(f"unsupported compression {codec!r}")
    if codec == "":
        return data
    if codec == ".zst":
        # Fixed argv; bounded output and decompressor window. Only archive bytes go to stdin.
        with tempfile.TemporaryFile(prefix="p14-zstd-") as src:
            src.write(data)
            src.seek(0)
            try:
                proc = subprocess.Popen(["zstd", "-q", "-dc", "--memory=128MB"], stdin=src,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            except FileNotFoundError as error:
                raise InputError("zstd CLI required for .zst members") from error
            with proc:
                try:
                    result = proc.stdout.read(LIMIT + 1)
                except BaseException:
                    proc.kill()
                    raise
                if len(result) > LIMIT:
                    proc.kill()
                if proc.wait() and len(result) <= LIMIT:
                    raise InputError("invalid zstd stream or decompressor memory limit")
    elif codec in (".xz", ".lzma"):
        # One stream per member. Avoid unbounded dictionary allocation from headers.
        fmt = lzma.FORMAT_XZ if codec == ".xz" else lzma.FORMAT_ALONE
        decoder = lzma.LZMADecompressor(format=fmt, memlimit=128 * 1024 * 1024)
        result = decoder.decompress(data, max_length=LIMIT + 1)
        if len(result) <= LIMIT and (not decoder.eof or decoder.unused_data):
            raise InputError("incomplete or multi-stream LZMA/XZ member")
    else:
        reader = gzip.GzipFile if codec == ".gz" else bz2.BZ2File
        stream = reader(fileobj=io.BytesIO(data)) if codec == ".gz" else reader(io.BytesIO(data))
        with stream:
            result = stream.read(LIMIT + 1)
    if len(result) > LIMIT:
        raise InputError("decoded tar exceeds 64 MiB")
    return result


TYPES = {b"\0": "file", b"0": "file", b"1": "hardlink", b"2": "symlink", b"3": "char-device",
         b"4": "block-device", b"5": "directory", b"6": "fifo", b"7": "contiguous"}


def validate_blocks(raw):
    # tarfile normally stops silently after a damaged non-first header.
    pos, count, extensions = 0, 0, 0
    while pos + 512 <= len(raw):
        block = raw[pos:pos + 512]
        if block == bytes(512):
            if extensions or len(raw) - pos < 1024 or any(memoryview(raw)[pos:]):
                raise InputError(f"invalid tar terminator/trailing data at decoded byte {pos}")
            return
        try:
            h = tarfile.TarInfo.frombuf(block, "utf-8", "surrogateescape")
        except tarfile.HeaderError as error:
            raise InputError(f"invalid tar header at decoded byte {pos}: {error}") from error
        if h.type not in TYPES and h.type not in (b"L", b"K"):
            raise InputError(f"unsupported tar type {h.type!r} at decoded byte {pos}")
        if h.type in (b"L", b"K"):
            extensions += 1
            if extensions > 2 or h.size > MAX_ADMIN:
                raise InputError("excessive GNU long-name headers")
        else:
            extensions = 0
        if h.size < 0 or (h.type not in (b"0", b"\0", b"7", b"L", b"K") and h.size):
            raise InputError(f"invalid tar entry size at decoded byte {pos}")
        count += 1
        if count > MAX_ENTRIES:
            raise InputError("tar header count exceeds limit")
        pos += 512 + ((h.size + 511) // 512) * 512
    raise InputError(f"missing tar terminator at decoded byte {pos}")


@dataclass
class Tar:
    raw: bytes
    entries: dict
    files: dict


def index_tar(raw, role):
    validate_blocks(raw)
    entries, files, counts = {}, {}, Counter()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        for member in archive:
            path = root_path(member.name)
            counts[path] += 1
            key = (path, counts[path])
            kind = TYPES[member.type]
            item = dict(path=path, occurrence=counts[path], name=member.name, type=kind, mode=member.mode,
                        uid=member.uid, gid=member.gid, uname=member.uname, gname=member.gname,
                        mtime=member.mtime, target=member.linkname, devmajor=member.devmajor,
                        devminor=member.devminor, size=member.size, header_offset=member.offset,
                        data_offset=member.offset_data)
            if kind in ("file", "contiguous"):
                content = memoryview(raw)[member.offset_data:member.offset_data + member.size]
                item["sha256"] = sha(content)
                item["md5"] = hashlib.md5(content, usedforsecurity=False).hexdigest()
                if role == "control":
                    if member.size > MAX_ADMIN:
                        raise InputError(f"control file {path!r} exceeds 2 MiB")
                    files[path] = bytes(content)
            elif kind == "hardlink":
                root_path(member.linkname)
            if role == "control":
                if key[1] > 1 or (path == "/" and kind != "directory") or (path != "/" and (kind != "file" or "/" in path[1:])):
                    raise InputError(f"duplicate/non-plain/nested control entry {path!r}")
            entries[key] = item
    if role == "control" and "/control" not in files:
        raise InputError("missing mandatory control file")
    return Tar(raw, entries, files)


@dataclass
class Package:
    path: str
    raw: bytes
    members: list
    tars: dict


def read_package(path):
    try:
        with Path(path).open("rb") as handle:
            raw = handle.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise InputError("package exceeds 64 MiB")
        members = parse_ar(raw)
        tars = {}
        for member in members:
            role = member["role"]
            if role in ("control", "data"):
                start = member["data_offset"]
                try:
                    payload = decode(member, raw[start:start + member["size"]])
                    tars[role] = index_tar(payload, role)
                except (ValueError, OSError, EOFError, lzma.LZMAError, zlib.error, tarfile.TarError) as error:
                    raise InputError(f"{member['name']} (ar byte {start}): {error}") from error
        return Package(str(path), raw, members, tars)
    except (OSError, ValueError) as error:
        raise InputError(f"{str(path)!r}: {error}") from error
